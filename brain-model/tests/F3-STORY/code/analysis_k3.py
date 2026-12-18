"""Conditional K3 re-check (pre-registered rule, script written after the hash; see deviations D3).
Story-1 primary cell rebuilt from cache/feat_k3 (FD, dFD, GS regressed out). K3 fires if the pairwise gap < +0.03.
usage: python -I code/analysis_k3.py <story1> [other stories for the HAND PCA ...]"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis as A

def main(story, others):
    sel = json.load(open(A.ROOT / "results" / "results.json")).get("selected_ubm_arm", "ubm_time")
    other_feats = [A.load_story(o)[1] for o in others]            # normal features, as in the main run
    A.F = A.ROOT / "cache" / "feat_k3"
    people, feats, excl = A.load_story(story)
    if other_feats:
        A.add_pca(feats, other_feats, "hand_ts", "hand_ts_pca")
    arms = A.HAND_ARMS + [sel, sel.replace("ubm", "perm"), "fd_ts", "gs_ts"]
    ev = A.evaluate(feats, arms)
    rng = np.random.default_rng(20261219)
    b = A.story_block(story, people, feats, ev, sel, rng)
    pair = b["primary"]["pair"]
    out = dict(story=story, n_people=len(people), exclusions=excl, selected=sel, pca_from=others,
               primary=b["primary"], K1_perm=b.get("K1_perm"), K3_after_regression=b["K3_motion_gs"],
               arms=b["arms"], K3_fires=bool(pair["gap"] < A.MARGIN))
    json.dump(out, open(A.ROOT / "results" / "k3_regressed.json", "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("n_people", "selected", "K3_fires")}), json.dumps({k: pair[k] for k in ("hand_best", "ubm_value", "hand_value", "gap", "p_boot", "p_shift")}))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
