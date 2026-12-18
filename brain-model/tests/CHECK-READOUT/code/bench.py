import time, sys, numpy as np, torch, mne, logging
logging.getLogger("neuralset").setLevel(logging.ERROR); mne.set_log_level("ERROR")
import universal_brain as ub
torch.set_num_threads(4)
for size in sys.argv[1:]:
    t=time.time(); enc=ub.load_encoder(size, device="eeg", progress=False).eval(); proc=ub.load_processor(size, device="eeg")
    npar=sum(p.numel() for p in enc.parameters()); tl=time.time()-t
    raw=mne.io.RawArray(np.random.randn(16,200*400)*1e-5, mne.create_info(["T7","C5","C3","C1","Cz","C2","C4","C6","T8","TP7","CP5","CP3","CP1","CPz","CP2","CP4"],200,"eeg")); raw.set_montage("standard_1020")
    inp=proc(raw, starts=list(np.arange(0,392,8.0)), duration=8.0)
    print(size, {k:tuple(v.shape) for k,v in inp.items() if hasattr(v,'shape')}, flush=True)
    with torch.no_grad():
        t=time.time(); tok=enc(**inp); dt=time.time()-t
    print(f"{size}: params {npar/1e6:.1f}M load {tl:.0f}s tokens {tuple(tok.shape)}  {len(tok)/dt:.1f} 16ch-windows/s  ({len(tok)*16/dt:.0f} ch-windows/s)", flush=True)
    import resource; print("maxrss GB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6)
