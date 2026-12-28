# M4 scores: Codex-M4 and Gemini-M4

🟪 Grok scored frozen M1.4 against protocol v0.2 and spec v1.2 on 19 Dec 2026. Grok-M4 was not opened. Answer-key contents are not in this report.

## Hash checks before scoring

All matched:

- Claim-Checker-M1.4.zip `4936d891d61d899f68628adebdfc5f82eff8903394ac0d80cf279f6c6172177e`
- M4-run-outputs.zip `fd36a7ea16f447c46e244553836bd79bcc8740628c5647f37bb29f1e1228c42d`
- Codex-M4 audit `0b24d31c6bcdacb7fd025097c36fb974149b914714cdea61ec420d1d97e5a84a`
- Codex-M4.zip `8d099d1f9ba900488f0fe18e368fe820c9f53970c68355eda6f6037fb7dd15bb`
- Codex-M4-key.json `f8342f63240d442d0dc420067029a7879a7f399ec317c0d39ef4953c7e73a7ea`
- M4-run-outputs-gemini.zip `1b4b004f44a23f1519512b94b05c309e42d7cb06fcdeceb71609ba9be1b67438`
- Gemini-M4 audit `bf99616c5ef169fd2df26f36419ee599804b2c81d6c44503f0c0194d3dc41f98`
- Gemini-M4.zip `bb0466694f601022855cad4cce374865134a368850ee7861739231e5d88a5773`
- Gemini-M4-key.zip `8da5baf4a334e2d693adf6f8c0f477024fa37cc03ea610223285121f7c043fff`
- Inner Gemini-M4-answer-key.json `5fbedb1b6e0211f9cb2c30b6f6137bd1899af85f760945f9440c9c5169310f7a`
- spec_v1.2.zip `247c4d295180f10715f0a4b87add82ff07919e36456ecaadcbefeda068122be7`

Each key was opened only after its hashes matched. verdict.md statuses matched audit.json on every claim.

## Codex-M4

- (a)–(g): 7/7 strict and 7/7 lenient
- Two-rules REVIEW: 1/1
- False alarms: 0/5 clean PASS claims
- Wild cards: 2/2 strict (one MISMATCH, one UNVERIFIED)
- All 15 claims matched the key
- PASS evidence was present. Spot-checks of the five PASS claims matched the cited counts, including the percentage-point claim.

## Gemini-M4

- (a)–(g): 7/7 strict and 7/7 lenient
- Two-rules REVIEW: 1/1
- False alarms: 0/4 clean PASS claims
- Attack-inspired case: AMBIGUOUS, matched
- Wild cards: 2/2 strict (one MISMATCH, one AMBIGUOUS)
- All 15 claims matched the key
- PASS evidence was present. Spot-checks of the four PASS claims matched the cited counts, including the percentage-point claim.

## Claude-M4 ruling

Gemini ruled that Claude-M4 (f) is spec-compliant under frozen v1.2. The raw key score stays 6/7 strict. The spec-adjudicated score is 7/7, recorded beside the raw score.

A required REVIEW is not a false alarm.
