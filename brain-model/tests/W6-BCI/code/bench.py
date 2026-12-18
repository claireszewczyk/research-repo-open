import time,numpy as np,torch,mne,os,logging,warnings
warnings.filterwarnings("ignore"); logging.getLogger("neuralset").setLevel(logging.ERROR)
import universal_brain as ub
torch.set_num_threads(4)
proc=ub.load_processor("small",device="eeg")
for size in ["small","base"]:
    enc=ub.load_encoder(size,device="eeg",progress=False).eval()
    for chs in [["C3","C4","Cz","FC3","FC4","CP3","CP4","Fz","Pz","F3","F4","P3","P4","O1","O2","T7","T8","FCz","CPz","C1","C2","C5"],None]:
        if chs is None:
            m=mne.channels.make_standard_montage("standard_1005"); chs=[c for c in ["Fp1","Fp2","F7","F3","Fz","F4","F8","FC5","FC1","FC2","FC6","T7","C3","Cz","C4","T8","CP5","CP1","CP2","CP6","P7","P3","Pz","P4","P8","O1","Oz","O2","AF3","AF4","FC3","FC4","CP3","CP4","C1","C2","C5","C6","P1","P2","PO3","PO4","FCz","CPz","F1","F2","PO7","PO8"]]
        fs=200.; T=int(120*fs)
        raw=mne.io.RawArray(np.random.randn(len(chs),T)*1e-5,mne.create_info(chs,fs,"eeg"),verbose=False); raw.set_montage("standard_1005")
        out=proc(raw,starts=[float(s) for s in np.arange(0,100,8)],duration=8.0)
        x=out["x"].float(); pos=out["channel_positions"]
        print("x",x.shape,"pos",pos.shape)
        t=time.time()
        with torch.no_grad(): y=enc(x=x,channel_positions=pos)
        dt=time.time()-t
        print(size,len(chs),"ch","out",tuple(y.shape),"win/s",round(len(x)/dt,2),flush=True)
