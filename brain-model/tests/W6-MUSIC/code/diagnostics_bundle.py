# ===== probe.py (pre-flight diagnostic) =====
import mne, numpy as np, time, sys, soundfile as sf
mne.set_log_level("ERROR")
raw = mne.io.read_raw_eeglab(sys.argv[1], preload=True)
print(raw.info["sfreq"], raw.n_times/raw.info["sfreq"], len(raw.ch_names), raw.ch_names[:3], raw.ch_names[-3:])
print([ (a["onset"], a["description"]) for a in raw.annotations][:40])
d = raw.get_data(); print("std per ch (uV) median", np.median(d.std(1))*1e6, "flat", (d.std(1)<1e-9).sum())
for i in [1,6,7]:
    info = sf.info(f"DATA_DIR/w6data/ds003774/audio/{i}.wav"); print(i, info.samplerate, info.channels, info.duration)


# ===== probe2.py (pre-flight diagnostic) =====
import mne, sys
mne.set_log_level("ERROR")
for f in sys.argv[1:]:
    raw = mne.io.read_raw_eeglab(f, preload=False)
    print(f.split('/')[-1], round(raw.n_times/raw.info["sfreq"],1), [(round(a["onset"],1), a["description"]) for a in raw.annotations if a["description"] not in ("CELL","TRSP")])


# ===== bench.py (pre-flight diagnostic) =====
import mne, numpy as np, time, torch, universal_brain as ub, sys
mne.set_log_level("ERROR"); torch.set_num_threads(4)
raw = mne.io.read_raw_eeglab("DATA_DIR/w6data/ds003774/eeg/sub-001_ses-01.set", preload=True)
raw.rename_channels({"E129":"Cz"}); raw.set_montage(mne.channels.make_standard_montage("GSN-HydroCel-129"), match_case=False)
raw.set_eeg_reference("average")
mont = mne.channels.make_standard_montage("standard_1020").get_positions()["ch_pos"]
gsn = raw.get_montage().get_positions()["ch_pos"]
names32 = "Fp1 AF3 F7 F3 FC1 FC5 T7 C3 CP1 CP5 P7 P3 Pz PO3 O1 Oz O2 PO4 P4 P8 CP6 CP2 C4 T8 FC6 FC2 F4 F8 AF4 Fp2 Fz Cz".split()
# nearest GSN electrode to each 10-20 position (directions compared, since head models differ)
G = np.array([gsn[c] for c in raw.ch_names]); Gn = G/np.linalg.norm(G,axis=1,keepdims=True)
from scipy.optimize import linear_sum_assignment
P=np.array([mont[n] for n in names32]); P/=np.linalg.norm(P,axis=1,keepdims=True)
ri,ci=linear_sum_assignment(-(P@Gn.T)); sel=[raw.ch_names[c] for c in ci]
print("max angle deg", np.degrees(np.arccos(np.clip((P@Gn.T)[ri,ci],-1,1))).max())
print(dict(zip(names32, sel)), len(set(sel)))
proc = ub.load_processor("small", device="eeg")
for nch in [32, 64]:
    chans = sel if nch==32 else sel+[c for c in raw.ch_names if c not in sel][:32]
    r = raw.copy().pick(chans)
    t=time.time(); out = proc(r, starts=[10.0+4*k for k in range(24)], duration=8.0); print("proc", time.time()-t, out["x"].shape, out["channel_positions"].shape)
    for size in ["small","base"]:
        enc = ub.load_encoder(size, device="eeg", progress=False).eval()
        x=out["x"][:16]; p=out["channel_positions"][:16]
        with torch.no_grad():
            t=time.time(); y=enc(x=x, channel_positions=p); dt=time.time()-t
        print(nch, size, y.shape, f"{16/dt:.2f} win/s")


# ===== dbg.py (pre-flight diagnostic) =====
import mne, numpy as np, pandas as pd, sys
from scipy import signal
mne.set_log_level("ERROR")
sub=sys.argv[1]; song=sys.argv[2]; D="DATA_DIR/w6data/ds003774"
src=mne.io.read_raw_eeglab(f"{D}/src/{sub}.set",preload=True); ses=mne.io.read_raw_eeglab(f"{D}/ses/{sub}_song-{song}.set",preload=True)
print("src", src.info["sfreq"], "ses", ses.info["sfreq"], ses.n_times/ses.info["sfreq"], "ref ch E129 std src/ses", src.get_data(picks=["E129"]).std(), ses.get_data(picks=["E129"]).std())
def prep(r, chs):
    d=r.get_data(picks=chs)*1e6; fs=r.info["sfreq"]
    d=signal.sosfiltfilt(signal.butter(2,[1,20],"band",fs=fs,output="sos"),d,axis=-1)
    if fs!=250: d=signal.resample_poly(d,1,int(fs//250),axis=-1)
    return d
chs=[f"E{i}" for i in (10,30,60,90,110)]
a=prep(ses,chs); s=prep(src,chs)
seg=a[:,2500:7500]
tot=0
for c in range(len(chs)):
    x=seg[c]-seg[c].mean(); y=s[c]
    num=signal.correlate(y,x,mode="valid"); 
    y2=np.convolve(y**2,np.ones(len(x)),"valid"); y1=np.convolve(y,np.ones(len(x)),"valid")
    den=np.sqrt(np.maximum(y2-y1**2/len(x),1e-9))*np.linalg.norm(x)
    tot=tot+num/den
tot/=len(chs); top=np.argsort(tot)[::-1][:5]
ev=pd.read_csv(f"{D}/src/{sub}_events.tsv",sep="\t"); st=ev.loc[ev.value=="stm+","onset"].to_numpy()
for i in top: print("corr %.3f at src t=%.2f -> file start %.2f; nearest stm+ - 10 = %s"%(tot[i], i/250, i/250-10, np.round(st[np.argmin(abs(st-10-(i/250-10)-10+10))]-10,2)))


# ===== sesinfo.py (pre-flight diagnostic) =====
import mne, glob, soundfile as sf, collections
mne.set_log_level("ERROR")
wd={k: sf.info(f"DATA_DIR/w6data/ds003774/audio/{k}.wav").duration for k in range(1,13)}
rows=[]
for f in sorted(glob.glob("DATA_DIR/w6data/ds003774/ses/*.set")):
    r=mne.io.read_raw_eeglab(f,preload=False); k=int(f[-6:-4]); L=r.n_times/r.info["sfreq"]
    rows.append((f.split('/')[-1][:7],k,r.info["sfreq"],round(L-wd[k],3)))
print(collections.Counter((s,fs) for s,_,fs,_ in rows))
d=[x[3] for x in rows]; print("file_len - wav_dur: min %.3f max %.3f"%(min(d),max(d)))
print([x for x in rows if not 9.9<x[3]<11.1])


