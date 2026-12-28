"""Science 11-2 v1. Local CPU runner for Claude. The check command uses no model."""
import argparse
import fcntl
from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verifier as v

ORDER = '6f5ac46f90ea1d829eb10e360bb578c34c04ae59a8c3c86c2a76846700ed26df'
DEVSCHED = '4cd775dd15bd231df42f731c08fdddf348e8c282034176a0301612b5a731e610'


def sync(out):
    out.flush()
    os.fsync(out.fileno())


def create(path, data):
    with path.open('xb') as f:
        f.write(data)
        sync(f)


def bind(path, data):
    if path.exists():
        v.require(path.read_bytes() == data, 'changed ' + path.name)
    else:
        create(path, data)


def preflight(rows):
    files, dev = v.commitments(rows, False)
    v.require(v.sha(files['order.jsonl']) == ORDER and
              v.sha(files['dev-schedule.jsonl']) == DEVSCHED, 'changed schedule')
    return files, dev


def runtime(model_dir):
    v.require(version('llama-cpp-python') == v.VERSION, 'runtime version mismatch')
    for name, digest in v.SHARDS.items():
        h = sha256()
        with (model_dir / name).open('rb') as f:
            for block in iter(lambda: f.read(1024 * 1024), b''):
                h.update(block)
        v.require(h.hexdigest() == digest, 'model mismatch ' + name)
    return model_dir / next(iter(v.SHARDS))


def infer(path, prompt):
    from llama_cpp import Llama
    cfg = v.CONFIG
    llm = Llama(model_path=str(path), n_ctx=cfg['n_ctx'], n_gpu_layers=cfg['n_gpu_layers'],
                n_threads=cfg['n_threads'], n_threads_batch=cfg['n_threads_batch'],
                seed=cfg['seed'], verbose=False)
    try:
        answer = llm.create_chat_completion(messages=[{'role': 'user', 'content': prompt}],
                                            temperature=cfg['temperature'],
                                            max_tokens=cfg['max_tokens'], seed=cfg['seed'])
        choice, = answer['choices']
        content = choice['message']['content']
        return dict(raw_output='' if content is None else content,
                    finish_reason=choice.get('finish_reason') or 'unknown',
                    usage=answer.get('usage', {}))
    finally:
        llm.close()


def validate_history(out, planned):
    h, done = v.replay(out, planned)
    commits = out / 'commits'
    v.require({p.name for p in commits.iterdir()} ==
              {f'{i:03d}' for i in range(1, len(done)+1)}, 'journal count mismatch')
    for i, entry in enumerate((out / 'prefix.sha256').read_bytes().splitlines(True), 1):
        v.require((commits / f'{i:03d}').read_bytes() == entry, 'journal mismatch')
    for n, name in ((v.NDEV, 'dev-receipt.json'), (v.TOTAL, 'final-receipt.json')):
        if (out / name).exists():
            v.readback(out, {name: v.wire(v.receipt(done, n))})
    return h, done


def phase(out, rows, full, produce, dev_sha=None):
    """Serialize writers. File creation precedes the first call. A pending job blocks replay."""
    files, planned = preflight(rows)
    v.require(full == bool(dev_sha), 'wrong phase arguments')
    if not full:
        out.mkdir(parents=True, exist_ok=True)
    with (out / 'run.lock').open('a' if not full else 'r') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not full:
            if {p.name for p in out.iterdir()} == {'run.lock'}:
                for name, data in files.items():
                    create(out / name, data)
                (out / 'commits').mkdir()
                for name in ('raw.jsonl', 'prefix.sha256'):
                    create(out / name, b'')
            v.require(not any((out / n).exists() for n in
                              ('schedule.jsonl', 'holdout-approval.json', 'final-receipt.json')),
                      'development already closed')
        v.readback(out, files)
        if full:
            # Require a recorded, externally anchored dev receipt before rendering holdout prompts.
            dev_bytes = (out / 'dev-receipt.json').read_bytes()
            receipt = v.json.loads(dev_bytes, object_pairs_hook=v.unique)
            v.require(receipt['raw_sha256'] == dev_sha and receipt['jobs'] == v.NDEV,
                      'wrong development receipt')
            if not (out / 'holdout-approval.json').exists():
                _, done = validate_history(out, planned)
                v.require(dev_bytes == v.wire(v.receipt(done, v.NDEV)), 'dev history mismatch')
                create(out / 'holdout-approval.json', v.approval(dev_sha))
            v.readback(out, {'holdout-approval.json': v.approval(dev_sha)})
            files, planned = v.commitments(rows, True)
            if not (out / 'schedule.jsonl').exists():
                _, done = validate_history(out, planned[:v.NDEV])
                v.require(len(done) == v.NDEV, 'missing development jobs')
                create(out / 'schedule.jsonl', files['schedule.jsonl'])
            v.readback(out, files)
        h, done = validate_history(out, planned)
        if full:
            v.require(v.receipt(done, v.NDEV)['raw_sha256'] == dev_sha, 'development anchor mismatch')
        pending = out / 'pending.json'
        with (out / 'raw.jsonl').open('ab') as raw, (out / 'prefix.sha256').open('ab') as log:
            for meta, prompt in planned[len(done):]:
                create(pending, v.wire(meta))
                response = produce(prompt)
                v.require(set(response) == {'raw_output', 'finish_reason', 'usage'}, 'response fields')
                data = v.record(dict(meta, **response), meta)
                raw.write(data)
                sync(raw)
                h.update(data)
                entry = f"{meta['job']} {h.hexdigest()}\n".encode()
                log.write(entry)
                sync(log)
                create(out / 'commits' / f"{meta['job']:03d}", entry)
                pending.unlink()  # only the runner's own transient marker after durable commit
                print('committed', meta['job'], meta['split'], h.hexdigest(), flush=True)
        _, done = validate_history(out, planned)
        receipt = v.receipt(done, len(planned))
        name = 'final-receipt.json' if full else 'dev-receipt.json'
        bind(out / name, v.wire(receipt))
        v.audit(out, rows, full, receipt['raw_sha256'], receipt['prefix_sha256'], dev_sha)
        print('Schedule', v.sha(files['schedule.jsonl' if full else 'dev-schedule.jsonl']))
        print(name, v.wire(receipt).decode().strip())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['check', 'dev', 'holdout'])
    p.add_argument('--bank', type=Path, required=True)
    p.add_argument('--model-dir', type=Path)
    p.add_argument('--out', type=Path)
    p.add_argument('--dev-raw-sha')
    p.add_argument('--confirm-settings', action='store_true')
    a = p.parse_args()
    v.release()
    rows = v.bank(a.bank)
    preflight(rows)
    if a.phase == 'check':
        v.require(not any((a.model_dir, a.out, a.dev_raw_sha, a.confirm_settings)), 'check takes only --bank')
        print('Verified. No inference. 264-job order', ORDER, '\n72 development jobs', DEVSCHED)
        return
    full = a.phase == 'holdout'
    v.require(a.out and a.model_dir, 'need --out and --model-dir')
    v.require(full == bool(a.dev_raw_sha) == a.confirm_settings, 'holdout requires dev hash and confirmation')
    model = runtime(a.model_dir)
    phase(a.out, rows, full, lambda text: infer(model, text), a.dev_raw_sha)


if __name__ == '__main__':
    main()
