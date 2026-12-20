"""合并对比试听，不写入模组资源。"""
import numpy as np
from pathlib import Path
from scipy import signal
from scipy.io import wavfile
from imageio_ffmpeg import get_ffmpeg_exe
import subprocess

root=Path(__file__).resolve().parent
out=root.parent
fs=48000
rand=np.random.default_rng(336)

def measure(x):
    # 48 kHz 下 BS.1770 K 加权后，比较最响的 400 毫秒。
    z=signal.lfilter([1.53512486,-2.69169619,1.19839281],[1.,-1.69065929,.73248077],x)
    z=signal.lfilter([1.,-2.,1.],[1.,-1.99004745,.99007225],z)
    power=np.cumsum(np.r_[0.,z*z])
    n=int(.4*fs)
    return 10*np.log10(max(power[n:]-power[:-n])/n)-.691

def space(x):
    h=rand.normal(size=int(fs*.37))
    h=signal.sosfilt(signal.butter(2,[200,5000],btype='bandpass',fs=fs,output='sos'),h)
    h*=np.exp(-np.arange(len(h))/(fs*.068))
    h[:600]=0
    h/=np.linalg.norm(h)
    for at,peak in [(.009,.45),(.016,-.25),(.025,.27),(.039,.21)]:
        h[int(fs*at)]+=peak
    return x+.13*signal.fftconvolve(x,h)[:len(x)]

def render(name):
    rate,x=wavfile.read(root/('raw_'+name+'.wav'))
    assert rate==fs and x.ndim==1
    x=x.astype(float)
    if name not in ('charge','slam'):
        x=space(x)
    x[:96]*=np.linspace(0,1,96)
    x[-1440:]*=np.linspace(1,0,1440)
    gain=10**((-18.5-measure(x))/20)
    for _ in range(4):
        y=.80*np.tanh(gain*x/.80)
        gain*=10**((-18.5-measure(y))/20)
    y*=min(1,.82/np.max(np.abs(signal.resample_poly(y,4,1))))
    assert np.all(np.isfinite(y))
    print(name,round(measure(y),2),'LUFS-M',round(20*np.log10(abs(y).max()),2),'dBFS')
    return y

def write(name,x):
    wavfile.write(out/(name+'.wav'),fs,np.rint(x*32767).astype('<i2'))

def demo(name, clips, interval):
    mix=np.zeros(int(fs*(interval*(len(clips)-1)+.5+len(clips[-1])/fs)))
    for i,clip in enumerate(clips):
        start=round(fs*(.20+i*interval))
        mix[start:start+len(clip)]=clip
    write(name,mix)
    subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-nostdin','-y','-i',str(out/(name+'.wav')),
                    '-codec:a','libmp3lame','-b:a','192k',str(out/(name+'.mp3'))],check=True)

names=['quick','edge','cleave','draw','sheathe','faint','slam','charge']
clips=[render(name) for name in names]
for i,(name,clip) in enumerate(zip(names,clips)):
    write(f'{i+1:02d}-{name}',clip)
demo('swords',clips[:3],1.3)
demo('actions',clips[3:],1.8)
