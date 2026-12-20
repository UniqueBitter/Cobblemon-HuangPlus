"""离线盒体检查。运行 python -B tools/check_pose.py，可选 --fps 60 或 --clips draw slash。"""
import argparse
import itertools

import numpy as np

from preview import Rig


def sat(a, b):
    """求每对定向盒沿 15 条分离轴的最小推出距离，分离或隐藏时返回 0。"""
    def edges(points):
        return (points[:, [1, 2, 4]] - points[:, :1]) * 0.5

    ea, eb = edges(a), edges(b)
    active = np.linalg.norm(np.concatenate((ea, eb), axis=1), axis=-1).min(axis=1) > .01
    # 盒体各自三个面法线和两盒之间九对棱的叉乘，略去平行棱。
    normals = [np.cross(e, np.roll(e, 1, axis=1)) for e in (ea, eb)]
    crosses = np.cross(ea[:, :, None, :], eb[:, None, :, :]).reshape(-1, 9, 3)
    axes = np.concatenate([*normals, crosses], axis=1)
    lengths = np.linalg.norm(axes, axis=-1)
    axes /= np.maximum(lengths[..., None], 1e-10)
    radii = sum(np.abs(axes @ e.transpose(0, 2, 1)).sum(axis=2) for e in (ea, eb))
    gap = np.abs(np.einsum('pij,pj->pi', axes, a.mean(axis=1) - b.mean(axis=1)))
    overlap = np.where(lengths < 1e-9, np.inf, radii - gap)
    return np.where(active, np.maximum(0., overlap.min(axis=1)), 0.)


def pairs(rig):
    # 不计半透明衣层、特效、关节相邻面、持剑手与握柄或拔剑时的抓握点。
    parts = {}
    count = {}
    for idx, owner in enumerate(rig.owners):
        name = rig.bones[owner - 1][0]
        n = count.get(name, 0)
        count[name] = n + 1
        if name.startswith(('spark', 'shard')):
            continue
        if name in ('edge', 'sword', 'sheathed', 'scabbard'):
            parts[f'{name}{n}'] = idx
        elif not n:
            parts[name] = idx
    arms = ['arm_r', 'fore_r', 'arm_l', 'fore_l']
    body = ['torso', 'head', *arms, 'leg_r', 'leg_l', 'shin_r', 'shin_l']
    for part in parts:
        if part.startswith(('edge', 'sword', 'sheathed', 'scabbard')):
            for other in body:
                if part.startswith(('sword', 'sheathed')) and other == 'fore_r':
                    if part.startswith('sheathed') or part == 'sword0':
                        continue
                yield parts[part], parts[other], part + '/' + other
    for a, b in itertools.chain(itertools.product(arms, ['head', 'torso']),
                                 itertools.product(arms[:2], arms[2:])):
        yield parts[a], parts[b], a + '/' + b


def inspect(rig, name, clip, fps, limit):
    left, right, labels = zip(*pairs(rig))
    feet = [next(i for i, owner in enumerate(rig.owners)
                 if rig.bones[owner - 1][0] == bone) for bone in ('shin_l', 'shin_r')]
    stop = clip['animation_length']
    times = {round(t, 6) for t in np.arange(0, stop, 1 / fps)}
    times.update(float(t) for channels in clip['bones'].values()
                 for value in channels.values() if isinstance(value, dict) for t in value)
    times = np.array(sorted(times | {stop}))
    values = []
    for t in times:
        pts = rig.animate(clip, t)
        y = pts[feet, :, 1].min()
        # 睡姿与跪倒不要求脚底接地，腾跃的空中段允许离地。
        air = name in ('sleep', 'faint', 'carry_jump', 'carry_run') or (name == 'slam' and .43 < t < 1.17)
        values.append(np.r_[sat(pts[list(left)], pts[list(right)]), -y, 0 if air else y])
    for label, depths in zip((*labels, '脚穿地', '双脚离地'), np.array(values).T):
        ids = np.flatnonzero(depths >= limit)
        if not len(ids):
            continue
        for run in np.split(ids, 1 + np.flatnonzero(np.diff(ids) > 1)):
            peak = run[np.argmax(depths[run])]
            yield depths[peak], name, label, times[run[0]], times[run[-1]], times[peak]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fps', type=int, default=40)
    parser.add_argument('--limit', type=float, default=.5, help='最小报告深度，单位为模型像素')
    parser.add_argument('--clips', nargs='+')
    args = parser.parse_args()
    if args.fps <= 0 or args.limit <= 0:
        parser.error('采样率和阈值须为正数')
    rig = Rig()
    results = []
    for key, clip in rig.animations.items():
        name = key.split('.')[-1]
        if args.clips and name not in args.clips:
            continue
        issues = list(inspect(rig, name, clip, args.fps, args.limit))
        if not issues:
            print(name, '无超阈值项')
        results.extend(issues)
    print('深度(px)  动作           部件对                      时段(s)         峰值时刻(s)')
    for depth, name, label, start, end, peak in sorted(results, reverse=True):
        print(f'{depth:6.2f}    {name:14} {label:26} {start:.3f}–{end:.3f}     {peak:.3f}')


if __name__ == '__main__':
    main()
