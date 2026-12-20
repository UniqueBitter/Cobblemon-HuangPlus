"""Huang_Plus 人形骨架。尺寸为 Bedrock 模型像素，向前为 -Z。"""
from math import cos, sin, radians

# 静止编辑时，未启用的手持剑和特效收在身体内部，背鞘保留自己的剑柄。
# 动画用父节点局部位移将这些部件送回实际使用的枢轴。
HAND = (-5.5, 13.3, 0)
REACH = (36, 140, 93, 40)
SCABBARD = (5, 0, 141)
HILT_REST = (0, 18, 0)
EDGE_REST = (0, 10, 0)
SPARK_REST = (0, 19, 0)
SHARD_REST = (0, 16, 0)
CARRY_SEAT = (-.75, 16.1, -8.45)


def cube(origin, size, uv, pad=0):
    c = dict(origin=origin, size=size, uv=uv)
    if pad:
        c['inflate'] = pad
    return c


def outfit(origin, size, uv, layer, pad=.24):
    return [cube(origin, size, uv), cube(origin, size, layer, pad)]


def grip():
    return [cube([-.5,-3.5,-.5], [1,6,1], [80,24], .12),
            cube([-3.5,2.5,-1], [7,1,2], [80,20]),
            cube([-1,-4.1,-1], [2,2,2], [86,24], -.34),
            cube([-1,2,-1], [2,2,2], [86,24], .15)]


def model(slim=True):
    bones = []

    def joint(name, parent, pivot, cubes=None, **extra):
        b = dict(name=name, pivot=list(pivot), **extra)
        if parent:
            b['parent'] = parent
        if cubes:
            b['cubes'] = cubes
        bones.append(b)

    joint('huangplus', None, [0,0,0], locators={'ground':[0,0,0]})
    joint('body', 'huangplus', [0,12,0],
          locators={'middle':[0,16,0], 'target':[0,17,-1], 'center':[0,16,0]})
    # 背鞘与上背之间保留肩、肘的活动空间，由背扣连接。
    jacket = outfit([-4,12,-2],[8,12,4],[16,16],[16,32])
    jacket.append(cube([-2.5,15.5,1.9],[3,3,4],[96,40]))
    joint('torso', 'body', [0,12,0], jacket,
          locators={'chest':[0,20,-2], 'special':[0,20,-10]})
    # 横抱的支点与双肩共用胸腔坐标，转身或起跳时不会被头部视线带走。
    joint('locator_seat_1', 'torso', CARRY_SEAT, rotation=[-39,-91,0],
          locators={'seat_1':list(CARRY_SEAT)})
    joint('head', 'torso', [0,24,0], outfit([-4,24,-4],[8,8,8],[0,0],[32,0],.49),
          locators={'head':[0,29,0], 'mouth':[0,25,-4.3], 'eye1':[-2,27,-4], 'eye2':[2,27,-4]})
    # 手臂绕肩旋转。肘部反向枢轴消去上臂的俯仰，便于在胸前交叉前臂。
    width = 3 if slim else 4
    for side, sign, base, layer, boot, trouser, u in (
        ('r',-1,[40,16],[40,32],[0,16],[0,32],64),
        ('l', 1,[32,48],[48,48],[16,48],[0,48],96)):
        x, ax = sign*5.5, 4 if sign == 1 else -4-width
        joint('arm_'+side, 'torso', [x,22,0], outfit([ax,17,-2],[width,7,4],base,layer))
        joint('elbow_'+side,'arm_'+side,[x,17,0])
        joint('fore_'+side,'elbow_'+side,[x,17,0],
              outfit([ax,12,-2],[width,5,4],[u,0],[u+16,0],.23),
              locators={'hand_'+side:[x,13.3,-1]})
        lx = 2*sign
        joint('leg_'+side, 'body', [lx,12,0], outfit([lx-2,6,-2],[4,6,4],boot,trouser))
        joint('shin_'+side,'leg_'+side,[lx,6,0],
              outfit([lx-2,0,-2],[4,6,4],[u,10],[u+16,10],.23),
              locators={'foot_'+side:[lx,0,0]})

    # 在肩后握住剑时，右掌与收鞘剑柄的枢轴完全重合。
    def endpoint(length, pitch, roll):
        a, b = radians(pitch), radians(roll)
        return (-length*cos(a)*sin(b), -length*cos(a)*cos(b), length*sin(a))

    back = [round(sum(v),4) for v in zip((-5.5,22,0), endpoint(5,*REACH[:2]),
                                         endpoint(17-HAND[1],*REACH[2:]))]
    def shifted(cubes, origin):
        for c in cubes:
            c['origin'] = [round(a+b,4) for a,b in zip(c['origin'],origin)]
        return cubes

    joint('scabbard', 'torso', back, shifted([
        cube([-2,4,-1],[4,16,2],[98,20]),
        cube([-2.5,3.7,-1.5],[5,2,3],[112,20])],back), rotation=list(SCABBARD))
    joint('sheathed','scabbard',back,shifted(grip(),back))
    joint('wrist_pitch','fore_r',HAND)
    joint('wrist_roll','wrist_pitch',HAND)
    joint('sword','wrist_roll',HILT_REST,shifted(grip(),HILT_REST))
    joint('edge','sword',EDGE_REST,shifted([
        cube([-1.5,3.5,-.5],[3,14,1],[64,20]),
        cube([-.5,17.5,-.5],[1,2,1],[74,20])],EDGE_REST),
        locators={'blade':[0,EDGE_REST[1]+19.5,0]})
    # 释放蓄力时的棱晶、落地扬起的碎石均随主动画收放。
    for i in range(6):
        joint('spark'+str(i),'torso',SPARK_REST,shifted([
            cube([-.5,-1.5,-.5],[1,3,1],[64 if i%2 else 80,40])],SPARK_REST))
        joint('shard'+str(i),'huangplus',SHARD_REST,shifted([
            cube([-1,0,-1],[2,3,2],[96,40]),cube([-1,3,-1],[2,1,2],[112,40])],SHARD_REST))
    return {'format_version':'1.12.0','minecraft:geometry':[{
        'description':{'identifier':'geometry.huangplus','texture_width':128,'texture_height':64,
                       'visible_bounds_width':5,'visible_bounds_height':5,'visible_bounds_offset':[0,1.8,0]},
        'bones':bones}]}
