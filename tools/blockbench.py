"""将项目内的模型、贴图、动作另存为 Blockbench 5 的可编辑工程。"""
import base64
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/assets/cobblemon'
MODEL = ASSETS / 'bedrock/pokemon/models/2001_huangplus/huangplus.geo.json'
ANIMATION = ASSETS / 'bedrock/pokemon/animations/2001_huangplus/huangplus.animation.json'
ATLAS = ASSETS / 'textures/pokemon/2001_huangplus/huangplus_atlas.png'
VERSION = json.loads((ROOT / 'src/fabric.mod.json').read_text(encoding='utf8'))['version']
OUTPUT = ROOT / 'build' / f'Huang_Plus-{VERSION}.bbmodel'
ZERO = (0, 0, 0)


def uid(*parts):
    return str(uuid5(NAMESPACE_URL, 'cobblemon:huangplus/' + '/'.join(map(str, parts))))


# Blockbench 5 原生工程把位置和枢轴的 X 反向，旋转角的 X、Y 反向。
def position(v):
    return [-v[0], v[1], v[2]]


def rotation(v):
    return [-v[0], -v[1], v[2]]


def faces(size, offset, mirror):
    w, h, d = size
    u, v = offset
    rectangles = {
        'north': [u+d, v+d, u+d+w, v+d+h],
        'east': [u, v+d, u+d, v+d+h],
        'south': [u+2*d+w, v+d, u+2*d+2*w, v+d+h],
        'west': [u+d+w, v+d, u+2*d+w, v+d+h],
        'up': [u+d+w, v+d, u+d, v],
        'down': [u+d+2*w, v, u+d+w, v+d],
    }
    if mirror:
        for rect in rectangles.values():
            rect[0], rect[2] = rect[2], rect[0]
        rectangles['east'], rectangles['west'] = rectangles['west'], rectangles['east']
    return {side: {'uv': rect, 'texture': 0} for side, rect in rectangles.items()}


def cube(bone, data, index, color):
    x, y, z = data['origin']
    w, h, d = data['size']
    mirror = data.get('mirror', bone.get('mirror', False))
    name = bone['name']
    return {
        'type': 'cube', 'uuid': uid('cube', name, index), 'color': color,
        'name': data.get('name', f'{name}_{index+1}'),
        'from': [round(-x-w, 8), y, z], 'to': [-x, round(y+h, 8), round(z+d, 8)],
        'origin': position(data.get('pivot', bone['pivot'])),
        'rotation': rotation(data.get('rotation', ZERO)),
        'inflate': data.get('inflate', bone.get('inflate', 0)),
        'box_uv': True, 'autouv': 0, 'mirror_uv': mirror, 'uv_offset': data['uv'],
        'faces': faces(data['size'], data['uv'], mirror),
    }


def geometry(bones):
    elements, groups, roots = [], [], []
    nodes = {b['name']: {'uuid': uid('bone', b['name']), 'children': [],
                          'isOpen': b['name'] in ('huangplus', 'body')} for b in bones}
    if len(nodes) != len(bones):
        raise ValueError('骨骼名称重复')
    for index, bone in enumerate(bones):
        color = index % 8
        name = bone['name']
        node = nodes[name]
        groups.append({
            'name': name, 'uuid': node['uuid'], 'origin': position(bone['pivot']),
            'rotation': rotation(bone.get('rotation', ZERO)), 'color': color,
            'visibility': True, 'export': True, 'isOpen': node['isOpen'],
            'mirror_uv': bone.get('mirror', False), 'autouv': 0,
        })
        if 'parent' in bone:
            nodes[bone['parent']]['children'].append(node)
        else:
            roots.append(node)
        for i, data in enumerate(bone.get('cubes', [])):
            item = cube(bone, data, i, color)
            elements.append(item)
            node['children'].append(item['uuid'])
        for key, loc in bone.get('locators', {}).items():
            if isinstance(loc, list):
                loc = {'offset': loc}
            locator = {
                'type': 'locator', 'uuid': uid('locator', name, key), 'name': key,
                'position': position(loc['offset']), 'rotation': rotation(loc.get('rotation', ZERO)),
                'ignore_inherited_scale': loc.get('ignore_inherited_scale', False),
            }
            elements.append(locator)
            node['children'].append(locator['uuid'])
    return {'elements': elements, 'groups': groups, 'outliner': roots}


def animation(name, clip, bone_ids):
    tracks = {}
    for part, channels in clip.get('bones', {}).items():
        frames = []
        for channel, data in channels.items():
            if channel not in ('rotation', 'position', 'scale'):
                raise ValueError(f'不支持的骨骼通道 {name}/{part}/{channel}')
            keys = data.items() if isinstance(data, dict) else [(0, data)]
            for t, vec in keys:
                if channel == 'rotation':
                    vec = rotation(vec)
                elif channel == 'position':
                    vec = position(vec)
                elif isinstance(vec, (float, int)):
                    vec = [vec] * 3
                frame = {
                    'uuid': uid(name, part, channel, t), 'channel': channel, 'time': float(t),
                    'interpolation': 'linear',
                    'data_points': [dict(zip('xyz', (str(v) if v else '0' for v in vec)))],
                }
                if channel == 'scale':
                    frame['uniform'] = len(set(vec)) == 1
                frames.append(frame)
        tracks[bone_ids[part]] = {'name': part, 'type': 'bone', 'keyframes': frames}
    # 保留事件名和时间点，声音文件仍由本体提供。
    if clip.get('sound_effects'):
        tracks['effects'] = {'name': 'Effects', 'type': 'effect', 'keyframes': [
            {'uuid': uid(name, 'sound', t), 'channel': 'sound', 'time': float(t),
             'data_points': event if isinstance(event, list) else [event]}
            for t, event in clip['sound_effects'].items()
        ]}
    loop = clip.get('loop', False)
    return {
        'uuid': uid('animation', name), 'name': name,
        'loop': 'hold' if loop == 'hold_on_last_frame' else 'loop' if loop else 'once',
        'length': clip['animation_length'], 'snapping': 100,
        'override': clip.get('override_previous_animation', False), 'animators': tracks,
    }


def main():
    model = json.loads(MODEL.read_text(encoding='utf8'))['minecraft:geometry'][0]
    clips = json.loads(ANIMATION.read_text(encoding='utf8'))['animations']
    desc = model['description']
    width, height = desc['texture_width'], desc['texture_height']
    layout = geometry(model['bones'])
    bone_ids = {b['name']: b['uuid'] for b in layout['groups']}
    project = {
        'meta': {'format_version': '5.0', 'model_format': 'bedrock', 'box_uv': True},
        'name': 'Huang_Plus', 'model_identifier': desc['identifier'].removeprefix('geometry.'),
        'bedrock_animation_mode': 'entity',
        'visible_box': [desc['visible_bounds_width'], desc['visible_bounds_height'],
                        desc['visible_bounds_offset'][1]],
        'resolution': {'width': width, 'height': height}, **layout,
        'textures': [{
            'name': ATLAS.name, 'id': '0', 'uuid': uid('texture', ATLAS.name),
            'width': width, 'height': height, 'uv_width': width, 'uv_height': height,
            'internal': True, 'visible': True, 'saved': True,
            'source': 'data:image/png;base64,' + base64.b64encode(ATLAS.read_bytes()).decode('ascii'),
        }],
        'animations': [animation(k, v, bone_ids) for k, v in clips.items()],
    }
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(project, ensure_ascii=False, separators=(',', ':'), allow_nan=False),
                      encoding='utf8')
    print(f'{OUTPUT}  {len(bone_ids)} 个骨骼，{len(clips)} 个动作')


if __name__ == '__main__':
    main()
