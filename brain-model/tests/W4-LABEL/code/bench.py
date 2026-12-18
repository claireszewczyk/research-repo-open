import time, sys, numpy as np, torch, mne, logging
logging.getLogger("neuralset").setLevel(logging.ERROR); mne.set_log_level("ERROR")
import universal_brain as ub
torch.set_num_threads(4)
for size in sys.argv[1:]:
    t=time.time(); enc=ub.load_encoder(size, device="eeg", progress=False).eval(); proc=ub.load_processor(size, device="eeg")
    npar=sum(p.numel() for p in enc.parameters()); tl=time.time()-t
    for ch in (["F3","F4","C3","C4","O1","O2"], ["Fp1","Fp2","F7","F3","Fz","F4","F8","T7","C3","Cz","C4","T8","P7","P3","Pz","P4","P8","O1","O2"]):
        raw=mne.io.RawArray(np.random.randn(len(ch),200*400)*1e-5, mne.create_info(ch,200,"eeg")); raw.set_montage("standard_1020")
        inp=proc(raw, starts=list(np.arange(0,256,8.0)), duration=8.0)
        with torch.no_grad():
            t=time.time(); tok=enc(**inp); dt=time.time()-t
        print(f"{size} {len(ch)}ch: params {npar/1e6:.1f}M load {tl:.0f}s x {tuple(inp['x'].shape)} tokens {tuple(tok.shape)} {len(tok)/dt:.1f} windows/s", flush=True)
