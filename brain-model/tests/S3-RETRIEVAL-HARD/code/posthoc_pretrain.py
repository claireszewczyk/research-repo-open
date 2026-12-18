"""D-2: pretraining-overlap split (written before any retrieval metric existed).

Reads results/results.json (from analyze.py, unchanged) and writes results/pretrain_split.json and
results/pretrain_split.md. Uses the hashed 8-test Holm family and kills as they are; only the lab set
counted by the pass rule changes.
"""
import json
import os

RES = os.environ.get("S3_RES", "DATA_DIR/ubm-research/s3_hardbase/results")
IN_PRETRAIN = {"hmc": "likely (Alvarez2022Haaglanden in eeg.yaml extended; ~16/20 nights outside NeuralBench test split)",
               "zan": "no", "eesm": "no", "france": "no", "cuba": "no"}
CLEAN_SLEEP = ["zan", "eesm"]
CLEAN_ALL = ["zan", "eesm", "france", "cuba"]


def main():
    R = json.load(open(f"{RES}/results.json"))
    V = R["verdict"]["labs"]
    rows, cnt = [], {"NW": [0, 0], "ALL": [0, 0]}
    for n, r in V.items():
        lab, tag = n.split(":")
        rows.append(dict(test=n, in_pretraining=IN_PRETRAIN[lab], **r))
        if lab in (CLEAN_SLEEP if tag == "NW" else CLEAN_ALL):
            cnt[tag][0] += r["pass_before_kills"]; cnt[tag][1] += r["pass_after_kills"]
    nw_need, all_need = len(CLEAN_SLEEP), 3
    before = cnt["NW"][0] >= nw_need and cnt["ALL"][0] >= all_need
    after = cnt["NW"][1] >= nw_need and cnt["ALL"][1] >= all_need
    one = cnt["NW"][1] >= nw_need or cnt["ALL"][1] >= all_need
    sec = "STRONG" if (before and after) else "KILLED" if before else "WEAK(one co-primary)" if one else "no pass"
    out = dict(rule=f"clean labs only: P-NW pass in all of {CLEAN_SLEEP} AND P-ALL pass in >=3 of {CLEAN_ALL}",
               counts={t: dict(before=int(c[0]), after=int(c[1])) for t, c in cnt.items()},
               secondary_outcome=sec, primary_verdict=R["verdict"]["verdict"], rows=rows)
    json.dump(out, open(f"{RES}/pretrain_split.json", "w"), indent=1)
    md = ["# D-2 pretraining-overlap split", "", f"Rule: {out['rule']}", "",
          f"Primary (hashed) verdict: **{out['primary_verdict']}**; clean-labs secondary: **{sec}**", "",
          "| test | in UBM pretraining | Δ vs HARD* | Holm p | pass before kills | pass after kills | kills |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['test']} | {r['in_pretraining'].split(' (')[0]} | {r['delta']:+.3f} | {r['holm_p']:.3f} | "
                  f"{r['pass_before_kills']} | {r['pass_after_kills']} | {', '.join(r['kills']) or '-'} |")
    open(f"{RES}/pretrain_split.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
