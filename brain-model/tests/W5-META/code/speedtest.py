import sys,time,os,numpy as np
sys.path.insert(0,'DATA_DIR/w5m/code'); import lib, mne
raw=mne.io.read_raw_edf(sys.argv[1],preload=True,verbose=False)
eeg={"PSG_"+c:c for c in lib.SLEEP_CH}; r=raw.pick(list(eeg)).rename_channels(eeg); r.set_montage('standard_1005')
starts=np.arange(40)*30.0+600
for size in ('small','base'):
    t=time.time(); x,pos=lib.ubm_inputs(r,starts,8.0,size); t1=time.time()-t
    t=time.time(); e=lib.embed(x,pos,size); print(size,x.shape,e.shape,'proc %.1fs'%t1,'%.1f win/s'%(len(x)/(time.time()-t)),flush=True)
t=time.time(); sig=lib.hand_signal(r); xe=lib.cut(sig,np.arange(64)*30.0,30.0); h,n=lib.hand_sleep(xe,lib.SLEEP_CH); print('hand',h.shape,'%.1fs/64ep'%(time.time()-t))
