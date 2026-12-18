"""POST-HOC / exploratory checks (not pre-registered). usage: exploratory.py INDIR OUTJSON"""
import json, os, sys
import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analysis as A


def main():
    indir, outp = sys.argv[1], sys.argv[2]
    seg, win = A.load(indir)
    yseg, keep = A.labels(seg)
    wm = yseg[win["seg"]] >= 0
    segid = win["seg"][wm]
    y = yseg[segid]
    persons = seg["sub"][segid]
    sess = np.array([f"{a}_{b}" for a, b in zip(seg["sub"][segid], seg["ses"][segid])])
    names = list(win["wnames"]) + list(seg["names"])
    H = A.zwithin(np.hstack([win["hand_R"][wm], seg["feats"][segid]]), sess)
    U = A.zwithin(win["ubm_R"][wm], sess)
    Ur = A.zwithin(win["ubm_rand"][wm], sess)
    R = {}
    # E1: single HAND features, sign-free within-person AUC (|AUC-0.5|), with mean signed AUC
    single = {}
    for j, n in enumerate(names):
        a = [roc_auc_score(y[persons == p], H[persons == p, j]) for p in np.unique(persons)
             if len(np.unique(y[persons == p])) == 2]
        t = stats.ttest_1samp(np.array(a) - 0.5, 0)
        single[n] = dict(mean_signed_auc=float(np.mean(a)), t=float(t.statistic), p=float(t.pvalue))
    R["E1_single_feature_auc"] = dict(sorted(single.items(), key=lambda kv: -abs(kv[1]["t"])))
    # E2: HAND without time-in-block, and UBM+HAND without time-in-block
    keepcols = [j for j, n in enumerate(names) if n != "t_in_block"]
    res = {}
    for k, X in {"HAND_no_time": H[:, keepcols], "UBM+HAND_no_time": np.hstack([U, H[:, keepcols]]),
                 "time_only": H[:, [names.index("t_in_block")]]}.items():
        f = A.Folds(X, persons)
        res[k] = float(np.mean(list(A.per_person_auc(y, f.scores(y), persons).values())))
    R["E2_no_time"] = res
    # E3: does UBM predict time-in-block / HR better than chance? (what the embedding tracks)
    from sklearn.linear_model import RidgeCV
    from sklearn.model_selection import GroupKFold, cross_val_predict
    tr = {}
    for tgt in ("t_in_block", "hr", "seg_post_alpha", "seg_emg", "gsr_mean"):
        if tgt not in names:
            continue
        t = H[:, names.index(tgt)]
        for k, X in {"UBM_R": U, "UBM_rand": Ur}.items():
            pred = cross_val_predict(RidgeCV(alphas=np.logspace(-1, 4, 6)), X, t, groups=persons, cv=GroupKFold(5))
            tr[f"{tgt}~{k}"] = float(np.corrcoef(pred, t)[0, 1])
    R["E3_ubm_tracks_r"] = tr
    # E4: windows per person, label balance
    R["E4_windows_per_person"] = {p: int((persons == p).sum()) for p in np.unique(persons)}
    R["E4_deep_frac_per_person"] = {p: float(y[persons == p].mean()) for p in np.unique(persons)}
    # E5: rating distribution
    R["E5_depth_counts"] = {str(k): int(v) for k, v in zip(*np.unique(seg["depth"], return_counts=True))}
    with open(outp, "w") as fh:
        json.dump(R, fh, indent=1)
    top = list(R["E1_single_feature_auc"].items())[:10]
    print(json.dumps(dict(top=top, E2=R["E2_no_time"], E3=R["E3_ubm_tracks_r"], E5=R["E5_depth_counts"]), indent=1))


if __name__ == "__main__":
    main()
