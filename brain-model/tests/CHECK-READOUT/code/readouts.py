"""Readout heads for CHECK. Each fit_* returns a callable Z -> scores.
binary: returns decision values (logit scale); multiclass: returns probabilities (N, K)."""
import os, numpy as np
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler

def fit_hgb(X, y, seed=0):
    """(d): standardise -> PCA-64 -> HistGradientBoosting (pre-registered settings)."""
    sc = StandardScaler().fit(X); A = sc.transform(X)
    pca = PCA(n_components=min(64, A.shape[1], len(A) - 1), random_state=0).fit(A)
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0,
                                       early_stopping=True, validation_fraction=0.1, class_weight="balanced",
                                       random_state=seed).fit(pca.transform(A), y)
    K = len(np.unique(y))
    def f(Z):
        B = pca.transform(sc.transform(Z))
        if K == 2:
            return m.decision_function(B)
        P = np.zeros((len(Z), int(y.max()) + 1)); P[:, m.classes_] = m.predict_proba(B); return P
    return f

def fit_attn(T, y, idx_tr, seed=0, epochs=30, batch=256, heads=4, lr=1e-3, wd=1e-2):
    """(c): attention-pooling head over all channel x time tokens. T: (N, tokens, D) fp16 array/memmap.
    heads learned queries on LayerNorm(tokens) -> softmax over tokens -> concat (heads*D) -> dropout -> linear."""
    import torch, torch.nn as nn
    torch.manual_seed(seed); torch.set_num_threads(int(os.environ.get("ATTN_THREADS", "4")))
    D = T.shape[2]; classes = np.unique(y[idx_tr]); K = int(y.max()) + 1
    class Head(nn.Module):
        def __init__(s):
            super().__init__(); s.ln = nn.LayerNorm(D); s.q = nn.Parameter(torch.randn(heads, D) * D ** -0.5)
            s.drop = nn.Dropout(0.1); s.out = nn.Linear(heads * D, K)
        def forward(s, t):
            t = s.ln(t); a = torch.softmax(torch.einsum("ntd,hd->nht", t, s.q) * D ** -0.5, -1)
            return s.out(s.drop(torch.einsum("nht,ntd->nhd", a, t).reshape(len(t), -1)))
    net = Head(); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    cnt = np.bincount(y[idx_tr], minlength=K).astype(float); w = np.where(cnt > 0, len(idx_tr) / (len(classes) * np.maximum(cnt, 1)), 0)
    lossf = nn.CrossEntropyLoss(weight=torch.tensor(w, dtype=torch.float32))
    rng = np.random.default_rng(seed); idx_tr = np.asarray(idx_tr)
    Xtr = torch.from_numpy(np.asarray(T[np.sort(idx_tr)], np.float32)); ytr = torch.from_numpy(y[np.sort(idx_tr)].astype(np.int64))
    net.train()
    for ep in range(epochs):
        order = rng.permutation(len(Xtr))
        for i in range(0, len(order), batch):
            b = order[i:i + batch]; opt.zero_grad(); loss = lossf(net(Xtr[b]), ytr[b]); loss.backward(); opt.step()
    net.eval(); del Xtr
    def f(idx=None, Tz=None):
        src = T if Tz is None else Tz; ii = np.arange(len(src)) if idx is None else np.asarray(idx)
        out = []
        with torch.no_grad():
            for i in range(0, len(ii), 2048):
                out.append(torch.log_softmax(net(torch.from_numpy(np.asarray(src[ii[i:i + 2048]], np.float32))), -1).numpy())
        L = np.concatenate(out)
        if K == 2:
            return L[:, 1] - L[:, 0]
        return np.exp(L)
    return f
