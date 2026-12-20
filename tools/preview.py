"""离线预览 Huang_Plus 的 Bedrock 骨骼动画，不启动游戏。

python -B tools/preview.py
python -B tools/preview.py --frame slash 0.45 --size 840
python -B tools/preview.py --clips ground_idle:1.5 draw battle_idle:0.5 slash charge slam

需要 numpy、Pillow，导出视频时还需系统 ffmpeg 或 imageio-ffmpeg。
"""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/assets/cobblemon'
MODEL = ASSETS / 'bedrock/pokemon/models/2001_huangplus/huangplus.geo.json'
ANIMATION = ASSETS / 'bedrock/pokemon/animations/2001_huangplus/huangplus.animation.json'
ATLAS = ASSETS / 'textures/pokemon/2001_huangplus/huangplus_atlas.png'
CLIPS = ('ground_idle:0.7 cry ground_idle:0.45 travel:1.6 ground_idle:0.4 draw '
         'battle_idle:0.5 battle_cry recoil battle_idle:0.35 slash battle_idle:0.45 '
         'charge battle_idle:0.5 slam battle_idle:1.25').split()

# 顶点索引的三位分别表示是否取 x、y、z 各自的最大值。
CORNERS = np.array([[(i >> bit) & 1 for bit in range(3)] for i in range(8)])
# 每个面依次列出左上、右上、左下三点。相机是正交投影，第四点可直接推算。
FACES = {
    'north': (2, 3, 0), 'south': (7, 6, 5),
    'west': (6, 2, 4), 'east': (3, 7, 1),
    'up': (6, 7, 2), 'down': (0, 1, 4),
}
ZERO = (0, 0, 0)
ONE = (1, 1, 1)


def uv_rects(cube, mirror):
    w, h, d = cube['size']
    uv = cube['uv']
    if isinstance(uv, dict):
        rects = {name: (*face['uv'], *face['uv_size']) for name, face in uv.items()}
    else:
        u, v = uv
        rects = {
            'west': (u, v+d, d, h), 'north': (u+d, v+d, w, h),
            'east': (u+d+w, v+d, d, h), 'south': (u+2*d+w, v+d, w, h),
            'up': (u+d, v, w, d), 'down': (u+d+w, v+d, w, -d),
        }
    if mirror:
        rects['west'], rects['east'] = rects['east'], rects['west']
        rects = {name: (u+w, v, -w, h) for name, (u, v, w, h) in rects.items()}
    return rects


def transform(pivot, rotation, position=ZERO, scale=ONE):
    x, y, z = np.radians(rotation) * [-1, 1, -1]
    a, b, c = math.cos(x), math.cos(y), math.cos(z)
    i, j, k = math.sin(x), math.sin(y), math.sin(z)
    matrix = np.eye(4)
    matrix[:3, :3] = np.array([
        [c*b, c*j*i-k*a, c*j*a+k*i],
        [k*b, k*j*i+c*a, k*j*a-c*i],
        [-j, b*i, b*a],
    ]) * scale
    matrix[:3, 3] = pivot + np.asarray(position) - matrix[:3, :3] @ pivot
    return matrix


def sample(channel, time):
    if not isinstance(channel, dict):
        return channel
    keys = sorted((float(t), p) for t, p in channel.items())
    last, prev = keys[0]
    if time <= last:
        return prev
    for t, p in keys[1:]:
        if time <= t:
            return np.array(prev) + (np.array(p) - prev) * ((time-last) / (t-last))
        last, prev = t, p
    return prev


class Rig:
    def __init__(self, shiny=False):
        geo = json.loads(MODEL.read_text(encoding='utf8'))['minecraft:geometry'][0]
        atlas = ATLAS.with_name('huangplus_shiny_atlas.png') if shiny else ATLAS
        self.skin = np.array(Image.open(atlas).convert('RGBA'))
        self.animations = json.loads(ANIMATION.read_text(encoding='utf8'))['animations']
        self.bones, self.faces = [], []
        bones = {b['name']: b for b in geo['bones']}
        order = {None: 0}
        points, owners = [], []
        while bones:
            ready = [b for b in bones.values() if b.get('parent') in order]
            if not ready:
                raise ValueError('未找到骨骼的父节点，或骨骼存在循环引用')
            for bone in ready:
                name = bone['name']
                order[name] = len(order)
                self.bones.append((name, order[bone.get('parent')], np.array(bone['pivot']),
                                   np.array(bone.get('rotation', ZERO))))
                del bones[name]
                for cube in bone.get('cubes', []):
                    pad = cube.get('inflate', bone.get('inflate', 0))
                    corners = cube['origin'] + CORNERS * (np.array(cube['size']) + 2*pad) - pad
                    if 'rotation' in cube:
                        local = transform(cube.get('pivot', ZERO), cube['rotation'])
                        corners = corners @ local[:3, :3].T + local[:3, 3]
                    rects = uv_rects(cube, cube.get('mirror', bone.get('mirror', False)))
                    self.faces.extend((len(points), FACES[side], uv) for side, uv in rects.items())
                    owners.append(order[name])
                    points.append(corners)
        self.points = np.array(points)
        self.owners = np.array(owners)

    def matrices(self, clip, time):
        matrices = [np.eye(4)]
        for name, parent, pivot, rest in self.bones:
            bone = clip.get('bones', {}).get(name, {})
            rotation = rest + sample(bone.get('rotation', ZERO), time)
            position = sample(bone.get('position', ZERO), time)
            scale = sample(bone.get('scale', ONE), time)
            matrices.append(matrices[parent] @ transform(pivot, rotation, position, scale))
        return np.array(matrices)

    def animate(self, clip, time):
        m = self.matrices(clip, time)[self.owners]
        return self.points @ m[:, :3, :3].transpose(0, 2, 1) + m[:, None, :3, 3]

    def frames(self, args):
        for entry in ([args.frame[0]] if args.frame else args.clips):
            name, _, duration = entry.partition(':')
            clip = self.animations['animation.huangplus.' + name]
            length = clip['animation_length']
            if args.frame:
                yield self.animate(clip, float(args.frame[1]))
                break
            count = max(1, round(float(duration or length) * args.fps))
            for idx in range(count):
                t = idx/args.fps
                yield self.animate(clip, t % length if clip.get('loop') is True else min(t, length))


def camera(yaw, pitch):
    x, y = math.radians(yaw), math.radians(pitch)
    c, s, h, v = math.cos(x), math.sin(x), math.cos(y), math.sin(y)
    # 屏幕向右、向下、朝向观察者。人物右手位于模型的 -X 一侧。
    return np.array([[c, 0, -s], [-s*v, -h, -c*v], [-s*h, v, -c*h]])


def framing(frames, axes, fps):
    extents = []
    for points in frames:
        active = np.ptp(points, axis=1).max(axis=1) > 0.025
        p = points[active].reshape(-1, 3) @ axes[:2].T
        lo, hi = p.min(axis=0), p.max(axis=0)
        lo = np.minimum(lo, [-12, -33])
        hi = np.maximum(hi, [12, 1.5])
        extents.append([*lo, *hi])
    # 为下一次出剑或腾跃提前留足画面空间，平滑跟随动作中心。
    bounds = np.array(extents)
    center = (bounds[:, :2] + bounds[:, 2:]) * 0.5
    radius = max(1, round(fps*0.32))
    kernel = np.hanning(2*radius+3)[1:-1]
    kernel /= kernel.sum()

    def smooth(x):
        return np.convolve(np.pad(x, radius, mode='edge'), kernel, 'valid')

    center = np.column_stack([smooth(c) for c in center.T])
    half = np.maximum(center-bounds[:, :2], bounds[:, 2:]-center).max(axis=1)
    widths = 2 * np.maximum(half, 18.5) / 0.86
    wide = [widths[max(0, i-radius):i+radius+1].max() for i in range(len(widths))]
    return zip(center, smooth(wide))


def backdrop(n):
    y, x = np.ogrid[0:n, 0:n]
    glow = np.exp(-((x/n-0.48)**2*4 + (y/n-0.42)**2*4.5))
    tone = 19*glow - 8*(y/n)
    return Image.fromarray(np.clip(tone[:, :, None]+[224, 231, 239], 0, 255).astype('uint8'))


def stage(bg, points, axes, center, width):
    n = bg.width
    dim = n // 3
    result = bg
    # 一层软投影、一层贴地接触影。跳起时接触影自然消失。
    for contact in (False, True):
        mask = Image.new('L', (dim, dim))
        brush = ImageDraw.Draw(mask)
        flat = points.copy()
        if not contact:
            flat[:, :, 0] += 0.44 * points[:, :, 1]
            flat[:, :, 2] += 0.53 * points[:, :, 1]
        flat[:, :, 1] = 0
        pixels = ((flat @ axes[:2].T-center) * (dim/width) + dim/2).astype(int)
        for cube, world in zip(pixels, points):
            if np.ptp(world, axis=0).max() < 0.025:
                continue
            height = max(0, world[:, 1].min())
            if contact:
                if height >= 5:
                    continue
                brush.ellipse((*cube.min(axis=0).tolist(), *cube.max(axis=0).tolist()),
                              fill=int(104*(1-height/5)))
            else:
                for a, b, c in FACES.values():
                    brush.polygon([tuple(cube[i]) for i in (a, b, a ^ b ^ c, c)], fill=42)
        mask = mask.filter(ImageFilter.GaussianBlur(float((0.72 if contact else 2.25)*dim/width)))
        result = Image.composite(Image.new('RGB', bg.size, (41, 57, 83)), result, mask.resize(bg.size))
    return np.array(result)


def draw(rig, points, axes, framing, bg, size):
    center, width = framing
    n = bg.width
    rgb = stage(bg, points, axes, center, width)
    depths = np.full((n, n), -np.inf, dtype=np.float32)
    projection = points @ axes.T
    projection[:, :, :2] = (projection[:, :, :2] - center) * (n/width) + n/2
    for index, (a, b, c), (u, v, w, h) in rig.faces:
        quad = projection[index]
        tl = quad[a]
        dx, dy = quad[b] - tl, quad[c] - tl
        det = dx[0]*dy[1]-dx[1]*dy[0]
        if det < 0.05:
            continue
        x0, y0 = np.maximum(0, np.floor(tl[:2]+dx[:2].clip(max=0)+dy[:2].clip(max=0))).astype(int)
        x1, y1 = np.minimum(n, np.ceil(tl[:2]+dx[:2].clip(min=0)+dy[:2].clip(min=0))).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        px = np.arange(x0, x1, dtype=np.float32) + (0.5-tl[0])
        py = np.arange(y0, y1, dtype=np.float32)[:, None] + (0.5-tl[1])
        s = (px*dy[1] - py*dy[0])/det
        t = (py*dx[0] - px*dx[1])/det
        z = tl[2] + s*dx[2] + t*dy[2]
        inside = ((s >= 0) & (s <= 1) & (t >= 0) & (t <= 1) & (z > depths[y0:y1, x0:x1]))
        j, i = np.nonzero(inside)
        tx = (u+s[j, i]*w).astype(int).clip(0, rig.skin.shape[1]-1)
        ty = (v+t[j, i]*h).astype(int).clip(0, rig.skin.shape[0]-1)
        colors = rig.skin[ty, tx]
        solid = colors[:, 3] > 63
        if not solid.any():
            continue
        j, i = j[solid], i[solid]
        normal = np.cross(dx * [width/n, width/n, 1], dy * [width/n, width/n, 1])
        normal /= np.linalg.norm(normal)
        key = max(0., normal @ [-0.45, -0.62, 0.64])
        rim = max(0., normal @ [0.8, -0.52, -0.3])
        tint = [0.72, 0.75, 0.81] + np.array([0.41, 0.36, 0.29])*key
        pixels = colors[solid, :3]*tint + np.array([12, 16, 21])*rim
        rgb[y0+j, x0+i] = pixels.clip(0, 255).astype('uint8')
        depths[y0+j, x0+i] = z[j, i]
    return Image.fromarray(rgb).resize((size, size), Image.Resampling.LANCZOS)


def encode(path, frames, args):
    executable = shutil.which('ffmpeg')
    if executable is None:
        import imageio_ffmpeg
        executable = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [executable, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{args.size}x{args.size}', '-r', str(args.fps), '-i', 'pipe:0', '-an']
    if path.suffix.lower() == '.gif':
        cmd += ['-filter_complex', 'split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none', '-loop', '0']
    else:
        cmd += ['-c:v', 'libx264', '-threads', '3', '-preset', 'fast', '-crf', '16',
                '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
    with subprocess.Popen(cmd+[str(path)], stdin=subprocess.PIPE,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as proc:
        for frame in frames:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('视频编码失败')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shiny', action='store_true', help='预览闪光形态')
    parser.add_argument('--clips', nargs='+', default=CLIPS, help='按顺序给出动作名或 动作名:秒数')
    parser.add_argument('--frame', nargs=2, metavar=('动作', '秒'), help='只输出指定时刻的 PNG')
    parser.add_argument('--yaw', type=float, default=-33)
    parser.add_argument('--pitch', type=float, default=9)
    parser.add_argument('--fps', type=int, default=30)
    parser.add_argument('--size', type=int, default=720)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.size < 64 or args.size % 2 or args.fps < 1:
        parser.error('尺寸须为不小于 64 的偶数，帧率须为正数')
    version = json.loads((ROOT / 'src/fabric.mod.json').read_text(encoding='utf8'))['version']
    filename = f'huangplus-{args.frame[0]}.png' if args.frame else f'huangplus-{version}-preview.mp4'
    if args.shiny:
        filename = filename.replace('huangplus-', 'huangplus-shiny-', 1)
    path = args.out or ROOT / 'build' / filename
    path.parent.mkdir(exist_ok=True, parents=True)
    rig = Rig(shiny=args.shiny)
    axes = camera(args.yaw, args.pitch)
    frames = list(rig.frames(args))
    view = framing(frames, axes, args.fps)
    bg = backdrop(round(args.size*1.4))
    rendered = (draw(rig, points, axes, crop, bg, args.size) for points, crop in zip(frames, view))
    if args.frame:
        next(rendered).save(path)
    else:
        encode(path, rendered, args)
    print(path)


if __name__ == '__main__':
    main()
