"""Stream the pinned public release. No tokenizer, text output or row export."""
from collections import Counter
import hashlib
import json
import sys

SHA256 = '55ec67a194ca59d567b57acaeab813cb30abe801e73f9e495597a77ab674d638'


def identity(m):
    return (m['model_provider'], m['model_name'])


def measure(history, counts):
    counts['openings'] += 1
    def messages(turn, role):
        return [m for m in history if m['turn'] == turn and m['role'] == role]
    replies = messages(0, 'model')
    n = len(replies)
    counts[f'available_{n}'] += 1
    if len(messages(0, 'user')) != 1 or not 1 <= n <= 4:
        raise ValueError('unexpected opening')
    if any(type(m.get('score')) is not int or not 1 <= m['score'] <= 100 for m in replies):
        counts['score_fault'] += 1
        return
    top = max(m['score'] for m in replies)
    k = sum(m['score'] == top for m in replies)
    counts[f'top_{k}'] += 1
    chosen = [m for m in replies if m.get('if_chosen') is True]
    if (any(type(m.get('if_chosen')) is not bool for m in replies)
            or len(chosen) != 1 or chosen[0]['score'] != top):
        counts['choice_fault'] += 1
        return
    if len(set(map(identity, replies))) != n or any(not all(identity(m)) for m in replies):
        counts['identity_fault'] += 1
        return
    continued = messages(1, 'model')
    if len(continued) != 2 or any(identity(m) != identity(chosen[0]) for m in continued):
        counts['continuation_fault'] += 1
        return
    if k != 2:
        return
    follow = messages(1, 'user')
    if len(follow) != 1:
        counts['pair_followup_fault'] += 1
        return
    if follow[0]['content'].strip() in ('', 'EMPTY STRING'):
        counts['pair_empty_followup'] += 1
        return
    counts['pairs_after_checks'] += 1
    counts[f'pairs_with_{n}_replies'] += 1


def count(lines):
    seen = set()
    digest = hashlib.sha256()
    counts = Counter(dict.fromkeys(('score_fault','choice_fault','identity_fault',
        'continuation_fault','pair_followup_fault','pair_empty_followup','pairs_after_checks'), 0))
    for line in lines:
        digest.update(line)
        row = json.loads(line)
        key = row['conversation_id']
        if not key or key in seen:
            raise ValueError('missing or repeated conversation ID')
        seen.add(key)
        measure(row['conversation_history'], counts)
    if digest.hexdigest() != SHA256:
        raise ValueError('release digest mismatch')
    return dict(input_sha256=SHA256, counts=counts)


if __name__ == '__main__':
    print(json.dumps(count(sys.stdin.buffer), sort_keys=True, indent=2))
