"""Huang_Plus 非音乐性拟音试听。所有声音在本地用噪声、摩擦与金属衰减模型生成。"""
from pathlib import Path
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
FS = 48000
r = np.random.default_rng(66417)
t = np.arange(2*FS)/FS
def band(x, lo, hi, order=2):
    return sg.sosfilt(sg.butter(order, [lo, hi], btype='bandpass', fs=FS, output='sos'), x)

def normal(x):
    return x / np.sqrt(np.mean(x*x) + 1.e-20)

def noise(lo, hi, velocity=1., order=2):
    """摩擦速度决定噪声带宽，先过采样再按瞬时速度重采样。"""
    if np.isscalar(velocity):
        return normal(band(r.standard_normal(len(t)),lo,hi,order))
    u = np.cumsum(velocity)
    a = normal(band(r.standard_normal(int(u[-1])+5), lo, hi, order))
    return np.interp(u,np.arange(len(a)),a)

def peak(t0, pre, tail):
    d=t-t0
    return np.exp(-0.5*(d/np.where(d<0,pre,tail))**2)

def fade(t0, decay, rise=.0005):
    a = np.maximum(t-t0,0)
    return -np.expm1(-a/rise)*np.exp(-a/decay)

def air(at, width=1., pitch=1., edge=1.):
    """近距离剑脊、剑刃和尾流。高频的掠过点略早。"""
    d=(t-at)/width
    v=(1.22-.52*np.tanh(d/.037))*pitch
    def p(offset, lead,tail):
        return peak(at+offset*width,lead*width,tail*width)
    x = .32 * noise(78,350,v)*p(.019,.051,.065)
    x += .53 * noise(145,460,v,3)*p(.01,.024,.041)
    x += .26 * noise(550,1040,v,3)*p(-.006,.035,.037)
    x += .105 * noise(1280,2450,v,3)*p(-.012,.034,.025)
    x += edge * .102 * noise(2800,7400,v)*p(-.003,.022,.039)
    x += edge * .125 * noise(2000,4500,v)*p(.004,.003,.013)
    x += .15 * noise(270,1320,v)*p(.044,.051,.079)
    x += .145 * noise(70,165,v)*p(.03,.036,.053)
    return x

def steel(at, size=1., tail=1., slide=0., attack=.0005):
    """异形钢片冲击，弯曲及扭转模态有不同的衰减与辐射效率。"""
    y=np.zeros_like(t)
    for f,amp,dec in [(523,.14,.032),(1120,.26,.074),(1657,.20,.105),
                      (2245,.22,.174),(3042,.14,.190),(3099,.085,.12),
                      (3967,.15,.084),(5325,.097,.070),(5990,.076,.053),
                      (7532,.096,.03),(8660,.042,.02),(9211,.05,.037)]:
        freq=f*size*r.uniform(.994,1.006)
        age=np.maximum(0,t-at)
        phase=2*np.pi*freq*(age + .055*slide*(-np.expm1(-age/.055)))
        y+=amp*np.sin(phase+r.uniform(-np.pi,np.pi))*fade(at,dec*tail,attack)
    y+=noise(1700,9200)*.25*fade(at,.008*tail,attack)
    return y

def scrape(begin,end,up=1.,pitch=1.):
    # 刀身在鞘口滑过，细小表面凹凸产生持续时间不同的摩擦声。
    z=np.clip((t-begin)/(end-begin),0,1)
    speed=1.+up*(z-.52)
    env=np.sin(np.pi*(z**1.65 if up>0 else z**.72))**.85
    grain = .9+.145*noise(24,80)+.095*noise(105,290)
    y = .16*noise(1340,7600,speed*pitch)+.105*noise(380,1650,speed*pitch)
    y += .135*noise(2490,2680,speed*pitch,3) + .064*noise(4180,4610,speed*pitch)
    y += .082*noise(710,944,speed*pitch,3)
    for f in [1193,1831,3502,5668]:
        y+=.055*noise(f-22,f+22,order=2)
    return y*grain*env

def knock(at, scale=1.,damp=1.):
    y=.72*noise(60*scale,220*scale)*fade(at,.038*damp,.0018)
    y+=.40*noise(280*scale,740*scale)*fade(at,.021*damp)
    y+=.29*noise(1100,5300)*fade(at,.009*damp,.00018)
    y+=.36*noise(2500,8270)*fade(at,.0025*damp,.00012)
    return y

def lock(at, size=1):
    return (.65*knock(at,size,.62)+.53*steel(at,.76*size,.18)
            +.32*knock(at+.023,size*1.9,.45)+.31*steel(at+.023,size,.22))

def save(name, x, length):
    x=band(x,45,15500)
    x=x[:round(length*FS)]
    x[:240]*=np.linspace(0,1,240)
    x[-2400:]*=np.linspace(1,0,2400)
    wavfile.write(ROOT/('raw_'+name+'.wav'),FS,(x/np.max(np.abs(x))*.9).astype(np.float32))

# A 短促的破风声
a=air(.108,.76,1.15,1.1) + .14*steel(.096,1.24,.42,.19,.004)
save('quick',a,.44)

# B 锐利的刃鸣，声音和手感集中在按下后的 0.1 秒
b=air(.109,.89,.94,1.15)+.57*scrape(.006,.131,.81,1.12)
b+=.83*steel(.092,1.01,.9,.077,.0022)+.29*steel(.099,1.19,.48,.13,.0032)
b+=.28*knock(.102,1.85,.62)
save('edge',b,.7)

# C 重剑劈砍，刀身、低频和斩击的短促爆裂声
c=.95*air(.172,1.27,.71,.94)+.21*scrape(.023,.194,.78,.77)
c+=1.45*knock(.196,.75,1.37)+.43*knock(.208,1.58)
c+=.82*steel(.194,.66,1.26,-.033)+.41*steel(.196,1.07,.56,.18)
c+=.42*noise(48,131)*fade(.196,.097,.006)
c+=.18*noise(880,4300)*fade(.199,.049)
save('cleave',c,.92)

# 上场拔剑
y=.48*lock(.035,1.16)+.89*scrape(.068,.39,1.09)
y+=.24*air(.348,1.02,1.35)+.38*steel(.28,.98,1.4,-.072,.038)
y+=.78*steel(.36,1.,1.39,.018,.003)+.27*steel(.368,1.32,1.3,.047,.004)
save('draw',y,1.24)

# 收回入鞘
y=.30*air(.124,1.17,.9)+.77*scrape(.048,.359,-.87,.85)
y+=.34*steel(.066,.83,.9,.07,.011)+.88*lock(.353,.94)+.35*knock(.355,.77)
save('sheathe',y,.7)

# 战败，剑落地、反弹，随后单膝触地
y=.25*air(.22,1.48,.63)+.15*scrape(.08,.34,-.95,.76)
y+=.30*noise(210,1780)*peak(.28,.046,.09)
for at,amp,sz,d in [(.34,1.,.86,1.51),(.365,.46,1.16,.81),(.554,.51,.88,.89),
                     (.68,.294,.87,.66),(.738,.17,.93,.43),(.773,.1,.86,.28)]:
    y+=amp*(steel(at,sz,d)+.43*knock(at,1.35,.57))
y+=.21*noise(170,720)*peak(.84,.09,.11)+.84*knock(.958,.79,1.28)
y+=.12*noise(220,3410)*fade(.954,.08,.012)+.25*lock(.995,.65)
save('faint',y,1.5)
