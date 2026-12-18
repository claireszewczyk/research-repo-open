"""Pre-registered BOLD->'EEG' route for one ds004465 session (one process per session).
No labels are read here. Steps: brain mask (mean > 20th pct of nonzero, top 50% by mean) ->
detrend each voxel -> 8 PCA components (fit on this session only) -> z-score -> time axis
compressed by speed-up S (TR 4 s -> 4/S s) -> cubic interpolation to 200 Hz -> MNE RawArray
(8 channels named Fp1,Fp2,C3,C4,P3,P4,O1,O2, scaled to ~20 uV RMS) -> UBM processor on the
WHOLE session as one recording -> windows of 2.0 s EEG = 2*S s of scan -> frozen UBM-small and
PERM (weights permuted within each tensor, seed 7) -> token-mean (primary) and per-channel token
means (secondary). Output: npz with starts (scan seconds), emb_ubm, emb_perm, emb_chan."""
import sys,json,numpy as np,nibabel as nib,torch,mne
from scipy.interpolate import CubicSpline
from scipy.signal import detrend
nii,out,S=sys.argv[1],sys.argv[2],float(sys.argv[3]); WIN=2.0; TR=4.0
img=nib.load(nii); d=np.asarray(img.dataobj,dtype=np.float32); T=d.shape[-1]
m=d.mean(-1); thr=np.percentile(m[m>0],50); mask=m>thr
X=d[mask].T; X=detrend(X,axis=0); X=(X-X.mean(0))/(X.std(0)+1e-6)
U,s,Vt=np.linalg.svd(X-X.mean(0),full_matrices=False); pcs=U[:,:8]*s[:8]
pcs=(pcs-pcs.mean(0))/pcs.std(0)
t_scan=np.arange(T)*TR; t_eeg=t_scan/S; fs=200.0
tt=np.arange(0,t_eeg[-1],1/fs); sig=CubicSpline(t_eeg,pcs,axis=0)(tt).T*20e-6
info=mne.create_info(['Fp1','Fp2','C3','C4','P3','P4','O1','O2'],fs,'eeg')
raw=mne.io.RawArray(sig,info,verbose=False); raw.set_montage('standard_1020')
import universal_brain as ub
proc=ub.load_processor('small',device='eeg'); enc=ub.load_encoder('small',device='eeg').eval()
dur_eeg=tt[-1]; starts_eeg=np.arange(0,dur_eeg-WIN,WIN)
inp=proc(raw,starts=list(starts_eeg),duration=WIN)
def embed(model):
    outs=[];chan=[]
    with torch.no_grad():
        for i in range(0,len(inp['x']),64):
            o=model(**{k:v[i:i+64] for k,v in inp.items()})
            o=o if torch.is_tensor(o) else (o[0] if isinstance(o,(tuple,list)) else next(iter(o.values())))
            outs.append(o.mean(1).numpy()); chan.append(o.reshape(o.shape[0],8,-1,o.shape[-1]).mean(2).reshape(o.shape[0],-1).numpy())
    return np.concatenate(outs),np.concatenate(chan)
eu,ec=embed(enc)
g=torch.Generator().manual_seed(7)
with torch.no_grad():
    for p in enc.parameters():
        f=p.data.flatten(); p.data=f[torch.randperm(f.numel(),generator=g)].reshape(p.shape)
ep,_=embed(enc)
np.savez(out,starts_scan=starts_eeg*S,emb_ubm=eu,emb_perm=ep,emb_chan=ec,x_shape=np.array(inp['x'].shape),S=S,expl_var=(s[:8]**2/(s**2).sum()))
print(json.dumps(dict(T=T,mask_vox=int(mask.sum()),x_shape=list(inp['x'].shape),emb=list(eu.shape),finite=bool(np.isfinite(eu).all()),
  between_window_sd=float(eu.std(0).mean()),perm_sd=float(ep.std(0).mean()),pca_var8=float((s[:8]**2).sum()/(s**2).sum()))))
