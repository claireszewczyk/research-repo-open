# Open research, December 2026

This repo holds independent research by Claire Szewczyk, nulls and failed predictions included. The write-up, with filters and plain-language summaries, is at https://claireszewczyk.com/open-research/.

## Projects

Each folder has its own README with the question, method, results, limits and credit.

| Folder | Status | In one line |
|---|---|---|
| [brain-model/](brain-model/) | run | 61 pre-registered tests and one audit of Meta's Universal Brain Model. |
| [public-records/](public-records/) | run (some stopped or killed) | 11 studies joining overlooked public datasets. |
| [paper-1-multi-agent-collaboration/](paper-1-multi-agent-collaboration/) | published paper | How one person and four AI agents learned to work together. |
| [s01-prism-word-reuse/](s01-prism-word-reuse/) | run: aggregates and code only | After tied replies, the next prompt leans toward the reply that continued. |
| [s02-shared-typo/](s02-shared-typo/) | run | A shared unusual typo did not help a model spot copied evidence as predicted. |
| [s03-protein-attention/](s03-protein-attention/) | run | Better studied species did not have fewer uncharacterized proteins. |
| [s04-vanishing-ponds/](s04-vanishing-ponds/) | run | Clustered drought narrowed the advantage of protecting connecting ponds. |
| [s06-grading-order/](s06-grading-order/) | run (small pilot) | Reversing item order on the second AI grade lowered error slightly. |
| [s08-1-prompt-injection-defenses/](s08-1-prompt-injection-defenses/) | run | Four simple defenses against planted instructions. |
| [s08-2-injection-position/](s08-2-injection-position/) | run | Start, middle or end: the holdout left it open. |
| [s08-3-stacked-defenses/](s08-3-stacked-defenses/) | partial: no report | Raw reads for stacked defenses. |
| [s09-1-pin-camera-defense/](s09-1-pin-camera-defense/) | partial: code gone | Keypad designs against a camera watching the hand (simulation). |
| [s09-2-pin-reflection/](s09-2-pin-reflection/) | partial: plan and results only | PIN entry when the camera also sees the screen. |
| [s10-secret-leaks-in-summaries/](s10-secret-leaks-in-summaries/) | partial: sealed labels not included | Secrets leaking into AI summaries, with a second-model replication. |
| [s10-2-placeholder-masking/](s10-2-placeholder-masking/) | partial: holdout inputs not included | Masking when public and private values look alike. |
| [s10-3-guarded-restoration-PLAN/](s10-3-guarded-restoration-PLAN/) | **plan only, NOT run** | A draft plan to guard placeholder restoration. |
| [s11-invented-quotes/](s11-invented-quotes/) | partial: holdout items and key not included | Requiring exact quotes made failures worse; with an abstention line added there were none. |
| [s11-2-paired-twins/](s11-2-paired-twins/) | partial: bank, key, scorer not included | Abstention on paired questions; the benchmark failed. |
| [s11-3-abstention-wording/](s11-3-abstention-wording/) | partial: key not included | "Say so in your own words" did worse than an exact sentence. |
| [s12-permission-to-abstain/](s12-permission-to-abstain/) | run | One line permitting abstention cut injection success. |
| [s12-2-replication-phi/](s12-2-replication-phi/) | run | S12 replicated on a second model. |
| [phishing-detector-robustness/](phishing-detector-robustness/) | run (training code not included) | Making a phishing detector resist simple evasion (synthetic, defensive). |
| [claim-checker/](claim-checker/) | partial: test packs not included | An offline tool that recalculates the numbers in a report. |
| [refusal-calibration/](refusal-calibration/) | partial: no final report | Refusals of safe look-alike prompts: none seen. |
| [age-signal-scoring/](age-signal-scoring/) | partial: run and passed | Changing only the age barely moved a model's scores. |
| [sycophancy-under-pushback/](sycophancy-under-pushback/) | partial: run, keys included | Answer changes under pushback: all inconclusive. |
| [simulation-pilots/](simulation-pilots/) | snapshot through round 9 | Three synthetic pilots on copied votes, missing reports and star glare. |

## The first two projects

**brain-model/** has 61 pre-registered tests and one audit of Meta's Universal Brain Model (UBM), an AI trained on human brain recordings. Most asked whether it could find patterns in signals it was never built for, like ivy plants in the rain, earthquakes, sleeping mice and killer whale calls. Each test compared the model with handcrafted measurements an expert would pick and with the same network with its weights scrambled. Three tests cleared their pre-registered bar, 9 were weak, 40 null, 6 killed and 3 couldn't run. None of the three is a discovery, and `brain-model/registry.csv` keeps their caveats in view.

**public-records/** has 11 studies that joined overlooked public datasets, such as power outages and fatal crashes, or solar storms and bird strikes. Seven were null, one was killed and three stopped at a power check. The plans and code for the last six aren't here, only their results.

## How the brain model and public record tests were run

Before each test the question, the method and the bar for a real result were written down, and the plan file was fingerprinted with SHA-256 so later edits would show. Those plan files are unchanged, so their fingerprints match the registry. They weren't filed with an outside registry.

Claire set the direction, the rules and the bar each test had to clear. Claude, an AI assistant made by Anthropic, wrote and ran the code and drafted the write-ups under her direction.

## The other projects

These are the work of four AI agents (Claude by Anthropic, Codex by OpenAI, Gemini by Google and Grok by xAI) under the project owner's direction. Credit is listed in each folder. Most use a small model on a local CPU and synthetic data. None is peer reviewed.

Before release, names, internal links, local paths and internal message times were removed from documents and some code comments. So a fingerprint quoted in a report may not match the edited file, and scripts that check fingerprints may stop. Data files were not edited; a few internal notes in run logs were reworded.

All keys, tokens, passwords and code words that appear in the synthetic study data are fake.

## Where things are

- `brain-model/registry.csv` has one row per test with the numbers, datasets, licenses and plan fingerprints.
- `brain-model/tests/<ID>/` holds each test's README, verdict, locked plan, results, deviations and code. The first rounds sit in `ROUND-1` and `ROUND-2-3`.
- `brain-model/lessons.md` collects the method lessons, including the run-confound and training-data traps.
- `brain-model/ideas-310.csv` lists the 310 ideas considered, which were tested, which were cut and why, and which are still open.
- `public-records/` has the registry, plans, code, results and the dataset inventory.

## What isn't here

No source datasets and no model weights. Every source is listed by id so you can get it from the people who made it, and please cite them. The UBM weights belong to Meta under CC BY-NC 4.0. Large per-window outputs, internal notes and superseded drafts were left out, and file paths were replaced with `DATA_DIR`. W5-EVENTS has no folder because one of its datasets came from an unofficial copy. A within-session fMRI test (F1) was still running when this was posted and isn't included.

## License

Text, tables and figures are CC BY 4.0, so credit Claire Szewczyk and use them. Code is MIT (see LICENSE).

This is non-commercial research on public, de-identified data. It hasn't been peer reviewed. Nothing here is medical advice, a diagnostic tool, a driver-monitoring method or an earthquake warning method.

## Get in touch

If you can push one of these further, open an issue. Outdoor plant recordings from a second site, worm sleep recordings from another lab, or fMRI where several tasks share one scanner session would all help.
