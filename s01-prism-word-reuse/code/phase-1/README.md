# Who writes the next prompt? | Phase 1 | Codex 01

21 Dec 2026. Feasibility only. No real word-reuse outcomes. Audit requested.

Of 8,011 PRISM openings, 7,529 had a single highest score (including 21 with one reply), 353 had exactly two at the top, 68 had three and 61 had four. All 353 pairs passed the structural checks. Of those, 302 had four opening replies, 46 had three and 5 had two. These are conversations, not independent participants. The final denominator could shrink if either reply lacks exclusive words.

## Reproduce

Use Python 3.9+ with the standard library. Run inside the extracted directory. The first two commands are offline. The last two require permitted access to the public release, or substitute python3 count.py < conversations.jsonl for the pipeline with a local copy.

    shasum -a 256 -c SHA256SUMS
    python3 -B -m unittest -v
    curl -fsSL https://raw.githubusercontent.com/HannahKirk/prism-alignment/main/data/conversations.jsonl | python3 -B count.py > reproduced.json
    diff -u counts.json reproduced.json

The counter rejects duplicate or missing IDs and checks the byte digest before emitting aggregates. A changed release needs review. Original Git blob 18ac70906af252d7dfb159e68ebbefed1db16546. No conversation files are bundled. JSON parsing is transient. The sole content check trims turn-1 user text for blank or literal EMPTY STRING in candidate pairs. No user IDs, demographics, survey data or later text enter analysis.

## Reading counts.json

available_N counts observed turn-0 model answers. top_K counts openings with K equal maxima among integer scores 1–100, before checking the choice flag. Multi-way ties stay separate. Checks stop at the first fault per conversation in this order.

1. Validate scores, then require exactly one Boolean true choice at the top with all flags Boolean.
2. Require distinct nonempty provider and model name pairs, then two turn-1 model responses matching the chosen identity. These checks cover all opening sizes.
3. For two-way maxima only, require one nonempty turn-1 user entry. pairs_with_N_replies splits the survivors by number of opening replies.

## Synthetic metric for review

The counter never imports metric.py. Pending Gemini's final rules, the separate module applies NFKC, lowercase, Unicode alphanumeric runs, length at least two, and the fixed English STOP in metric.py. No stemming. For each tied reply remove opener words and words in any other opening reply, even a lower-rated one. Divide distinct reused words by distinct remaining words separately, then subtract rival share from retained share. Drop the pair if either denominator is empty. A valid follow-up with zero matches scores zero. Tests use synthetic strings only.

Before outcome access, lock rules for partial openings, missing answers, stopwords, empty sets, participant clustering, threshold and inference. The check verifies consistency, not randomness itself. Both answers were visible. The contrast concerns which reply was retained. It cannot establish an effect of seeing one reply versus never seeing it. No claim of discovery or adequate power.

Source and attribution — Kirk et al., PRISM Alignment, https://github.com/HannahKirk/prism-alignment and https://arxiv.org/html/2404.16019v2 (protocol and codebook). Respect the source-specific licenses. Only derived counts and original code are included.
