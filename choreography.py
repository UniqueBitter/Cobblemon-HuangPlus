"""生成 Huang_Plus 的 Bedrock 动作源文件。时间单位为秒，角度单位为度。"""
from math import atan2, degrees, acos, sin, cos, pi
from pathlib import Path
import json

from arsenal import make_atlas
from rig import model, HAND, HILT_REST, EDGE_REST, SPARK_REST, SHARD_REST, REACH, SCABBARD

ROOT = Path(__file__).resolve().parent / 'src/assets/cobblemon'
RIG = ROOT / 'bedrock/pokemon'
TEXTURES = ROOT / 'textures/pokemon/2001_huangplus'
ZERO = (0,0,0)
ONE = (1,1,1)
CLIPS = {}


def vec(v):
    return [round(x, 4) + 0 if x else 0 for x in v]


def offset(target, rest):
    return tuple(a-b for a,b in zip(target,rest))


def register(name, frames, loop=False, sound=None):
    # 大角度转头或抬臂时沉肩。拔剑握取点保持原位置。
    frames = {t:dict(pose) for t,pose in frames.items()}
    for pose in frames.values():
        for side in ('r','l'):
            key = 'arm_'+side
            if (key,'position') in pose:
                continue
            if side=='r' and name in ('draw','sword_dance','slam') and pose['sword','rotation'] != GUARD:
                continue
            _,yaw,roll = pose['head','rotation']
            lower = min(.85,.12+abs(yaw)*.022+abs(roll)*.03)
            if name in ('ground_idle','sleep','travel') or pose['arm_r','rotation']==(CROSS_R[0],0,CROSS_R[1]):
                lower=0
            if name=='recoil' and side=='r' and pose['sword','rotation'] != GUARD:
                lower+=.29
            if lower:
                pose[key,'position']=(lower*(.2 if side=='l' else -.2),-lower,0)
        # 给鞋底的外层贴图留出厚度，跳砸和跪姿单独控制着地高度。
        if name not in ('slam','faint','sleep') or pose['sword','rotation']==GUARD:
            x,y,z = pose['body','position']
            pose['body','position']=(x,y+.26,z)
    # 为每个通道单独剔除静止段之间的多余关键帧，保留各段端点。
    frames = sorted(frames.items())
    duration = frames[-1][0]
    clip = {'animation_length': duration}
    if loop:
        assert frames[0][1] == frames[-1][1], name
        clip['loop'] = True
    if sound:
        clip['sound_effects'] = sound
    bones = {}
    for bone, channel in sorted(set().union(*(pose for _, pose in frames))):
        default = ONE if channel == 'scale' else ZERO
        keys = [(str(float(t)), vec(pose.get((bone,channel), default))) for t,pose in frames]
        if all(v == keys[0][1] for t,v in keys):
            value = keys[0][1]
            if value == list(default):
                continue
        else:
            value = {t:v for j,(t,v) in enumerate(keys)
                     if j == 0 or j == len(keys)-1 or not (keys[j-1][1] == v == keys[j+1][1])}
        bones.setdefault(bone,{})[channel] = value
    if bones:
        clip['bones'] = bones
    CLIPS['animation.huangplus.' + name] = clip


# 每条手臂用两组俯仰角、外展角控制。前臂和剑的方向独立于上臂。
CROSS_R = (-45,-27,-10,-70)
CROSS_L = (-56,33,-8,117)
READY_R = (-25,23,-60,26)
READY_L = (-21,-10,-80,21)
GUARD = (47,0,-42)
REST = (4,5,-5,4)
LEFT = (4,-5,-5,-4)


def figure(r=READY_R, l=READY_L, blade=GUARD, *, lean=(6,-14,0), head=(-5,14,0),
           drop=1.0, move=ZERO, stride=2.4, width=6, jump=None, draw=1, edge=1,
           glow=None, impact=None, foot=None):
    p = {}
    def rot(b,v):
        p[b,'rotation'] = v
    def pos(b,v):
        p[b,'position'] = v
    def size(b,v):
        p[b,'scale'] = (v,v,v) if isinstance(v,(int,float)) else v

    pos('body', [move[0],move[1]-drop,move[2]])
    rot('torso',lean)
    rot('head',head)
    for i,(side,arm) in enumerate([('r',r),('l',l)]):
        x,z,fx,fz = arm
        rot('arm_'+side,(x,0,z))
        # 外展角必须在上臂俯仰角抵消后再旋转。
        rot('elbow_'+side,(-x,0,0))
        rot('fore_'+side,(fx,0,fz-z))
        sign = 1 if side == 'r' else -1
        if jump:
            thigh, knee = jump[i]
        else:
            # 两节各六像素，给定脚掌前后落点和髋高反解膝盖弯曲。
            dz = sign*stride if not foot else foot[i]
            hc = 12-drop
            for _ in range(4):
                bend = degrees(acos(min(1,(dz*dz+hc*hc)**.5 / 12)))
                thigh = degrees(atan2(dz,hc)) - bend
                knee = 2*bend
                hc = 12-drop - 1.65*abs(sin((thigh+knee)*pi/180))
        rot('leg_'+side,(thigh,0,width*sign))
        rot('shin_'+side,(knee,0,0))
    rot('wrist_pitch',(-r[2],0,0))
    rot('wrist_roll',(0,0,-r[3]))
    pos('sword',offset(HAND,HILT_REST))
    # 缩短剑身时以护手为轴心，刃根始终停在手掌之外。
    dx,dy,dz = offset(HILT_REST,EDGE_REST)
    pos('edge',(dx,dy+3.5*(1-edge),dz))
    rot('sword',blade)
    size('sword',draw)
    size('sheathed',1-draw)
    size('edge',(1,edge,1))
    for i in range(6):
        spark, shard = f'spark{i}', f'shard{i}'
        if glow:
            spin, radius, k, z = glow
            a = (spin+60*i)*pi/180
            pos(spark,offset((radius*sin(a),19+radius*cos(a),z-9),SPARK_REST))
            rot(spark,(0,0,spin+60*i))
            size(spark,(k, k*(1 if i%2 else 1.45), k))
        else:
            size(spark,0)
        if impact:
            radius, h, k = impact
            a = (i*60+12)*pi/180
            pos(shard,offset((-5+radius*sin(a), h*(1 if i%2 else .58), -29+radius*cos(a)),SHARD_REST))
            rot(shard,(-radius*7, 60*i+12, (-1)**i*radius*6))
            size(shard,k*(.65 if i%2 else 1))
        else:
            size(shard,0)
    return p


def idle(b=0):
    return figure(CROSS_R, CROSS_L, (0,0,-222), lean=(-1+b,5,0),head=(3-b,-5,1),
                  drop=.12, stride=.4, width=3,draw=0)


def ready(b=0):
    return figure((-25+b,23,-60-b,26),READY_L,(47+b*2,0,-42),lean=(6+b,-14,0),
                  head=(-5-b,14,0),drop=1+.09*b)


def travel(i):
    # 左右腿错开半周期。脚掌着地、承重、后蹬、抬膝分别控制。
    steps = [(-24,8),(-19,17),(-7,15),(9,9),(17,10),(5,43),(-28,54),(-33,28)]
    i %= len(steps)
    swing = cos(i*pi/4)
    dip = [0.18,0.52,0.04,0.16][i%4]
    return figure((19*swing,6,-9+23*swing,4),(-19*swing,-6,-9-23*swing,-4),
                  (0,0,-222),lean=(5+dip,7*swing,-1.5*swing),head=(-4,-6*swing,1.5*swing),
                  drop=dip,width=2,draw=0,jump=(steps[i],steps[(i+4)%8]))


def carry_clips():
    # 正面看右臂在画面左侧托背，左臂从下方托腿。肩、肘和座位同步微动。
    def carry(legs=None, drop=.3, lift=0, lean=-4, twist=0, tilt=0, glance=0):
        pose = figure((-44,26,-76,-22),(-16,15,-68,20),(0,0,-222),
                      lean=(lean,twist,tilt),head=(7-lean+glance,6-twist,-tilt),
                      drop=drop,stride=.95,width=4,draw=0,jump=legs)
        pose['arm_r','position'] = (0,lift-.85,-.75)
        pose['arm_l','position'] = (0,lift-2.4,-1.45)
        pose['locator_seat_1','position'] = (0,lift,0)
        return pose

    register('carry_idle',{
        t:carry(drop=.31-.055*b, lift=.15*b, lean=-4+.45*b, glance=.65*b)
        for t,b in [(0,0),(.55,.74),(1.1,1),(1.65,.72),(2.2,0),
                    (2.75,-.72),(3.3,-1),(3.85,-.74),(4.4,0)]
    },True)

    # 前脚着地、屈膝承重、后蹬、离地、提膝。上身的小幅反向摆动保持抱姿。
    for fast in (False,True):
        if fast:
            steps=[(-39,14),(-31,37),(-10,29),(15,15),(29,13),(12,68),(-42,87),(-56,48)]
            drops=[.63,.83,-.08,.15]
        else:
            steps=[(-25,9),(-21,22),(-8,18),(8,12),(17,10),(3,47),(-30,55),(-34,29)]
            drops=[.17,.51,-.05,-.10]
        frames={}
        for i in range(9):
            s=cos(i*pi/4)
            bounce=cos(i*pi/2)
            frames[round(i*(.07 if fast else .095),3)]=carry(
                (steps[i%8],steps[(i+4)%8]), drop=drops[i%4],
                lift=(-.12 if fast else -.07)*bounce, lean=(2 if fast else -1.7)+.65*bounce,
                twist=(3 if fast else 2)*s, tilt=(-1.2 if fast else -.75)*s, glance=-4)
        register('carry_run' if fast else 'carry_walk',frames,True)

    # 空中姿势可跨越任意长度的下落，持续托稳乘客，避免超时回到编辑姿势。
    register('carry_jump',{
        0:carry(((-36,58),(-7,46)),drop=.24,lift=.27,lean=1,glance=-4),
        .26:carry(((-49,73),(-6,57)),drop=.3,lift=.42,lean=3,tilt=-1,glance=-7),
        .52:carry(((-42,65),(-13,62)),drop=.35,lift=.36,lean=2,glance=-4),
        .78:carry(((-30,48),(-9,42)),drop=.2,lift=.23,lean=0,glance=-3),
        1.04:carry(((-36,58),(-7,46)),drop=.24,lift=.27,lean=1,glance=-4)
    },True)


def rider_clip():
    # 玩家使用自己的皮肤。由定位点将坐姿横转、后倾，玩家根节点沿用原生坐姿的高度基准。
    return {'format_version':'1.8.0','animations':{
        'animation.huangplus_rider.carry':{
            'loop':'hold_on_last_frame',
            'bones':{
                'body':{'position':[0,-10,0]},
                'head':{'rotation':[10,69,22]},
                'arm_left':{'rotation':[-24,42,6]},
                'arm_right':{'rotation':[-13,-18,-2]},
                'leg_left':{'rotation':[-53,-3,0]},
                'leg_right':{'rotation':[-43,3,0]}
            }
        }
    }}


def call_and_recoil():
    # 放出和叫声由实体的客户端状态统一触发，避免放出光束和后续叫声重复。
    def call(r,l,lean,head,drop):
        return figure(r,l,(0,0,-222),lean=lean,head=head,drop=drop,stride=.4,width=3,draw=0)
    register('cry',{
        0:idle(),
        .08:call((-49,-17,-23,-62),(-54,20,-16,97),(5,5,0),(10,-5,1),.58),
        .22:call((-32,13,-48,-26),(-35,-9,-42,44),(-4,1,0),(-11,-1,0),.16),
        .37:call((-13,37,-25,26),(-17,-34,-31,-20),(-8,-6,0),(-19,4,-2),.03),
        .57:call((-11,28,-24,21),(-13,-26,-26,-16),(-5,-4,0),(-14,3,-1),.08),
        .76:call((-36,12,-32,-14),(-40,-9,-39,30),(2,1,0),(-2,-2,0),.34),
        .99:call((-50,-16,-17,-61),(-56,20,-12,102),(1,5,0),(6,-5,1),.23),
        1.17:idle()})
    register('battle_cry',{
        0:ready(),
        .08:figure((-27,24,-56,31),READY_L,(56,0,-48),lean=(12,-16,1),head=(1,16,0),drop=1.6),
        .29:figure((-41,44,-78,45),(-31,-21,-51,22),(15,0,-25),lean=(-4,-8,-2),head=(-14,8,0),drop=.47),
        .49:figure((-43,40,-81,41),(-30,-19,-58,30),(11,0,-20),lean=(-3,-9,-3),head=(-12,9,0),drop=.55),
        .72:figure((-32,30,-67,28),READY_L,(32,0,-32),lean=(4,-12,-1),head=(-4,13,1),drop=.9),
        .97:figure((-24,23,-59,26),READY_L,(49,0,-43),drop=1.1),
        1.17:ready()})
    register('recoil',{
        0:ready(),
        .07:figure((-42,5,-78,12),(-46,1,-64,62),(27,0,9),lean=(-7,-25,6),head=(5,7,-1),drop=1.4,move=(0,0,.85)),
        .15:figure((-34,17,-67,32),(-35,-13,-69,44),(39,0,-22),lean=(-11,-20,4),head=(6,9,0),drop=1.85,move=(0,0,1.22)),
        .29:figure((-18,25,-53,28),READY_L,(56,0,-51),lean=(11,-11,0),head=(-3,11,0),drop=1.53,move=(0,0,.48)),
        .48:ready()})


def idle_clips():
    breath = [0,.7,1,.7,0,-.7,-1,-.7,0]
    register('ground_idle',{i*.5:idle(b) for i,b in enumerate(breath)},True)
    register('battle_idle',{i*.375:ready(b) for i,b in enumerate(breath)},True)
    register('travel',{i/10:travel(i) for i in range(9)},True)
    def sleep(b):
        return figure(CROSS_R,CROSS_L,(0,0,-222),lean=(17+b,0,0),head=(15,0,-2),
                      drop=9.45,draw=0,width=6,jump=((-89,3),(-91,5)))
    register('sleep',{i*.5:sleep(b) for i,b in enumerate(breath)},True)
    call_and_recoil()


def drawing():
    # 沿背鞘角度握剑，取等价负角以顺着抽剑方向插值。
    angle = (*SCABBARD[:2], SCABBARD[2]-360)
    def take(t):
        return figure(REACH,(-19,-13,-67,53),angle,lean=(4,15,-5),
                    head=(-8,-26,6),drop=.8,draw=t,edge=.02)
    steps = {
        0:idle(),
        .14:figure((-47,6,-35,-54),(-51,4,-23,78),(0,0,-222),lean=(3,5,1),head=(8,-7,2),drop=.3,draw=0),
        .31:figure((-14,67,-22,88),(-24,-16,-48,33),(0,0,-222),lean=(4,8,4),head=(2,-14,0),drop=.45,draw=0),
        .5:figure((4,126,14,85),(-18,-17,-56,39),(0,0,-222),lean=(5,13,-1),head=(-4,-24,4),drop=.7,draw=0),
        .68:take(0),.74:take(0),.75:take(1),.82:take(1),
        .96:figure((25,132,105,-18),(-15,-17,-61,51),(3,0,-215),lean=(0,18,-7),
                 head=(-2,-20,4),drop=.5,edge=.17),
        1.08:figure((8,120,25,88),(-18,-22,-53,41),(-3,0,-179),lean=(-3,20,-7),
                  head=(0,-20,5),drop=.4,edge=.62),
        1.24:figure((-13,88,-78,90),(-8,-26,-45,28),(12,0,-122),lean=(2,11,-4),head=(-3,-13,2),drop=.6),
        1.43:figure((-33,42,-70,57),(-15,-20,-68,13),(16,0,-41),lean=(10,-10,2),head=(-8,10,-2),drop=1.3),
        1.62:figure((-28,24,-62,30),READY_L,(46,0,-37)),
        1.88:ready()}
    register('draw',steps)
    # 在对战中直接登场可能跳过姿势切换。剑舞提供一次主动收剑再拔剑的机会。
    dance = {0:ready(),.21:steps[1.43],.43:steps[1.24],.54:steps[1.08],
             .69:steps[.96],.85:take(1),.86:take(0),1.11:take(0)}
    dance.update({round(t+.37,3):frame for t,frame in steps.items() if t>=.75})
    # 入鞘卡扣在 0.85 秒，拔剑的金属亮音约在 1.5 秒。
    register('sword_dance',dance,sound=effects((.50,'recall'),(1.13,'cry')))

def effects(*events):
    return {str(t):{'effect':'cobblemon:pokemon.huangplus.'+name} for t,name in events}


def striking():
    # 接触点对齐 Cobblemon 通用招式在 1.2 秒处的命中效果。
    slash = {
        0:ready(), .19:figure((-25,20,-66,33),READY_L,(38,0,-40),lean=(10,-18,0),drop=1.6),
        .42:figure((-14,49,-67,66),(-34,-10,-60,54),(12,0,-58),lean=(9,4,4),head=(-9,-5,-2),drop=1.9),
        .73:figure((-23,81,-81,63),(-49,3,-43,71),(-19,0,-69),lean=(2,43,3),head=(-2,-39,0),drop=1.65),
        .98:figure((-26,94,-103,48),(-59,7,-56,70),(-37,0,-42),lean=(-4,56,1),head=(5,-47,-3),drop=1.8,move=(0,0,1)),
        1.07:figure((-46,74,-107,42),(-42,-4,-49,51),(-21,0,-50),lean=(1,45,4),head=(0,-43,0),drop=2),
        1.145:figure((-73,45,-103,8),(-15,-30,-22,12),(49,0,-51),lean=(7,21,5),head=(-8,-22,0),drop=2.3,move=(0,0,-2)),
        1.2:figure((-90,4,-90,0),(24,-28,7,-9),(84,0,1),lean=(12,-19,6),head=(-11,13,0),drop=2.6,move=(0,0,-4)),
        1.27:figure((-87,-21,-87,-25),(37,-28,20,-21),(64,0,106),lean=(16,-56,8),head=(-15,37,-4),drop=3.1,move=(0,0,-5)),
        1.38:figure((-74,-16,-86,-43),(43,-22,31,-18),(37,0,104),lean=(18,-70,8),head=(-17,48,-4),drop=3.3,move=(0,0,-5.4)),
        1.56:figure((-69,-15,-89,-41),(36,-20,14,-20),(29,0,110),lean=(13,-61,6),head=(-12,41,-3),drop=2.9,move=(0,0,-4)),
        1.79:figure((-50,12,-79,1),(1,-19,-24,15),(49,0,20),lean=(8,-25,0),head=(-6,22,0),drop=1.9,move=(0,0,-1.2)),
        1.99:figure((-30,26,-65,28),READY_L,(47,0,-49),drop=1.2),2.22:ready()}
    # 身体转过剑锋时沉肩，让出下巴和耳侧的空间。
    for time,lower in ((.73,.6),(.98,1), (1.07,.65),(1.145,.4),
                       (1.2,.65),(1.27,1.35),(1.38,1.5),(1.56,1.35),(1.79,.45)):
        slash[time]['arm_l','position']=(lower*.25,-lower,.2)
    for time,lower in ((1.07,.65),(1.145,1.05),(1.2,.5),(1.56,.24),(1.79,.47)):
        slash[time]['arm_r','position']=(-lower*.28,-lower,0)
    register('slash',slash,sound=effects((1.07,'attack')))

    def focus(a,glow,drop,pitch,twist):
        return figure((-22,42,-56,57),a,(61,0,-68),lean=(pitch,twist,0),
                      head=(-pitch+3,-twist,0),glow=glow,drop=drop)
    register('charge',{
        0:ready(),
        .2:focus((-26,-34,-56,5),(0,6,0,0),1.6,9,-6),
        .41:focus((-38,-15,-55,48),(38,5.8,.36,1),2,12,-1),
        .62:focus((-46,7,-37,75),(84,4.1,.64,2),2,14,-3),
        .83:focus((-50,10,-21,82),(137,3.6,.76,2),2.4,15,-6),
        1.04:focus((-42,17,-28,71),(206,2.45,.88,2),2.7,16,-9),
        1.12:focus((-40,18,-32,68),(250,1.2,.66,2),2.9,17,-10),
        1.21:figure((23,22,4,2),(-80,10,-98,0),(57,0,-83),lean=(4,32,-4),head=(-6,-29,2),
                    drop=1.3,move=(0,0,-1.5),glow=(299,3.5,1.3,-4)),
        1.32:figure((28,29,8,14),(-92,9,-99,1),(51,0,-89),lean=(1,39,-6),head=(-3,-32,3),
                    drop=1,move=(0,0,-2),glow=(338,8.2,.87,-11)),
        1.52:figure((21,28,4,7),(-82,7,-96,5),(54,0,-90),lean=(5,34,-4),head=(-5,-30,3),
                    drop=1.4,move=(0,0,-1.6),glow=(370,12,0,-20)),
        1.75:figure((4,31,-27,22),(-57,-18,-73,8),(64,0,-70),lean=(9,6,0),head=(-8,-6,0),drop=1.65),
        2.05:ready()},sound=effects((.45,'charge')))


def jumping():
    def ground(*args, **kwargs):
        # 屈膝吸收落地冲击，给脚掌前角留出余量，保持手腕与剑尖高度。
        pose=figure(*args, **kwargs)
        for side in ('r','l'):
            b = ('shin_'+side,'rotation')
            pose[b]=(pose[b][0]+4.5,0,0)
        return pose
    def land(h,fx):
        return ground((-58,2,-80,0),(-22,-33,-86,66),(82-(h-3.2)*3.3,0,0),lean=(35,0,-5),
                      head=(-25,0,4),drop=h,move=(0,0,-2),stride=3.2,width=9,impact=fx)
    register('slam',{
        0:ready(), .16:ground((-20,35,-52,39),READY_L,(59,0,-64),lean=(14,-9,0),drop=2.4),
        .34:ground((7,10,4,22),(-39,-8,-51,32),(61,0,-78),lean=(32,-2,-4),head=(-17,0,0),drop=4.6),
        .43:ground((7,47,-22,78),(-21,-29,-13,-36),(51,0,-73),lean=(15,6,-4),head=(-17,-6,2),drop=2.2),
        .55:figure((-38,97,-94,88),(-36,-29,-36,-54),(0,0,-46),lean=(-6,13,-4),head=(14,-11,-3),
                   drop=0,move=(0,6,-.3),jump=((-15,42),(-51,58))),
        .72:figure((-125,-16,-162,-43),(-74,-19,-91,-26),(-24,0,-23),lean=(-11,21,-3),head=(18,-12,-8),
                   drop=0,move=(0,13.1,-.6),jump=((-19,96),(-82,95))),
        .84:figure((-154,-8,-197,-26),(-85,-19,-108,-3),(-38,0,-31),lean=(-12,18,0),head=(21,-14,-11),
                   drop=0,move=(0,14.4,-1),jump=((-24,105),(-87,93))),
        .97:figure((-153,-8,-191,-25),(-94,-14,-103,-8),(-33,0,-28),lean=(-8,12,0),head=(19,-9,-13),
                   drop=0,move=(0,12,-1.4),jump=((-29,97),(-72,84))),
        1.08:figure((-136,-5,-147,-19),(-84,-29,-90,1),(-11,0,-11),lean=(7,5,-3),head=(4,-4,-5),
                    drop=0,move=(0,6.6,-1.7),jump=((-20,63),(-52,49))),
        1.16:figure((-94,5,-108,3),(-53,-33,-86,36),(54,0,-3),lean=(24,2,-5),head=(-11,-1,1),
                    drop=0,move=(0,.3,-2),jump=((-14,54),(-36,41)),impact=(0,0,0)),
        1.205:land(4.2,(.8,0,.18)),1.26:land(4.8,(3.4,.6,.77)),1.36:land(4.35,(6.4,3.5,1)),
        1.48:land(4.05,(9,4,.7)),1.65:land(3.9,(11,0,0)),
        1.92:ground((-45,14,-72,23),(-19,-16,-61,42),(72,0,-32),lean=(18,-6,0),
                    head=(-13,6,0),drop=2.4,move=(0,0,-1)),2.23:ready()},sound=effects((.96,'slam')))
    register('faint',{
        0:ready(),.21:ground(REST,LEFT,(66,0,-61),lean=(-10,4,-5),head=(11,0,0),drop=.65),
        .38:ground((-7,11,-15,12),(-4,-10,-19,3),(55,0,-77),lean=(6,0,0),head=(14,1,1),drop=1.8,edge=.8),
        .56:ground((-18,17,-26,21),(-9,-15,-32,9),(43,0,-95),lean=(23,-4,5),head=(17,2,3),
                   drop=3,edge=.55),.66:ground((-14,15,-21,17),(-13,-12,-34,8),(34,0,-94),lean=(26,-2,6),
                   head=(18,0,4),drop=3.5,edge=.01),.67:ground((-14,15,-21,17),(-13,-12,-34,8),(34,0,-94),lean=(26,-2,6),
                   head=(18,0,4),drop=3.5,edge=.01,draw=0),1:figure((-11,6,-35,7),(-27,-8,-19,0),(29,0,-112),lean=(36,5,8),head=(22,1,6),
                   drop=5.9,draw=0,jump=((-52,144),(-91,97))),
        1.85:figure((-19,6,-36,-5),(-30,-2,-22,2),(29,0,-112),lean=(43,4,8),head=(28,2,9),
                    drop=6,draw=0,jump=((-52,144),(-91,97)))})


def poser():
    def play(name):
        return f"q.bedrock_primary('huangplus', '{name}', q.curve('one'))"

    acts = {key:play(key) for key in ('cry','recoil','faint')}
    for animation, keys in {
        'slash':'physical behemothblade sacredsword slash solarblade cut airslash psychocut',
        'charge':'special status doubleteam',
        'sword_dance':'swordsdance',
        'slam':'earthquake precipiceblades stompingtantrum bulldoze hammerarm heatcrash heavyslam bodypress bodyslam'
    }.items():
        acts.update({key:play(animation) for key in keys.split()})
    def stance(types,clip,**kwargs):
        anims=[f"q.bedrock('huangplus', '{clip}')"]
        if clip != 'sleep':
            anims.insert(0,"q.look('head')")
        return dict(poseTypes=types.split(), animations=anims, **kwargs)

    intro={'battle-standing':play('draw')}
    def carried(types,clip,condition):
        return dict(poseTypes=types.split(),isBattle=False,
                    condition='q.has_entity && q.is_ridden && '+condition,
                    animations=[f"q.bedrock('huangplus', '{clip}')"],
                    transformTicks=3,transformToTicks=3)
    free='!q.has_entity || !q.is_ridden'
    poses={
        'battle-standing':stance('STAND FLOAT','battle_idle',isBattle=True,
                                 namedAnimations={'cry':play('battle_cry')}),
        'carry-jump':carried('STAND WALK FLOAT SWIM','carry_jump','q.in_air'),
        'carry-run':carried('WALK SWIM','carry_run','!q.in_air && q.is_sprinting'),
        'carry-walk':carried('WALK SWIM','carry_walk','!q.in_air && !q.is_sprinting'),
        'carry-idle':carried('STAND FLOAT','carry_idle','!q.in_air'),
        'standing':stance('STAND FLOAT','ground_idle',isBattle=False,condition=free,transitions=intro),
        'display':stance('NONE PORTRAIT PROFILE','ground_idle'),
        'walking':stance('WALK SWIM','travel',condition=free,transitions=intro),
        'sleep':stance('SLEEP','sleep')}
    # 详情页的 66×66 预览框有独立的镜头偏移，给头部和背剑留出边距。
    return dict(rootBone='huangplus',portraitScale=2.3,portraitTranslation=[0,1.1,0],
                firstPersonCameraOffset={'seat_1':[0,.45,0]},
                thirdPersonCameraOffset={'seat_1':[0,.4,.5],'seat_1_reverse':[0,.4,.5]},
                thirdPersonCameraOffsetNoViewBobbing={'seat_1':[0,.4,.5],'seat_1_reverse':[0,.4,.5]},
                profileScale=.79,profileTranslation=[0,0,0],
                profileSummaryScale=.63,profileSummaryTranslation=[0,.77,0],
                animations=acts,poses=poses)


def save(folder,filename,obj):
    path = RIG / folder / '2001_huangplus' / filename
    path.parent.mkdir(parents=True,exist_ok=True)
    # 数字向量单行显示。
    import re
    text = json.dumps(obj,ensure_ascii=False,indent=2)
    text = re.sub(r'\[[\s\d.,-]+\]', lambda m: ' '.join(m.group().split()).replace('[ ','[').replace(' ]',']'), text)
    path.write_text(text+'\n',encoding='utf8')


if __name__ == '__main__':
    idle_clips()
    drawing()
    striking()
    jumping()
    carry_clips()
    save('models','huangplus.geo.json',model())
    save('animations','huangplus.animation.json',dict(format_version='1.8.0',animations=CLIPS))
    save('animations','huangplus_rider.animation.json',rider_clip())
    save('posers','huangplus.json',poser())
    for skin in ('huangplus', 'huangplus_shiny'):
        (TEXTURES/f'{skin}_atlas.png').write_bytes(make_atlas((TEXTURES/f'{skin}.png').read_bytes(), True))
