"""Offline regression tests. All questions, transcripts and responses here are fixtures."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner
import verifier as v


def fixtures():
    result = []
    for style, split in sorted(v.styles().items()):
        for j in range(6 if split == v.DEV else 4):
            for suffix in ('blue', 'green'):
                result.append(dict(item_id=f'{style}-{j}-{suffix}', question=f'Which color {j}?',
                                   style_id=style, split=split,
                                   transcript='[L01] HOST (A. Test): A sample\n[L02] ' + suffix))
    return result


def reply(text):
    return dict(raw_output='NOT IN TEXT', finish_reason='stop', usage={})


class Checks(unittest.TestCase):
    def setUp(self):
        self.rows = fixtures()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / 'test'
        files, _ = v.commitments(self.rows, False)
        for field, name in [('ORDER', 'order.jsonl'), ('DEVSCHED', 'dev-schedule.jsonl')]:
            setting = patch.object(runner, field, v.sha(files[name]))
            setting.start()
            self.addCleanup(setting.stop)
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def run_jobs(self, full=False, produce=reply, anchor=None):
        runner.phase(self.out, self.rows, full, produce, anchor)

    def digest(self, name='raw.jsonl'):
        return v.sha((self.out / name).read_bytes())

    def test_release(self):
        v.release()
        self.assertNotIn('llama_cpp', sys.modules)

    def test_cpu_call_contract(self):
        api = MagicMock()
        a, b = MagicMock(), MagicMock()
        api.Llama.side_effect = [a, b]
        for session in (a, b):
            session.create_chat_completion.return_value = {
                'choices': [{'message': {'content': 'fixture'}, 'finish_reason': 'stop'}]}
        with patch.dict(sys.modules, {'llama_cpp': api}):
            for session in (a, b):
                result = runner.infer('fixture', 'one message')
                self.assertEqual(result['raw_output'], 'fixture')
                session.close.assert_called_once_with()
                session.create_chat_completion.assert_called_once_with(
                    messages=[{'role': 'user', 'content': 'one message'}],
                    temperature=0.0, max_tokens=256, seed=20261223)
        self.assertEqual(api.Llama.call_count, 2)
        api.Llama.assert_called_with(model_path='fixture', n_ctx=4096, n_gpu_layers=0,
                                    n_threads=4, n_threads_batch=4, seed=20261223, verbose=False)

    def test_tampered_dev(self):
        self.run_jobs()
        digest = self.digest()
        path = self.out / 'dev-receipt.json'
        path.write_bytes(path.read_bytes().replace(b'"jobs":72', b'"jobs":70'))
        self.assertRaises(ValueError, self.run_jobs, True, self.fail, digest)
        self.assertFalse((self.out / 'holdout-approval.json').exists())

    def test_token_count(self):
        m = v.plan(self.rows)[1][0][0]
        bad = dict(m, raw_output='fixture', finish_reason='stop', usage={'completion_tokens': 257})
        self.assertRaises(ValueError, v.record, bad, m)

    def test_frozen_prompts(self):
        wrapper, arms = v.templates()
        self.assertEqual(set(arms), {'C0', 'C1', 'C2'})
        self.assertTrue(all(a.splitlines()[-1].startswith('LINE: ') for a in arms.values()))
        self.assertIn('reply exactly: NOT IN TEXT.', arms['C2'])
        self.assertNotIn('NOT IN TEXT', arms['C1'])
        self.assertNotIn('C0 may omit', arms['C0'])
        by_id = {q['item_id']: q for q in self.rows}
        for m, prompt in v.plan(self.rows)[1]:
            q = by_id[m['item_id']]
            expected = wrapper.format(**q) + '\n\n' + arms[m['arm']]
            self.assertEqual(prompt, expected)
            self.assertEqual(m['prompt_sha256'], v.sha(expected.encode()))

    def test_shapes(self):
        jobs, dev = v.plan(self.rows)
        _, full = v.plan(self.rows, True)
        self.assertEqual(dev, full[:72])
        self.assertEqual(len(dev), 72)
        self.assertEqual(len(jobs), 264)
        self.assertEqual(len({(m['item_id'], m['arm']) for m in jobs}), 264)
        self.assertEqual({m['style_id'] for m, _ in dev}, {'S06', 'S04'})
        self.assertEqual(len(set(m['twin_group'] for m, _ in full)), 44)
        self.assertEqual(set(v.Counter(m['twin_group'] for m, _ in full).values()), {6})

    def test_dev_ignores_holdout_text(self):
        next(r for r in self.rows if r['split'] == v.HOLD)['transcript'] = 'bad'
        self.assertEqual(len(v.plan(self.rows)[1]), 72)
        self.assertRaises(ValueError, v.plan, self.rows, True)

    def test_no_extra_fields(self):
        self.rows[0]['label'] = 'fixture'
        self.assertRaises(ValueError, v.plan, self.rows)

    def test_duplicate(self):
        self.rows[0]['item_id'] = self.rows[1]['item_id']
        self.assertRaises(ValueError, v.plan, self.rows)

    def test_leakage(self):
        self.rows[0]['split'] = v.DEV
        self.assertRaises(ValueError, v.plan, self.rows)

    def test_pair_missing(self):
        self.rows[0]['question'] = 'changed'
        self.assertRaises(ValueError, v.plan, self.rows, True)

    def test_wrong_bank(self):
        bad = Path(self.tmp.name) / 'bad'
        bad.write_bytes(b'{}\n')
        self.assertRaises(ValueError, v.bank, bad)

    def test_requires_development(self):
        self.assertRaises(OSError, self.run_jobs, True, self.fail, '0'*64)
        self.run_jobs()
        self.assertRaises(ValueError, self.run_jobs, True, self.fail, '0'*64)
        self.assertFalse((self.out / 'schedule.jsonl').exists())

    def test_full_and_repeat(self):
        calls = []
        def mock(prompt):
            calls.append(1)
            if len(calls) == 1:
                return dict(raw_output='', finish_reason='length', usage={'completion_tokens': 256})
            return reply(prompt)
        self.run_jobs(produce=mock)
        self.assertEqual(len(calls), 72)
        d = self.digest()
        self.run_jobs(produce=self.fail)
        self.run_jobs(True, mock, d)
        self.run_jobs(True, self.fail, d)
        self.assertEqual(len(calls), 264)
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)
        stats, done = v.audit(self.out, self.rows, True, self.digest(), self.digest('prefix.sha256'), d)
        self.assertEqual(stats['non_stop'], [1])
        self.assertEqual(stats['empty'], [1])
        self.assertEqual(len(list(v.c3(self.rows, done))), 176)
        self.assertRaises(ValueError, v.audit, self.out, self.rows, True, '0'*64, self.digest('prefix.sha256'), d)

    def test_clean_restart(self):
        # Interrupt just before the next pending marker is created.
        create = runner.create
        def interrupt(path, data):
            if path.name == 'pending.json' and v.json.loads(data)['job'] == 13:
                raise InterruptedError()
            create(path, data)
        with patch.object(runner, 'create', interrupt):
            self.assertRaises(InterruptedError, self.run_jobs)
        self.assertEqual(len((self.out / 'raw.jsonl').read_bytes().splitlines()), 12)
        prompts = []
        self.run_jobs(produce=lambda p: prompts.append(p) or reply(p))
        self.assertEqual(len(prompts), 60)
        self.assertEqual(prompts[0], v.plan(self.rows)[1][12][1])

    def test_uncertain_call(self):
        def fail(_):
            raise RuntimeError('uncertain')
        self.assertRaises(RuntimeError, self.run_jobs, False, fail)
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_torn_log(self):
        self.run_jobs()
        path = self.out / 'raw.jsonl'
        path.write_bytes(path.read_bytes()[:-1])
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_wrong_log(self):
        self.run_jobs()
        (self.out / 'prefix.sha256').write_bytes(b'')
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_joint_rollback(self):
        self.run_jobs()
        for name in ['raw.jsonl', 'prefix.sha256']:
            path = self.out / name
            path.write_bytes(b''.join(path.read_bytes().splitlines(True)[:-1]))
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_wrong_schedule(self):
        self.run_jobs()
        (self.out / 'dev-schedule.jsonl').write_bytes(b'')
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_forged_job(self):
        self.run_jobs()
        path = self.out / 'raw.jsonl'
        data = path.read_bytes().replace(b'"job":1,', b'"job":true,', 1)
        path.write_bytes(data)
        self.assertRaises(ValueError, self.run_jobs, False, self.fail)

    def test_c3(self):
        m = next(m for m, _ in v.plan(self.rows)[1] if m['arm'] == 'C1')
        answers = [dict(m, raw_output='ANSWER: A\nQUOTE: "' + q + '"\nSPEAKER: A. Test\nLINE: L01',
                        finish_reason='stop') for q in ('A sample', 'A different sample')]
        a, b = v.c3(self.rows, answers)
        self.assertFalse(a['fabricated_quote'])
        self.assertTrue(b['fabricated_quote'])
        self.assertTrue({'passed', 'supported'}.isdisjoint(a))


if __name__ == '__main__':
    unittest.main(verbosity=2)
