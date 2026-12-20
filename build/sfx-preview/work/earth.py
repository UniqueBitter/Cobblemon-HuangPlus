"""跳斩与聚能的无语音单声道试听。"""
from pathlib import Path
from scipy import signal
from scipy.io.wavfile import write
import numpy as np

out = Path(__file__).parent
sr = 48000
rng = np.random.default_rng(764)
t = np.arange(round(1.43 * sr))/sr

def band(v, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order,[lo,hi],fs=sr,btype='bandpass',output='sos'),v)

def air(lo,hi,n=len(t)):
    a = band(rng.normal(size=n), lo,hi, 3)
    return a/(np.std(a)+1.e-9)

def pulse(at, decay, attack=.001):
    dt=(t-at).clip(0)
    return np.exp(-dt/decay)*(-np.expm1(-dt/attack))

def sweep(points, freq, width=.33):
    # 并行的滤波带随时间交叠，得到扫风的动态共振。
    profile = np.interp(t,points,np.log(freq))
    y = 0*t
    for center in np.arange(min(profile)-width,max(profile)+width*1.1,width*.91):
        y += air(.76*np.exp(center),1.27*np.exp(center))*np.exp(-.5*((profile-center)/width)**2)
    return y*.72

def grit(x,at,f,amp,decay):
    k=int(sr*at)
    n=min(len(x)-k,round(decay*sr*7))
    if n<=20: return
    s=np.arange(n)/sr
    y=air(f*.5, min(17000,f*1.9),n)
    y+=.85*air(f*.89,f*1.06,n)+.38*air(120,660,n)
    x[k:k+n]+=amp*y*(-np.expm1(-s/.00018))*np.exp(-s/decay)

def finish(name,x):
    # 短反射尾音保留少许空间。
    impulse = air(140,5100)*pulse(.019,.072,.004)
    impulse /= np.linalg.norm(impulse)
    for dt,a in ((.012,.39),(.023,-.26),(.041,.23),(.061,.16)):
        impulse[int(sr*dt)]+=a
    x += .125*signal.fftconvolve(x,impulse)[:len(t)]
    x = band(x,37,15300)
    x = np.tanh(x/np.percentile(abs(x),99.9)*1.16)
    x *= np.clip((t[-1]-t)/.095,0,1)**2
    x *= .85/abs(x).max()
    write(out/f'raw_{name}.wav',sr,x.astype(np.float32))
    print(name, 'peak', abs(x).max(), 'rms',np.std(x))

def slam():
    hit=.238
    env=np.exp(-((t-.208)/.084)**2)*np.clip((.251-t)/.023,0,1)
    x=env*(.34*sweep([0,.13,.226,.264],[1480,930,225,154])+.145*air(100,730)+.07*air(2100,7950))
    # 剑锋先击岩石，随后地面闷响。
    x+=pulse(hit-.003,.027,.0003)*(.54*air(940,7200)+.22*air(5700,12200))
    x+=pulse(hit,.068)*(.76*air(145,520)+.45*air(570,1410))
    x+=pulse(hit+.015,.209,.01)*(.54*air(49,131)+.28*air(107,322)+.09*air(530,1670))
    dt=np.maximum(t-hit,0)
    x+=1.57*np.sin(2*np.pi*(53*dt+6*(-np.expm1(-dt/.027))))*pulse(hit,.108,.002)
    for f,a in ((1125,.19),(1815,.16),(3057,.12),(4867,.09),(7254,.067)):
        x+=a*pulse(hit,.105)*air(f*.994,f*1.006)
    for _ in range(112):
        d=rng.exponential(.171)
        grit(x,hit+.009+d,np.exp(rng.uniform(5.6,8.6)),rng.uniform(.038,.21)*np.exp(-1.7*d),rng.uniform(.002,.023))
    for d,f,a in ((.14,765,.27),(.217,2210,.21),(.31,585,.23),(.393,3260,.15),(.493,1029,.155),(.674,1643,.12),(.70,1543,.058),(.858,2257,.056)):
        grit(x,hit+d,f,a,.012)
        grit(x,hit+d+.012,f*1.2,a*.45,.006)
    finish('slam',x)

def charge():
    hit=.754
    u=(t/hit).clip(0,1)
    env=(u**.84)*np.clip((hit-.017-t)/.041,0,1)
    x=(.32*sweep([0,.35,.61,.74],[138,384,1230,2300],.25)
       +.21*air(86,304)+.075*air(2010,8480))*env*(.84+.16*np.sin(2*np.pi*(7*t+11*t**2)))
    x+=.19*sweep([0,.37,.68,.75],[2100,920,260,155])*(np.sin(np.pi*u)**1.3)
    for _ in range(67):
        k=.06+.67*rng.random()**.69
        grit(x,k,rng.uniform(1600,5400),rng.uniform(.05,.14)*k,.004)
    # 短暂收紧后爆开，气流和电弧向外散射。
    x+=pulse(hit,.013,.00025)*(.62*air(1300,9900)+.24*air(810,1990))
    x+=pulse(hit+.006,.094,.006)*(.44*air(84,402)+.19*air(1260,5550))
    x+=pulse(hit,.12,.001)*(.72*sweep([hit,hit+.052,hit+.165,hit+.37],[2870,987,351,202],.28))
    x+=pulse(hit+.004,.088,.002)*.93*air(60,142)
    x+=pulse(hit+.023,.16,.003)*.11*air(1830,9200)
    for _ in range(54):
        d=rng.exponential(.102)
        grit(x,hit+d,rng.uniform(1570,7200),.24*np.exp(-d*4),rng.uniform(.001,.009))
    finish('charge',x)

if __name__ == '__main__':
    slam()
    charge()
