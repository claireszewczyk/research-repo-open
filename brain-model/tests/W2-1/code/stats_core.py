"""Core statistics for W2-1: site-balanced ridge with nested leave-one-country-out (LOCO) alpha,
within-country pairwise AUC, fast refits for label permutations (SVD reuse), site bootstrap."""
import numpy as np

A_GRID = np.logspace(-3, 3, 13)  # alpha = a * (number of training sites)


def wc_auc(score, label, country):
    """Pooled within-country pairwise AUC over sites (H=1 vs D=0). Ties count 0.5.
    Returns (auc, n_pairs)."""
    num, den = 0.0, 0
    for c in np.unique(country):
        m = country == c
        h, d = score[m & (label == 1)], score[m & (label == 0)]
        if len(h) == 0 or len(d) == 0:
            continue
        diff = h[:, None] - d[None, :]
        num += (diff > 0).sum() + 0.5 * (diff == 0).sum()
        den += diff.size
    return (num / den if den else np.nan), den


def auc(score, label):
    h, d = score[label == 1], score[label == 0]
    diff = h[:, None] - d[None, :]
    return ((diff > 0).sum() + 0.5 * (diff == 0).sum()) / diff.size


class Fold:
    """Precomputed SVD of the weighted, standardised training design for one train/test split.
    Training rows are clips, each site weighted equally (sum of weights per site = 1)."""

    def __init__(self, X, site_idx, train_sites, test_sites):
        tr = np.isin(site_idx, train_sites)
        self.train_sites = np.asarray(train_sites)
        self.test_sites = np.asarray(test_sites)
        Xtr = X[tr]
        st = site_idx[tr]
        cnt = {s: (st == s).sum() for s in train_sites}
        w = np.array([1.0 / cnt[s] for s in st])
        mu = (w[:, None] * Xtr).sum(0) / w.sum()
        sd = np.sqrt((w[:, None] * (Xtr - mu) ** 2).sum(0) / w.sum()) + 1e-12
        Z = (Xtr - mu) / sd
        sw = np.sqrt(w)
        U, s, Vt = np.linalg.svd(sw[:, None] * Z, full_matrices=False)
        keep = s > s[0] * 1e-10
        U, s, Vt = U[:, keep], s[keep], Vt[keep]
        # G[:, j] = U^T (sqrt(w) * 1[site == train_sites[j]])
        self.G = np.stack([U[st == sj].T @ sw[st == sj] for sj in train_sites], 1)
        self.wsite = np.ones(len(train_sites))  # each site total weight 1
        self.s = s
        # test site-mean projections onto V
        self.test_proj = {}
        for sj in test_sites:
            Zt = (X[site_idx == sj] - mu) / sd
            self.test_proj[sj] = (Zt @ Vt.T)  # clip-level (n_clips, r)
        self.test_mean = np.stack([self.test_proj[sj].mean(0) for sj in test_sites])
        self.mu, self.sd, self.Vt = mu, sd, Vt
        self.nS = len(train_sites)

    def site_scores(self, y_train_sites, a):
        """y_train_sites in {0,1}; returns decision values for test sites (site mean of clip scores)."""
        y = np.where(np.asarray(y_train_sites) == 1, 1.0, -1.0)
        yc = y - (self.wsite * y).sum() / self.wsite.sum()
        c = self.G @ yc
        alpha = a * self.nS
        coef = self.s / (self.s ** 2 + alpha) * c
        return self.test_mean @ coef

    def clip_scores(self, y_train_sites, a, site):
        y = np.where(np.asarray(y_train_sites) == 1, 1.0, -1.0)
        yc = y - (self.wsite * y).sum() / self.wsite.sum()
        coef = self.s / (self.s ** 2 + a * self.nS) * (self.G @ yc)
        return self.test_proj[site] @ coef

    def beta(self, y_train_sites, a):
        y = np.where(np.asarray(y_train_sites) == 1, 1.0, -1.0)
        yc = y - (self.wsite * y).sum() / self.wsite.sum()
        coef = self.s / (self.s ** 2 + a * self.nS) * (self.G @ yc)
        return self.Vt.T @ coef  # in standardised space


class LOCO:
    """Nested leave-one-country-out over labelled sites. sites: arrays over sites (country, label)."""

    def __init__(self, X, site_idx, site_country, site_label, extra_test_sites=None):
        self.site_country = np.asarray(site_country)
        self.site_label = np.asarray(site_label)
        lab = np.where(self.site_label >= 0)[0]  # labelled H/D sites (R/N have label -1)
        self.lab = lab
        self.countries = np.unique(self.site_country[lab])
        self.outer, self.inner = {}, {}
        extra = np.asarray(extra_test_sites if extra_test_sites is not None else [], int)
        for c in self.countries:
            te = lab[self.site_country[lab] == c]
            tr = lab[self.site_country[lab] != c]
            ex = extra[self.site_country[extra] == c] if len(extra) else np.array([], int)
            self.outer[c] = Fold(X, site_idx, tr, np.r_[te, ex])
            self.inner[c] = {}
            for c2 in np.unique(self.site_country[tr]):
                te2 = tr[self.site_country[tr] == c2]
                tr2 = tr[self.site_country[tr] != c2]
                self.inner[c][c2] = Fold(X, site_idx, tr2, te2)

    def choose_alpha(self, c, y_site):
        best, besta = -1, None
        for a in A_GRID[::-1]:  # ties -> larger alpha (iterate from largest; keep strict improvements)
            sc, lb, co = [], [], []
            for c2, f in self.inner[c].items():
                sc.append(f.site_scores(y_site[f.train_sites], a))
                lb.append(y_site[f.test_sites]); co.append(self.site_country[f.test_sites])
            v, _ = wc_auc(np.concatenate(sc), np.concatenate(lb), np.concatenate(co))
            if v > best + 1e-12:
                best, besta = v, a
        return besta

    def run(self, y_site=None):
        """Returns dict site -> held-out score (incl. extra test sites), chosen alphas, WC-AUC."""
        y_site = self.site_label if y_site is None else y_site
        out, alphas = {}, {}
        for c in self.countries:
            a = self.choose_alpha(c, y_site)
            alphas[c] = a
            f = self.outer[c]
            sc = f.site_scores(y_site[f.train_sites], a)
            for s, v in zip(f.test_sites, sc):
                out[s] = v
        idx = self.lab
        score = np.array([out[s] for s in idx])
        v, _ = wc_auc(score, y_site[idx], self.site_country[idx])
        return out, alphas, v


def permute_within_country(site_label, site_country, lab, rng):
    y = site_label.copy()
    for c in np.unique(site_country[lab]):
        m = lab[site_country[lab] == c]
        y[m] = rng.permutation(y[m])
    return y


def boot_delta(scoreA, scoreB, label, country, n=2000, seed=0):
    """Stratified (country x label) site bootstrap of WC-AUC(A) - WC-AUC(B); scores fixed."""
    rng = np.random.default_rng(seed)
    base = wc_auc(scoreA, label, country)[0] - wc_auc(scoreB, label, country)[0]
    strata = [np.where((country == c) & (label == l))[0] for c in np.unique(country) for l in (0, 1)]
    strata = [s for s in strata if len(s)]
    d = np.empty(n)
    for i in range(n):
        idx = np.concatenate([rng.choice(s, len(s)) for s in strata])
        d[i] = wc_auc(scoreA[idx], label[idx], country[idx])[0] - wc_auc(scoreB[idx], label[idx], country[idx])[0]
    return base, np.percentile(d, [2.5, 97.5]), (d <= 0).mean()
