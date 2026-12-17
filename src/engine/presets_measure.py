import numpy as np, subprocess, sys, json, scipy.signal as ss
FS=48000
E=dict(BeqOn=0,BeqLow=1,BeqMid=2,BeqHigh=3,LevOn=4,LevTarget=5,LevRange=6,LevSpeed=7,BassOn=8,BassDrive=9,BassFreq=10,BassGain=11,MonOn=12,Crossfeed=13,Width=14,Output=15)
BASE=dict(BeqOn=1,BeqLow=0,BeqMid=0,BeqHigh=0,LevOn=1,LevTarget=-14,LevRange=18,LevSpeed=3,BassOn=1,BassDrive=0,BassFreq=80,BassGain=0,MonOn=1,Crossfeed=0,Width=100,Output=0)
def lufs(y):
    b1,a1=[1.53512485958697,-2.69169618940638,1.19839281085285],[1.0,-1.69065929318241,0.73248077421585]
    b2,a2=[1.0,-2.0,1.0],[1.0,-1.99004745483398,0.99007225036621]
    k=ss.lfilter(b2,a2,ss.lfilter(b1,a1,y,axis=0),axis=0); blk=int(.4*FS); hop=int(.1*FS)
    z=np.array([np.mean(k[i:i+blk]**2,axis=0).sum() for i in range(0,len(k)-blk,hop)])
    l=-0.691+10*np.log10(z+1e-20); z=z[l>-70]; rel=-0.691+10*np.log10(z.mean())-10; z2=z[-0.691+10*np.log10(z)>rel]
    return -0.691+10*np.log10(z2.mean())
def tp(y): return 20*np.log10(np.abs(ss.resample_poly(y,4,1,axis=0)).max()+1e-15)
def band(y,lo,hi):
    sos=ss.butter(4,[lo,hi],'bandpass',fs=FS,output='sos'); return 10*np.log10(np.mean(ss.sosfilt(sos,y,axis=0)**2)+1e-20)
def run(f,p):
    s=dict(BASE,**p); open('set.txt','w').write('\n'.join(f'0 e {E[k]} {v}' for k,v in s.items())+'\n')
    subprocess.run(['./native_run',f,'out.f32','set.txt'],check=True)
    return np.fromfile('out.f32',np.float32).reshape(-1,2)[10*FS:]
P=json.load(open(sys.argv[1]))
songs=['s001.f32','s005.f32','s010.f32','s020.f32','s030.f32','s040.f32']
ref={f:run(f,{}) for f in songs}
for name,p in P.items():
    r=[]
    for f in songs:
        y=run(f,p); x=ref[f]
        # how often the HEM LOCKDOWN limiter is working: samples within 0.3 dB of its -1 dBTP ceiling
        dl=lufs(y)-lufs(x); r.append((lufs(y),tp(y),band(y,25,60)-band(x,25,60)-dl,band(y,60,150)-band(x,60,150)-dl,band(y,150,400)-band(x,150,400)-dl,band(y,500,2000)-band(x,500,2000)-dl,band(y,2000,6000)-band(x,2000,6000)-dl,band(y,8000,16000)-band(x,8000,16000)-dl))
    a=np.array(r)
    print(f"{name:16s} LUFS {a[:,0].mean():6.1f} ({a[:,0].min():.1f}..{a[:,0].max():.1f})  TP max {a[:,1].max():5.1f}  sub25-60 {a[:,2].mean():+5.1f}  bass60-150 {a[:,3].mean():+5.1f}  low-mid150-400 {a[:,4].mean():+5.1f}  mid500-2k {a[:,5].mean():+5.1f}  pres2-6k {a[:,6].mean():+5.1f}  air8-16k {a[:,7].mean():+5.1f}  (tone vs. same loudness)")
