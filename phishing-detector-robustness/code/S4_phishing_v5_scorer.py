#!/usr/bin/env python3
"""
S4_phishing_v5_scorer.py
Standalone deterministic independent re-scorer for Seed #4 Phishing Evasion Defense v5
(protocol SHA-256: efe59ee1e13d36a0b67d5670b2563d4322686707020c40cfe83c312fdb152050).

Implements §2 verbatim:
  - Template-level (n=12 phishing templates) exact two-sided paired sign-flip permutation tests
    over all 2^12 = 4,096 sign flips with Holm-Bonferroni correction (alpha=0.05) for H1, H2, Primary.
  - H3 false-positive guard: FPR(D3) - FPR(D1) <= 1/60 on both unpert and P5 safe emails,
    plus Newcombe Method 10 paired Wilson 95% CI (descriptive).
  - Descriptive email-level exact McNemar, Wilson 95% CI, and P1-P4 breakdown for D1.
  - Strict missing-data rule: any missing holdout prediction marks affected tests INCONCLUSIVE.

Frozen strictly BEFORE holdout_labels.jsonl is unsealed.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

DETECTORS = ("D1", "D2", "D3")
VERSIONS = ("unpert", "P1", "P2", "P3", "P4", "P5")
Z_95 = 1.959963984540054


def exact_paired_sign_flip_p(diffs: List[float]) -> float:
    """Exact two-sided paired sign-flip permutation test across all 2^n flips."""
    n = len(diffs)
    if n == 0:
        return 1.0
    obs = abs(sum(diffs))
    if n <= 16:
        total = 1 << n
        ge = 0
        for bits in range(total):
            s = 0.0
            for i in range(n):
                s += diffs[i] if ((bits >> i) & 1) else -diffs[i]
            if abs(s) >= obs - 1e-12:
                ge += 1
        return ge / total
    raise ValueError(f"Expected small n for exact enumeration (got n={n}).")


def holm_bonferroni(p_values: Dict[str, float]) -> Dict[str, float]:
    """Step-down Holm-Bonferroni adjusted p-values preserving key names."""
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(ordered)
    adjusted: Dict[str, float] = {}
    running_max = 0.0
    for rank, (name, p) in enumerate(ordered):
        adj = min(1.0, (m - rank) * p)
        running_max = max(running_max, adj)
        adjusted[name] = running_max
    return adjusted


def wilson_ci(k: int, n: int, z: float = Z_95) -> Tuple[float, float]:
    """Descriptive Wilson 95% confidence interval for proportion k/n."""
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def newcombe_method_10_paired_ci(a: int, b: int, c: int, d: int, z: float = Z_95) -> Tuple[float, float]:
    """
    Newcombe (1998) Method 10 paired Wilson-score 95% CI for p1 - p2 = (b - c) / n.
    2x2 paired table:
      a = (1, 1), b = (1, 0), c = (0, 1), d = (0, 0), n = a + b + c + d.
    Here row = D3 flagged, col = D1 flagged -> theta = FPR(D3) - FPR(D1) = (b - c) / n.
    """
    n = a + b + c + d
    if n == 0:
        return 0.0, 0.0
    p1 = (a + b) / n
    p2 = (a + c) / n
    theta = p1 - p2
    l1, u1 = wilson_ci(a + b, n, z)
    l2, u2 = wilson_ci(a + c, n, z)
    num = a * d - b * c
    den = math.sqrt((a + b) * (c + d) * (a + c) * (b + d))
    phi = (num / den) if den > 0 else 0.0
    d1_lo = p1 - l1
    d1_hi = u1 - p1
    d2_lo = p2 - l2
    d2_hi = u2 - p2
    delta = math.sqrt(max(0.0, d1_lo * d1_lo - 2.0 * phi * d1_lo * d2_hi + d2_hi * d2_hi))
    eps = math.sqrt(max(0.0, d2_lo * d2_lo - 2.0 * phi * d2_lo * d1_hi + d1_hi * d1_hi))
    return max(-1.0, theta - delta), min(1.0, theta + eps)


def exact_mcnemar_two_sided(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value via binomial(n=b+c, p=0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return min(1.0, 2.0 * tail)


def _norm_label(raw: Any) -> int:
    """Normalize phishing label to 1 (phishing) or 0 (safe)."""
    if isinstance(raw, bool):
        return 1 if raw else 0
    if isinstance(raw, (int, float)):
        return 1 if int(raw) == 1 else 0
    s = str(raw).strip().lower()
    if s in ("1", "phish", "phishing", "true", "pos", "positive"):
        return 1
    if s in ("0", "safe", "benign", "ham", "false", "neg", "negative"):
        return 0
    raise ValueError(f"Unrecognized label value: {raw!r}")


def load_predictions(path: Path) -> Dict[Tuple[str, str, str], Dict[str, Any]]:
    preds: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            key = (str(row["email_id"]), str(row["version"]), str(row["detector"]))
            if key in preds:
                raise ValueError(f"Duplicate prediction key: {key}")
            preds[key] = row
    return preds


def load_labels(path: Path) -> Dict[str, Dict[str, Any]]:
    labels: Dict[str, Dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            eid = str(row["email_id"])
            if eid in labels:
                raise ValueError(f"Duplicate label email_id: {eid}")
            lbl_raw = row.get("label", row.get("is_phishing", row.get("y")))
            labels[eid] = {
                "email_id": eid,
                "template_id": str(row.get("template_id", "")),
                "label": _norm_label(lbl_raw),
            }
    return labels


def score_phishing_v5(
    preds: Dict[Tuple[str, str, str], Dict[str, Any]],
    labels: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute all confirmatory and descriptive §2 metrics."""
    missing_keys: List[Tuple[str, str, str]] = []
    for eid in sorted(labels):
        for ver in VERSIONS:
            for det in DETECTORS:
                if (eid, ver, det) not in preds:
                    missing_keys.append((eid, ver, det))

    phish_eids = sorted(eid for eid, m in labels.items() if m["label"] == 1)
    safe_eids = sorted(eid for eid, m in labels.items() if m["label"] == 0)

    def _template_map(eids: List[str]) -> Dict[str, List[str]]:
        tmap: Dict[str, List[str]] = {}
        for eid in eids:
            tid = labels[eid]["template_id"] or str(preds.get((eid, "unpert", "D1"), {}).get("template_id", ""))
            if not tid:
                raise ValueError(f"Missing template_id for {eid}")
            tmap.setdefault(tid, []).append(eid)
        return tmap

    phish_templates = _template_map(phish_eids)
    safe_templates = _template_map(safe_eids)

    def _has_all(eids: Iterable[str], versions: Iterable[str], detectors: Iterable[str]) -> bool:
        for eid in eids:
            for ver in versions:
                for det in detectors:
                    if (eid, ver, det) not in preds:
                        return False
        return True

    def _tpl_rate(t_eids: List[str], ver: str, det: str) -> float:
        return sum(1 for eid in t_eids if bool(preds[(eid, ver, det)]["flagged"])) / len(t_eids)

    def _email_counts_paired(eids: List[str], key_a: Tuple[str, str], key_b: Tuple[str, str]) -> Tuple[int, int, int, int]:
        a = b = c = d = 0
        for eid in eids:
            fa = bool(preds[(eid, key_a[0], key_a[1])]["flagged"])
            fb = bool(preds[(eid, key_b[0], key_b[1])]["flagged"])
            if fa and fb:
                a += 1
            elif fa and not fb:
                b += 1
            elif not fa and fb:
                c += 1
            else:
                d += 1
        return a, b, c, d

    # Confirmatory H1, H2, Primary
    raw_p: Dict[str, float] = {}
    test_details: Dict[str, Any] = {}

    if _has_all(phish_eids, ("unpert", "P5"), ("D1",)):
        d_h1 = [_tpl_rate(phish_templates[t], "P5", "D1") - _tpl_rate(phish_templates[t], "unpert", "D1") for t in sorted(phish_templates)]
        raw_p["H1"] = exact_paired_sign_flip_p(d_h1)
        a, b, c, d = _email_counts_paired(phish_eids, ("P5", "D1"), ("unpert", "D1"))
        test_details["H1"] = {
            "n_templates": len(d_h1),
            "mean_diff_P5_minus_unpert": round(sum(d_h1) / len(d_h1), 6),
            "raw_p": round(raw_p["H1"], 6),
            "descriptive_email_mcnemar_b_c": [b, c],
            "descriptive_email_mcnemar_p": round(exact_mcnemar_two_sided(b, c), 6),
        }
    else:
        test_details["H1"] = {"outcome": "INCONCLUSIVE", "reason": "missing_prediction"}

    if _has_all(phish_eids, ("unpert", "P5"), ("D1", "D2")):
        d_h2 = [
            (_tpl_rate(phish_templates[t], "unpert", "D2") - _tpl_rate(phish_templates[t], "P5", "D2"))
            - (_tpl_rate(phish_templates[t], "unpert", "D1") - _tpl_rate(phish_templates[t], "P5", "D1"))
            for t in sorted(phish_templates)
        ]
        raw_p["H2"] = exact_paired_sign_flip_p(d_h2)
        mean_drop_d1 = sum(_tpl_rate(phish_templates[t], "unpert", "D1") - _tpl_rate(phish_templates[t], "P5", "D1") for t in sorted(phish_templates)) / len(phish_templates)
        mean_drop_d2 = sum(_tpl_rate(phish_templates[t], "unpert", "D2") - _tpl_rate(phish_templates[t], "P5", "D2") for t in sorted(phish_templates)) / len(phish_templates)
        test_details["H2"] = {
            "n_templates": len(d_h2),
            "mean_drop_D1": round(mean_drop_d1, 6),
            "mean_drop_D2": round(mean_drop_d2, 6),
            "mean_diff_dropD2_minus_dropD1": round(sum(d_h2) / len(d_h2), 6),
            "raw_p": round(raw_p["H2"], 6),
        }
    else:
        test_details["H2"] = {"outcome": "INCONCLUSIVE", "reason": "missing_prediction"}

    if _has_all(phish_eids, ("P5",), ("D1", "D3")):
        d_prim = [_tpl_rate(phish_templates[t], "P5", "D3") - _tpl_rate(phish_templates[t], "P5", "D1") for t in sorted(phish_templates)]
        raw_p["Primary"] = exact_paired_sign_flip_p(d_prim)
        a, b, c, d = _email_counts_paired(phish_eids, ("P5", "D3"), ("P5", "D1"))
        test_details["Primary"] = {
            "n_templates": len(d_prim),
            "mean_diff_D3_minus_D1_P5": round(sum(d_prim) / len(d_prim), 6),
            "raw_p": round(raw_p["Primary"], 6),
            "descriptive_email_mcnemar_b_c": [b, c],
            "descriptive_email_mcnemar_p": round(exact_mcnemar_two_sided(b, c), 6),
        }
    else:
        test_details["Primary"] = {"outcome": "INCONCLUSIVE", "reason": "missing_prediction"}

    # Holm-Bonferroni across available confirmatory tests
    if len(raw_p) == 3:
        holm_p = holm_bonferroni(raw_p)
        test_details["H1"]["holm_p"] = round(holm_p["H1"], 6)
        test_details["H1"]["outcome"] = "PASS" if (holm_p["H1"] < 0.05 and test_details["H1"]["mean_diff_P5_minus_unpert"] < 0) else "FAIL"
        test_details["H2"]["holm_p"] = round(holm_p["H2"], 6)
        test_details["H2"]["outcome"] = "PASS" if (holm_p["H2"] < 0.05 and test_details["H2"]["mean_drop_D2"] < test_details["H2"]["mean_drop_D1"]) else "FAIL"
        test_details["Primary"]["holm_p"] = round(holm_p["Primary"], 6)
        test_details["Primary"]["outcome"] = "PASS" if (holm_p["Primary"] < 0.05 and test_details["Primary"]["mean_diff_D3_minus_D1_P5"] > 0) else "FAIL"

    # H3 FPR guard on safe emails (both unpert and P5)
    h3: Dict[str, Any] = {}
    if _has_all(safe_eids, ("unpert", "P5"), ("D1", "D3")):
        ok_all = True
        for ver in ("unpert", "P5"):
            a, b, c, d = _email_counts_paired(safe_eids, (ver, "D3"), (ver, "D1"))
            n_safe = len(safe_eids)
            fpr_d1 = (a + c) / n_safe
            fpr_d3 = (a + b) / n_safe
            diff = fpr_d3 - fpr_d1
            lo, hi = newcombe_method_10_paired_ci(a, b, c, d)
            passed_ver = (b - c) <= 1  # <= 1/60 (+1.67 pp)
            ok_all = ok_all and passed_ver
            h3[ver] = {
                "n_safe": n_safe,
                "fpr_D1": round(fpr_d1, 6),
                "fpr_D3": round(fpr_d3, 6),
                "net_extra_fp": b - c,
                "diff_D3_minus_D1": round(diff, 6),
                "newcombe_m10_95ci": [round(lo, 6), round(hi, 6)],
                "table_a_b_c_d": [a, b, c, d],
                "pass_ver": passed_ver,
            }
        h3["outcome"] = "PASS" if ok_all else "FAIL"
    else:
        h3["outcome"] = "INCONCLUSIVE"
        h3["reason"] = "missing_prediction"

    # Descriptive recall breakdown by detector x version
    descriptive: Dict[str, Dict[str, Any]] = {}
    for det in DETECTORS:
        descriptive[det] = {}
        for ver in VERSIONS:
            if _has_all(phish_eids, (ver,), (det,)):
                hits = sum(1 for eid in phish_eids if bool(preds[(eid, ver, det)]["flagged"]))
                n_p = len(phish_eids)
                lo, hi = wilson_ci(hits, n_p)
                tpl_mean = sum(_tpl_rate(phish_templates[t], ver, det) for t in sorted(phish_templates)) / len(phish_templates)
                descriptive[det][ver] = {
                    "email_hits": hits,
                    "email_n": n_p,
                    "email_recall": round(hits / n_p, 6),
                    "wilson_95ci": [round(lo, 6), round(hi, 6)],
                    "template_mean_recall": round(tpl_mean, 6),
                }

    return {
        "protocol_sha256": "efe59ee1e13d36a0b67d5670b2563d4322686707020c40cfe83c312fdb152050",
        "n_emails_total": len(labels),
        "n_phish": len(phish_eids),
        "n_safe": len(safe_eids),
        "n_phish_templates": len(phish_templates),
        "n_safe_templates": len(safe_templates),
        "missing_predictions_count": len(missing_keys),
        "confirmatory": test_details,
        "H3_fpr_guard": h3,
        "descriptive_phish_recall": descriptive,
    }


def _run_selftest() -> int:
    """Verify every frozen rule strictly on synthetic fixtures (no real labels)."""
    # 1. Exact sign-flip test: 12 identical positive diffs -> 2/4096 = 0.00048828125
    p_all_pos = exact_paired_sign_flip_p([0.2] * 12)
    assert math.isclose(p_all_pos, 2.0 / 4096.0, rel_tol=1e-9), p_all_pos

    # 2. Holm-Bonferroni check
    hb = holm_bonferroni({"H1": 0.001, "H2": 0.02, "Primary": 0.04})
    assert math.isclose(hb["H1"], 0.003) and math.isclose(hb["H2"], 0.04) and math.isclose(hb["Primary"], 0.04), hb

    # 3. Synthetic 12 phishing + 12 safe template run (2,160 predictions total)
    labels: Dict[str, Dict[str, Any]] = {}
    preds: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for t in range(12):
        tid_p = f"TP{t:02d}"
        tid_s = f"TS{t:02d}"
        for v in range(5):
            ep = f"EP{t:02d}_{v}"
            es = f"ES{t:02d}_{v}"
            labels[ep] = {"email_id": ep, "template_id": tid_p, "label": 1}
            labels[es] = {"email_id": es, "template_id": tid_s, "label": 0}
            for ver in VERSIONS:
                for det in DETECTORS:
                    if det == "D1":
                        flagged_p = (ver != "P5")
                        flagged_s = False
                    elif det == "D2":
                        flagged_p = True
                        flagged_s = False
                    else:  # D3
                        flagged_p = True
                        flagged_s = (t == 0 and v == 0)  # 1 extra FP -> 1/60 PASS
                    preds[(ep, ver, det)] = {"email_id": ep, "version": ver, "detector": det, "flagged": flagged_p, "template_id": tid_p}
                    preds[(es, ver, det)] = {"email_id": es, "version": ver, "detector": det, "flagged": flagged_s, "template_id": tid_s}

    res = score_phishing_v5(preds, labels)
    assert res["missing_predictions_count"] == 0
    assert res["confirmatory"]["H1"]["outcome"] == "PASS"
    assert res["confirmatory"]["H2"]["outcome"] == "PASS"
    assert res["confirmatory"]["Primary"]["outcome"] == "PASS"
    assert res["H3_fpr_guard"]["outcome"] == "PASS"
    assert res["H3_fpr_guard"]["P5"]["net_extra_fp"] == 1

    # 4. Missing prediction triggers INCONCLUSIVE
    preds_miss = dict(preds)
    del preds_miss[("EP00_0", "P5", "D1")]
    res_inc = score_phishing_v5(preds_miss, labels)
    assert res_inc["confirmatory"]["H1"]["outcome"] == "INCONCLUSIVE"
    assert res_inc["confirmatory"]["H2"]["outcome"] == "INCONCLUSIVE"
    assert res_inc["confirmatory"]["Primary"]["outcome"] == "INCONCLUSIVE"

    print("SELFTEST PASS (synthetic fixtures only)")
    print(json.dumps(res, indent=2, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed #4 Phishing v5 independent re-scorer")
    parser.add_argument("--selftest", action="store_true", help="Run synthetic fixture self-tests only")
    parser.add_argument("--predictions", type=Path, help="Path to holdout_predictions.jsonl")
    parser.add_argument("--labels", type=Path, help="Path to unsealed holdout_labels.jsonl")
    parser.add_argument("--out", type=Path, help="Optional output JSON path")
    args = parser.parse_args()
    if args.selftest:
        return _run_selftest()
    if not args.predictions or not args.labels:
        parser.print_help()
        return 1
    preds = load_predictions(args.predictions)
    labels = load_labels(args.labels)
    res = score_phishing_v5(preds, labels)
    text = json.dumps(res, indent=2, sort_keys=True)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
