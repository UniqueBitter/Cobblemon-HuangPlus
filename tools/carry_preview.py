"""按座位变换和玩家动作离线画出双人抱姿。默认借用另一套皮肤演示乘客。"""
import argparse
import json
import numpy as np
from preview import (ANIMATION, ATLAS, CORNERS, FACES, ROOT, Image, Rig, backdrop,
                     camera, draw, encode, sample, transform, uv_rects)


class CarryRig(Rig):
    def __init__(self, shiny=False):
        super().__init__(shiny)
        # 两个角色在同一深度缓冲中绘制，座位跟随胸腔。
        self.seat=next(i for i,bone in enumerate(self.bones,1) if bone[0]=='locator_seat_1')
        anchor=self.bones[self.seat-1][2]
        self.pivot=np.r_[anchor,1.]
        species=ROOT/'src/data/cobblemon/species/custom/huangplus.json'
        data=json.loads(species.read_bytes())
        ref=data['riding']['seats'][0]['poseAnimations'][0]['animations'][0]
        player=ANIMATION.with_name(ref['fileName']+'.animation.json')
        pose=json.loads(player.read_bytes())['animations'][ref['animationName']]['bones']
        skin=ATLAS.with_name('huangplus.png' if shiny else 'huangplus_shiny.png')
        self.skin=np.concatenate([self.skin,np.asarray(Image.open(skin).convert('RGBA'))],axis=1)
        # 玩家骨骼以髋关节为零点。Y 轴补偿玩家实体高度、原生骑乘偏移和玩家渲染比例。
        base=data['baseScale']
        hip=16*(-1.8/2+.35+.9375*(1.501-12/16))/base
        points=[]
        for name, pivot, origin, size, uv, overlay in [
            ('torso',[0,12,0],[-4,0,-2],[8,12,4],[16,16],[16,32]),
            ('head',[0,12,0],[-4,12,-4],[8,8,8],[0,0],[32,0]),
            ('arm_left',[5,10,0],[4,0,-2],[3,12,4],[32,48],[48,48]),
            ('arm_right',[-5,10,0],[-7,0,-2],[3,12,4],[40,16],[40,32]),
            ('leg_left',[1.9,0,0],[-.1,-12,-2],[4,12,4],[16,48],[0,48]),
            ('leg_right',[-1.9,0,0],[-3.9,-12,-2],[4,12,4],[0,16],[0,32])
        ]:
            rot=pose.get(name,{}).get('rotation',[0,0,0])
            part=transform(np.array(pivot),rot)
            for tex,pad in ((uv,0),(overlay,.5 if name=='head' else .24)):
                cube=dict(uv=[128+tex[0],tex[1]],size=size)
                corners=origin+CORNERS*(np.array(size)+2*pad)-pad
                points.append((corners@part[:3,:3].T+part[:3,3])*.9375/base+[0,hip,0])
                self.faces.extend((len(self.points)+len(points)-1,FACES[side],rect)
                                  for side,rect in uv_rects(cube,False).items())
        self.rider=np.array(points)

    def animate(self,clip,time):
        seat=self.matrices(clip,time)[self.seat]
        posed=self.rider@seat[:3,:3].T+(seat@self.pivot)[:3]
        return np.concatenate([super().animate(clip,time),posed])


def demo_frames(rig,args):
    # 在骨骼角度上交叉过渡，乘客全程由同一个定位点带动。
    segments=[('idle',.9),('walk',1.52),('run',1.12),('jump',.72),
              ('run',.56),('walk',.76),('idle',.95)]
    ends=np.cumsum([length for _,length in segments])
    bg=backdrop(round(args.size*1.4))
    def channels(name,second):
        clip=rig.animations['animation.huangplus.carry_'+name]
        time=second%clip['animation_length']
        return {bone:{k:np.asarray(sample(value,time)) for k,value in ch.items()}
                for bone,ch in clip['bones'].items()}
    for i in range(round(ends[-1]*args.fps)):
        at=i/args.fps
        n=int(np.searchsorted(ends,at,side='right'))
        t=at-(ends[n-1] if n else 0)
        bones=channels(segments[n][0],t)
        if n and t<.15:
            last=channels(*segments[n-1])
            f=t/.15
            f=f*f*(3-2*f)
            for bone,values in bones.items():
                for k,v in values.items():
                    values[k]=last[bone][k]*(1-f)+v*f
        points=rig.animate({'bones':bones},0)
        # 跳跃高度为演示值，游戏中由个体骑乘能力和物理引擎决定。
        phase=np.clip((at-ends[2])/.72,0,1)
        height=4*phase*(1-phase)*12
        points[:,:,1]+=height
        axes=camera(args.yaw-17*np.sin(at*2*np.pi/ends[-1])**2,6)
        center=np.array([-1.4,16.5+.66*height,-3])@axes[:2].T
        yield draw(rig,points,axes,(center,41+height*.45),bg,args.size)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shiny',action='store_true')
    parser.add_argument('--size',type=int,default=700)
    parser.add_argument('--yaw',type=float,default=-4)
    parser.add_argument('--video',action='store_true')
    parser.add_argument('--fps',type=int,default=24)
    parser.add_argument('--pose',choices=['idle','walk','run','jump'],default='idle')
    parser.add_argument('--time',type=float,default=.1)
    args=parser.parse_args()
    rig=CarryRig(args.shiny)
    if args.video:
        encode(ROOT/'build/huangplus-carry.mp4',demo_frames(rig,args),args)
        raise SystemExit
    pose=rig.animations['animation.huangplus.carry_'+args.pose]
    points=rig.animate(pose,args.time)
    axes=camera(args.yaw,6)
    center=np.array([-1.4,16.5,-3])@axes[:2].T
    frame=draw(rig,points,axes,(center,41),backdrop(round(args.size*1.4)),args.size)
    path=ROOT/'build'/('huangplus-carry-'+args.pose+'.png')
    path.parent.mkdir(exist_ok=True,parents=True)
    frame.save(path)
