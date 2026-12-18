# R3-12 deviations from docs/04_preregistration.md

Every entry below was written before any model was fitted or any metric computed. Only file metadata (channel codes, component lists, magnitude-type counts) had been read. Pre-registration hash: see docs/00_hashes.txt (committed 03:33 UTC).

## D1 (03:40 UTC): velocity channel families

- Found: SC 2004-2007 holds only `BH` channels (broadband velocity, unit 1e-6 m/s), with no `HH`. NC 1993-1998 holds only `EH`/`EL` (short-period velocity, high and low gain, unit 1e-6 m/s), plus 1 `BH` trace. Read literally, "HH only" would leave both networks empty.
- Change: the velocity families HH, BH, EH and EL are used. Acceleration (HN) and anything else are excluded, which keeps the intent (don't mix velocity and acceleration). This also triggers the pre-registered contingency (fewer than 2,000 NC HH traces), and it is extended to BH for SC.
- Covariates in every model (a, b, c, PERM): broadband indicator (HH/BH) and low-gain indicator (EL).
- Consequence for transfer: NC (short-period, Md) to SC (broadband, ML) is a change of instrument and magnitude scale at once. The broadband indicator is constant within NC, so the model can't learn it. P2 is therefore a harder test than written.

## D2 (03:41 UTC): component layout, primary = Z only

- Found: the HDF5 rows are always E, N, Z, with missing components zero-filled. About 85% of NC traces have only Z; all SC traces have three components.
- Change: the primary analysis feeds Z only, at Cz, for every trace (one channel, 16 tokens). This keeps the input identical in kind across NC and SC and across 1- and 3-component stations.
- Secondary: 3-component traces only, E/N/Z at C3/C4/Cz as pre-registered, with the full position test (#13): (i) E->Cz, N->C3, Z->C4 and (ii) all three at Cz.
- Position check on the primary: Z placed at C3 instead of Cz (K3 applied to the Z-only models too).
- Checked: the processor treats channels independently. The Z row from a 3-channel run equals a Z-only run exactly (max abs diff 0.0), so one processing pass serves both.

## D3 (03:41 UTC): magnitude types

- From events.csv counts: NC 1993-2003 is mostly `D` (duration magnitude Md); SC 2004-2008 is mostly `l` (ML). Rule 6 keeps NC = D, SC = l.

## D4 (03:42 UTC): cap implemented at embedding time

- Pre-registered: random event-wise subsample to 40,000 NC traces after all years are pooled.
- Change, for CPU time: each NC event is kept if crc32(event_id)/2^32 < 0.42 (deterministic, seedless hash), applied year by year while streaming. The expected total is close to 40,000 NC D-type traces; the analysis cap of 40,000 still applies afterwards. All 3-component traces of kept magnitude type are embedded regardless of this flag, for the 3-component secondary; the Z-only primary uses only hash-selected events. SC is not subsampled (below cap).

## D5 (03:45 UTC): CV grid instead of drop-test-days

- Pre-registered: GroupKFold(5) by station, then drop from training every trace whose event day is among the test fold's days.
- Problem (found when writing code, no data used): a fold of 20% of stations records events on nearly every day, so this would drop nearly all training data.
- Change: a 5x5 station x day grid. Stations go into 5 GroupKFold folds; event days (UTC date) are randomly assigned to 5 folds (seed 0). Test cell (i, j) = station fold i AND day fold j; training = station fold != i AND day fold != j. 25 fits; every trace is predicted once, from a model that saw neither its station nor its day. Inner alpha selection: GroupKFold(3) by station within training.

## D6 (03:47 UTC): additional secondary data, NC broadband 2005-2006

- Because NC 1993-2003 has no broadband, NC 2005 and 2006 (3.0 + 2.2 GB; total download stays under the 40 GB budget at about 35 GB) are added, using only their HH/BH traces (all events). They are used for one descriptive check: train on NC broadband, test on SC broadband (model a vs c). Not part of P1-P3.

## D7 (03:47 UTC): HAND computation details

- Pd and tau_c: Z velocity demeaned on the pre-P part, integrated, 4th-order zero-phase Butterworth high-pass at 0.075 Hz over the 8-s window (the filter is non-causal within P-5..P+3 s; no sample after P+3 s is used). Velocity is filtered the same way before computing r.
- log peak |v| is from unfiltered (demeaned) velocity in P..P+3 s.
- The K6 corner proxy and spectral slope use a Welch PSD (nperseg 128) of P..P+3 s.

## D8 (03:47 UTC): null implementation detail

- The 200 shuffled-label fits reuse each fold's alpha from the real-label fit of model (c), as pre-registered; all 200 label vectors are solved in one linear solve per fold.

## D9 (04:06 UTC): dry-run exposure, logged honestly

- The code dry run (NC 1993-94, SC 2004-07, magnitudes scrambled by permutation, 10 null reps, 100 bootstraps) scrambled magnitudes but not depth. So one secondary, descriptive number was seen before the main run: K6 on Z-only NC 1993-94, AUC HAND-noDepth 0.57 vs +UBM 0.64. The diagnostic "UBM-only -> log snr" R^2 (0.97, label-free) was also seen. No analysis choice was changed after this; P1-P3 and K1-K5 metrics were seen only on scrambled labels (all deltas within +-0.002, as expected). Dry-run outputs were deleted.

## D10 (04:16 UTC): SC cap implemented at embedding time

- SC 2008 yielded 34,065 windows (all SC years ~36k). As in D4, the SC cap (20,000) is implemented as per-event hash selection, crc32(event_id)/2^32 < 0.55 for SC 2008 (expected ~18k ML traces); SC 2004-2007 (1,513 ML traces) are kept whole. The keep-all-3-component override applies to NC only (every SC trace is 3-component, so the override would cancel the cap); SC 2008 Z-only and 3c analyses both use the hash-selected events.
