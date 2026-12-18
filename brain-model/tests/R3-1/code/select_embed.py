"""Stage 2: hour matching, capping, then UBM / PERM / routeA embeddings per site.
Writes work/sel/clips.parquet (selected clip table + HAND) and work/emb/<arm>/<site>.npy (window feats)."""
import json, glob, os, sys, numpy as np, pandas as pd, torch
sys.path.insert(0, "DATA_DIR/r31/code")
os.chdir(os.environ.get("R31ROOT", "DATA_DIR/r31"))
torch.set_num_threads(int(os.environ.get("NT", "4")))
from extract import HAND_NAMES

def load_all():
    rows, store = [], {}
    for f in sorted(glob.glob("work/feat/*.npz")):
        tag = os.path.basename(f)[:-4]
        z = np.load(f)
        meta = json.loads(str(z["meta"]))
        for i, m in enumerate(meta):
            m = dict(m); m["idx"] = i; m["npz"] = f
            for k, v in zip(HAND_NAMES, z["hand"][i]): m[k] = v
            rows.append(m)
    df = pd.DataFrame(rows)
    return df

def site_info(df):
    m = df.country != "moreton"
    df.loc[m, "cfg"] = df.loc[m, "tag"].str.split("__").str[0]
    df.loc[m, "cls"] = df.loc[m, "cfg"].str.split("_").str[1].str[0]
    df.loc[m, "shard"] = df.loc[m, "tag"].str.split("__").str[1]
    df.loc[~m, "cfg"] = df.loc[~m, "site"]
    df.loc[~m, "cls"] = df.loc[~m, "label"].map({"healthy": "H", "degraded": "D"})
    df["hour"] = pd.to_numeric(df["time"].astype(str).str.extract(r"^(\d{1,2})")[0], errors="coerce")
    df["ctry"] = df["cfg"].str.split("_").str[0]
    return df

def select(df, seed=0):
    rng = np.random.default_rng(seed)
    mar = df[df.country != "moreton"].copy()
    keep_rows, hc = [], []
    for c, g in mar.groupby("ctry"):
        hd = g[g.cls.isin(["H", "D"])]
        cnt = hd.groupby(["cfg", "hour"]).size().unstack(fill_value=0)
        sites = cnt.index.tolist()
        rule = "all_sites>=5"
        hours = [h for h in cnt.columns if (cnt[h] >= 5).all()]
        if len(hours) < 4:
            rule = "any_H_and_any_D>=5"
            cls_of = {s: s.split("_")[1][0] for s in sites}
            hours = [h for h in cnt.columns if any(cnt.loc[s, h] >= 5 for s in sites if cls_of[s] == "H")
                     and any(cnt.loc[s, h] >= 5 for s in sites if cls_of[s] == "D")]
        for s in sites:
            for h in cnt.columns:
                hc.append(dict(country=c, site=s, hour=h, n=cnt.loc[s, h], kept=h in hours, rule=rule))
        for s, gs in g.groupby("cfg"):
            cap = 200 if s.split("_")[1][0] == "R" else 400
            gs = gs[gs.hour.isin(hours)]
            # even across hours: round-robin over hours in random order within hour
            by_h = {h: gs[gs.hour == h].sample(frac=1, random_state=int(rng.integers(1e9))) for h in hours}
            chosen, k = [], 0
            while len(chosen) < cap and any(k < len(v) for v in by_h.values()):
                for h in hours:
                    if k < len(by_h[h]) and len(chosen) < cap: chosen.append(by_h[h].index[k])
                k += 1
            keep_rows += chosen
    sel = pd.concat([df.loc[keep_rows], df[df.country == "moreton"]])
    return sel, pd.DataFrame(hc)

def get_windows(sel_site, route):
    out = []
    for f, g in sel_site.groupby("npz"):
        z = np.load(f)
        if route == "B":
            e = z["env"][g.idx.values].astype(np.float64)[:, :, 400:11600]  # 2-58 s
            out.append(e.reshape(len(g), 5, 7, 1600).transpose(0, 2, 1, 3))
        else:
            out.append(z["routeA"][g.idx.values].astype(np.float64)[:, :, None, :])
    return out

if __name__ == "__main__":
    import ubm_embed as U
    df = site_info(load_all())
    sel, hc = select(df)
    os.makedirs("work/sel", exist_ok=True)
    sel = sel.drop(columns=[c for c in ["audio"] if c in sel]).reset_index(drop=True)
    sel.to_parquet("work/sel/clips.parquet"); hc.to_csv("results/hour_counts.csv", index=False)
    arms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["ubm", "perm", "routeA"]
    for arm in arms:
        os.makedirs(f"work/emb/{arm}", exist_ok=True)
        for s, g in sel.groupby("cfg", sort=True):
            outf = f"work/emb/{arm}/{s}.npy"
            if os.path.exists(outf): continue
            route = "A" if arm == "routeA" else "B"
            parts = get_windows(g, route)
            # keep order consistent with g ordering by npz grouping -> record order
            order = np.concatenate([gg.index.values for _, gg in g.groupby("npz")])
            W = np.concatenate(parts)  # (n,7,ch,T)
            n = len(W)
            flat = U.robust_scale(W.reshape(n * 7, W.shape[2], W.shape[3]))
            feats = []
            for i in range(0, len(flat), 1400):
                if route == "B":
                    x = U.windows_to_x(flat[i:i + 1400], 200.0)
                else:
                    x = U.windows_to_x(flat[i:i + 1400], 160.0, ch=["Cz"])
                feats.append(U.embed(x, "perm" if arm == "perm" else "real"))
            F = np.concatenate(feats).reshape(n, 7, -1).astype(np.float32)
            np.save(outf + ".tmp.npy", F); os.replace(outf + ".tmp.npy", outf)
            np.save(f"work/emb/{arm}/{s}.order.npy", order)
            print(arm, s, F.shape, flush=True)
