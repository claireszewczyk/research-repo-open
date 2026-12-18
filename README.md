# Open research, December 2026

This repo holds every test from a month of independent research by Claire Szewczyk, nulls and killed results included. The write-up, with filters and plain-language summaries, is at https://claireszewczyk.com/open-research/.

There are two projects.

**brain-model/** has 61 pre-registered tests and one audit of Meta's Universal Brain Model (UBM), an AI trained on human brain recordings. Most asked whether it could find patterns in signals it was never built for, like ivy plants in the rain, earthquakes, sleeping mice and killer whale calls. Each test compared the model with handcrafted measurements an expert would pick and with the same network with its weights scrambled. Three tests cleared their pre-registered bar, 9 were weak, 40 null, 6 killed and 3 couldn't run. None of the three is a discovery, and `brain-model/registry.csv` keeps their caveats in view.

**public-records/** has 11 studies that joined overlooked public datasets, such as power outages and fatal crashes, or solar storms and bird strikes. Seven were null, one was killed and three stopped at a power check. The plans and code for the last six aren't here, only their results.

## How the tests were run

Before each test the question, the method and the bar for a real result were written down, and the plan file was fingerprinted with SHA-256 so later edits would show. Those plan files are unchanged, so their fingerprints match the registry. They weren't filed with an outside registry.

Claire set the direction, the rules and the bar each test had to clear. Claude, an AI assistant made by Anthropic, wrote and ran the code and drafted the write-ups under her direction.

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
