"""离线打包物种、通用配置和客户端音效，可选用本地玩家皮肤。"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from struct import unpack
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'src'
BEDROCK = 'assets/cobblemon/bedrock/pokemon'
RESOLVER = f'{BEDROCK}/resolvers/2001_huangplus/0_huangplus_base.json'
MODEL = f'{BEDROCK}/models/2001_huangplus/huangplus.geo.json'
INSTANCE = Path(r'D:\MC\snow\.minecraft\versions\宝可梦：畴锋')


def mod_classes(instance):
    # 直接使用实例已有的 intermediary 和 Fabric API，避免重新下载或启动游戏。
    libs = instance.parent.parent / 'libraries'
    loader = json.loads((instance / (instance.name+'.json')).read_text(encoding='utf-8-sig'))
    deps = [i['name'].split(':') for i in loader['libraries']]
    version = next(dep[2] for dep in deps if dep[:2] == ['net.fabricmc','fabric-loader'])
    cp = [
        instance / '.fabric' / 'remappedJars' / f'minecraft-1.21.1-{version}' / 'client-intermediary.jar',
        instance / 'mods' / 'Cobblemon-fabric-1.8.3+1.21.1.jar',
        libs / 'net' / 'fabricmc' / 'fabric-loader' / version / f'fabric-loader-{version}.jar',
        instance / '.fabric' / 'processedMods' / '*',
    ]
    for group, name, ver, *_ in deps:
        jar = libs.joinpath(*group.split('.'), name, ver, f'{name}-{ver}.jar')
        if jar.is_file():
            cp.append(jar)
    local = Path(r'C:\Program Files\Eclipse Adoptium\jdk-21.0.11.10-hotspot\bin\javac.exe')
    javac = os.environ.get('JAVAC') or (str(local) if local.exists() else shutil.which('javac'))
    if not javac:
        raise RuntimeError('请使用 JDK 21，或指定 JAVAC 环境变量')
    with tempfile.TemporaryDirectory(prefix='huangplus-classes-') as d:
        subprocess.run([javac, '-proc:none', '--release', '21', '-encoding', 'UTF-8',
                        '-cp', os.pathsep.join(map(str, cp)), '-d', d,
                        *sorted(f for side in ('common','client')
                                for f in (ROOT / side).rglob('*.java'))], check=True)
        return {f.relative_to(d).as_posix():f.read_bytes() for f in Path(d).rglob('*.class')}


def mojang_skin(name):
    """按公开玩家名取得 Mojang 当前皮肤和模型，不需要登录凭证。"""
    if not re.fullmatch(r'[A-Za-z0-9_]{1,16}', name):
        raise ValueError('请输入有效的 Java 版玩家 ID')
    def fetch(url):
        for attempt in range(3):
            try:
                with urlopen(url, timeout=12) as response:
                    return response.read(2 * 1024 * 1024)
            except OSError:
                if attempt == 2:
                    raise
    account = json.loads(fetch('https://api.mojang.com/users/profiles/minecraft/' + name))
    uid = account['id']
    if not re.fullmatch('[0-9a-f]{32}', uid) or account['name'].lower() != name.lower():
        raise ValueError('账号信息不匹配')
    profile = json.loads(fetch('https://sessionserver.mojang.com/session/minecraft/profile/' + uid + '?unsigned=false'))
    textures = next(p['value'] for p in profile['properties'] if p['name'] == 'textures')
    data = json.loads(base64.b64decode(textures))
    if data['profileId'] != uid or data['profileName'].lower() != name.lower():
        raise ValueError('皮肤不属于该账号')
    info = data['textures']['SKIN']
    url = info['url'].replace('http://', 'https://', 1)
    if not re.fullmatch(r'https://textures[.]minecraft[.]net/texture/[0-9a-f]{1,64}', url):
        raise ValueError('贴图地址不属于 Minecraft 官方服务器')
    skin = fetch(url)
    if hashlib.sha256(skin).hexdigest() != url.split('/')[-1].zfill(64):
        raise ValueError('皮肤文件校验失败')
    return skin, info.get('metadata', {}).get('model') == 'slim'


def player_skin(files, skin, slim):
    if (not skin.startswith(bytes.fromhex('89504e470d0a1a0a')) or
            len(skin) < 24 or unpack('>II', skin[16:24]) != (64, 64)):
        raise ValueError('玩家皮肤应为 64×64 的 PNG 文件')
    resolver = json.loads(files[RESOLVER])
    if resolver['variations'][0]['model'] != 'cobblemon:huangplus.geo':
        raise ValueError('已配置自定义模型，请直接用 python build.py 打包')
    from arsenal import make_atlas
    from rig import model
    folder = 'assets/cobblemon/textures/pokemon/2001_huangplus/'
    files[folder + 'huangplus.png'] = skin
    files[folder + 'huangplus_atlas.png'] = make_atlas(skin, slim)
    files[MODEL] = json.dumps(model(slim), separators=(',', ':')).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instance',type=Path,default=INSTANCE,help='用于离线编译的游戏实例')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--skin', type=Path, help='可选的 64×64 玩家皮肤 PNG')
    source.add_argument('--player', help='在线读取正版玩家皮肤并自动匹配手臂款式')
    parser.add_argument('--slim', action='store_true', help='使用细手臂玩家模型')
    args = parser.parse_args()
    if args.slim and not args.skin:
        parser.error('--slim 需要与 --skin 一起使用')
    files = {f.relative_to(SRC).as_posix(): f.read_bytes()
             for f in SRC.rglob('*') if f.is_file() and f.suffix in {'.json', '.png', '.ogg', '.mcmeta'}}
    files.update(mod_classes(args.instance))
    if args.player:
        player_skin(files, *mojang_skin(args.player))
    elif args.skin:
        player_skin(files, args.skin.read_bytes(), args.slim)
    for key, data in files.items():
        if key.endswith('.json'):
            json.loads(data)
    version = json.loads(files['fabric.mod.json'])['version']
    target = ROOT / 'build' / f'huangplus-{version}+1.21.1.jar'
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target.with_suffix('.tmp'), 'w', ZIP_DEFLATED) as jar:
        for key in sorted(files):
            jar.writestr(key, files[key])
    target.with_suffix('.tmp').replace(target)
    print(target)


if __name__ == '__main__':
    main()
