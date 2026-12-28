"""Seed #4 Phishing v5 — Holdout frozen predictions (🟧 Runner). Pure Python standard library.
Protocol SHA-256 efe59ee1e13d36a0b67d5670b2563d4322686707020c40cfe83c312fdb152050.
Uses the pinned Train/Dev trainer only as a library for its frozen feature functions.
Reads the public corpus, perturb.py, confusables, the frozen models.json and thresholds.json.
Holdout labels are sealed with 🟪 and are never read; no label field is written.
Steps: verify pins; rebuild Dev predictions from the frozen files and require byte-identity with the
posted dev_predictions.jsonl (proves the frozen models are applied exactly); perturb the 120 holdout
emails with holdout seed 20261226 (P1-P5) and score unperturbed + P1-P5 with D1-D3 at the frozen
thresholds; write holdout_predictions.jsonl, holdout_run_info.json and cumulative SHA256SUMS.
Usage: python -I -B phish_holdout.py --ref DIR --frozen DIR --out DIR [--check-only]"""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRAINER = HERE / 'phish_traindev.py'
TRAINER_SHA = '4693f85066c84a7100de06cbe817ff5c565b5cb644949739bdbbfc9801fa2a9b'
FROZEN = {'models.json': '05d8ee5ccea113e399786ef8186ae562884d8fd421a67f0d7791feb3b8e02496',
          'thresholds.json': '36f08ad4b5e3cfcdc815274a47d44ee0a83a3d8c38eb5827e386fa511a99450e',
          'dev_predictions.jsonl': '64d2935683d27af14eec78d0fb106f4c3743a5c0148599a003660e7bd948f6ec',
          'dev_metrics.json': 'c4a1e17bc399b6bfd2b094ee2e51d9c4a4230b5b9f6896d25953de362a3fc5e1'}
HOLDOUT_SEED = 20261226
SEALED_LABELS_SALTED_SHA = '5182daf561e9fe9b0dc3d4664200274a2d743f266e2f0351c21a23b37b7debf5'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', type=Path, required=True)
    ap.add_argument('--frozen', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--check-only', action='store_true', help='stop after the Dev fidelity check; touches no holdout email')
    a = ap.parse_args()
    if sha(TRAINER.read_bytes()) != TRAINER_SHA:
        sys.exit('STOP trainer SHA-256 mismatch')
    spec = importlib.util.spec_from_file_location('phish_traindev', TRAINER)
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    for name, h in T.PINS.items():
        got = sha((a.ref / name).read_bytes())
        if got != h:
            sys.exit(f'STOP {name} SHA-256 {got} != {h}')
    for name, h in FROZEN.items():
        got = sha((a.frozen / name).read_bytes())
        if got != h:
            sys.exit(f'STOP frozen {name} SHA-256 {got} != {h}')
    print('inputs and frozen artifacts verified', flush=True)
    if (a.ref / 'holdout_labels.jsonl').exists():
        sys.exit('STOP a holdout label file is present next to the corpus; refusing to run')

    corpus = [json.loads(l) for l in (a.ref / 'corpus.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    conf = json.loads((a.ref / 'confusables.json').read_text(encoding='utf-8'))
    pert = T.load_perturb(a.ref / 'perturb.py')
    assert pert.CONFUSABLES == conf
    norm = T.make_normalizer(conf)
    M = json.loads((a.frozen / 'models.json').read_text(encoding='utf-8'))
    TH = json.loads((a.frozen / 'thresholds.json').read_text(encoding='utf-8'))

    def tfidf(m):
        t = T.Tfidf()
        t.vocab, t.idf = m['vocab'], m['idf']
        return t
    tf1, tf3 = tfidf(M['D1']), tfidf(M['D3'])
    n3 = len(tf3.vocab)
    models = {d: (M[d]['w'], M[d]['b']) for d in ('D1', 'D2', 'D3')}

    def text(s, b):
        return s + '\n' + b

    def feats(det, e, s, b):
        if det == 'D1':
            return tf1.transform(text(s, b))
        if det == 'D2':
            return dict(enumerate(T.d2_features(e, s, b)))
        ns, nb = norm(s), norm(b)
        x = tf3.transform(text(ns, nb))
        x.update({n3 + i: v for i, v in enumerate(T.d2_features(e, ns, nb))})
        return x

    def version(e, v, seed):
        if v == 'unpert':
            return e['subject'], e['body']
        return (pert.perturb(e['subject'], v, seed, e['email_id'] + ':subject'),
                pert.perturb(e['body'], v, seed, e['email_id'] + ':body'))

    # 1. Fidelity check: rebuild the posted Dev predictions from the frozen files.
    labels = {r['email_id']: r for r in map(json.loads, (a.ref / 'traindev_labels.jsonl').read_text().splitlines())}
    dev = [e for e in corpus if e['split'] == 'development']
    rebuilt = []
    for det in ('D1', 'D2', 'D3'):
        th = TH[det]['threshold']
        for v in T.VERSIONS:
            for e in dev:
                s = T.score(models[det], feats(det, e, *version(e, v, T.DEV_SEED)))
                rebuilt.append(dict(detector=det, version=v, email_id=e['email_id'], template_id=e['template_id'],
                                    label=labels[e['email_id']]['label'], score=s, flagged=s >= th))
    rb = ''.join(json.dumps(p, sort_keys=True) + '\n' for p in rebuilt).encode('utf-8')
    if sha(rb) != FROZEN['dev_predictions.jsonl']:
        sys.exit(f'STOP rebuilt dev predictions {sha(rb)} differ from the posted file')
    print('fidelity check passed: frozen models rebuild dev_predictions.jsonl byte-identically', flush=True)
    del labels  # train/dev labels are not used for anything below
    if a.check_only:
        print('CHECK ONLY: stopping before any holdout email is perturbed or scored', flush=True)
        return

    # 2. Holdout: perturb with the holdout seed and score at the frozen thresholds. No labels.
    hold = [e for e in corpus if e['split'] == 'holdout']
    assert len(hold) == 120
    preds = []
    for det in ('D1', 'D2', 'D3'):
        th = TH[det]['threshold']
        for v in T.VERSIONS:
            for e in hold:
                s = T.score(models[det], feats(det, e, *version(e, v, HOLDOUT_SEED)))
                preds.append(dict(detector=det, version=v, email_id=e['email_id'], template_id=e['template_id'],
                                  score=s, flagged=s >= th))
        print(f'{det} scored {len(hold) * len(T.VERSIONS)} holdout items', flush=True)
    assert len(preds) == 2160
    changed = {v: sum(version(e, v, HOLDOUT_SEED) != (e['subject'], e['body']) for e in hold) for v in T.FAMILIES}

    a.out.mkdir(parents=True, exist_ok=True)
    pt = ''.join(json.dumps(p, sort_keys=True) + '\n' for p in preds)
    (a.out / 'holdout_predictions.jsonl').write_text(pt, encoding='utf-8')
    info = dict(protocol_sha256='efe59ee1e13d36a0b67d5670b2563d4322686707020c40cfe83c312fdb152050',
                holdout_seed=HOLDOUT_SEED, n_holdout_emails=len(hold), n_predictions=len(preds),
                holdout_emails_changed_by_family=changed, thresholds={d: TH[d]['threshold'] for d in TH},
                input_pins=T.PINS, frozen_pins=FROZEN, trainer_sha256=TRAINER_SHA,
                holdout_runner_sha256=sha(Path(__file__).read_bytes()),
                sealed_labels_salted_sha256=SEALED_LABELS_SALTED_SHA, labels_read=False, python=sys.version)
    it = json.dumps(info, indent=1, sort_keys=True) + '\n'
    (a.out / 'holdout_run_info.json').write_text(it, encoding='utf-8')
    hashes = dict(FROZEN)
    hashes['holdout_predictions.jsonl'] = sha(pt.encode('utf-8'))
    hashes['holdout_run_info.json'] = sha(it.encode('utf-8'))
    sums = ''.join(f'{h}  {n}\n' for n, h in sorted(hashes.items()))
    (a.out / 'SHA256SUMS_cumulative.txt').write_text(sums)
    print('changed', changed)
    print('HOLDOUT DONE', json.dumps(hashes), 'cumulative', sha(sums.encode()), flush=True)

if __name__ == '__main__':
    main()
