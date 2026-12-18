# Deviations

Each entry is logged before looking at the affected results.

- D-1 (note, not a change): label-free feature caching (code/run_build.sh) started at ~05:57 UTC, before the
  pre-registration hash, to save wall time (W6 and S2 did the same). No retrieval metric existed before the hash.
  Two code changes were made during pre-hash pilot builds on sub-001 (scratch directory, discarded): an output key
  renamed from `file` to `filep` (np.savez argument clash) and the FILE twin revised to drop header timestamps
  (found to be BIDS-conversion stamps that leak the label) and the 100-240 Hz power (physiological). The batch
  cache uses the final, hashed code.
- D-2 (06:40 UTC, after the hash, before any metric on real data; the feature cache was still building and no
  analysis had run). The orchestrator relayed S3's verdict: against HAND+ART+AMP, S3's only EC/EO pass (FRANCE,
  +0.035) fell to +0.013 (n.s.) once ART and AMP were residualised together. Because S5 was already hashed, the
  primary is unchanged. Added a **pre-declared key secondary**, reported in the headline: UBM\* vs HAA with
  symmetric residualisation of both arms on (a) AMPz (identical to S3 `amp_resid` and to S5 kill 1) and (b) ARTz+AMPz
  jointly (S3 `art_amp_resid`). Each now also gets the 1,000-rep within-person label-permutation p.
  Pass = Δ >= +0.03, cluster-bootstrap CI lower bound > 0, Holm p < 0.05 with Holm across {P1, P2, (a), (b)}.
  The verdict rule (§6) is unchanged. The headline also states whether P1 AND (a) both pass.
  Code change: analyze.py `verdict()` gains `key_secondary`; `amp_resid` and `art_amp_resid` get `perm=True`.
cdae01c918e66985307fd521113d988a028ddd8dce9bcb1114b2a5292fb699a0  analyze.py
- D-3 (08:25 UTC, after the verdict was fixed by analyze.py). No change to any pre-registered analysis. One
  post-hoc analysis was added and is labelled as such everywhere: `code/posthoc.py` ablates the five FILE-twin
  features one at a time to find what drove kill 4a. Output `results/posthoc_file_twin.json`. It cannot change
  the verdict. `rerun.sh` now also runs it after `make_tables.py`.
