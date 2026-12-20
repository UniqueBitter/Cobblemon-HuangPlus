"""将四段录音转换为适合 Minecraft 位置音效的单声道 Vorbis。"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

# 旧录音仅供单独导出，避免再次打包时覆盖当前剑系音效。
DEST = Path(__file__).resolve().parents[1] / 'build/legacy-voices'
FILES = {'上场': 'send_out', '下场': 'recall', '死亡': 'faint', '战斗': 'attack'}
MONO = 'pan=mono|c0=0.5*c0+0.5*c1'
TARGET = -18.0
LIMIT = -1.5


def encoder():
    path = shutil.which('ffmpeg')
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(path, filters, output, track=0):
    args = [FFMPEG, '-nostdin', '-hide_banner', '-nostats', '-y', '-i', str(path),
            '-map', f'0:a:{track}', '-vn', '-map_metadata', '-1', '-af', filters, *output]
    proc = subprocess.run(args, capture_output=True, encoding='utf8', errors='replace')
    if proc.returncode:
        raise RuntimeError(proc.stderr)
    return proc.stderr


def measure(path, stereo=False):
    filt = 'loudnorm=I=-18:TP=-1.5:LRA=7:print_format=json'
    log = run(path, (MONO + ',' if stereo else '') + filt, ['-f', 'null', '-'])
    result = json.loads(log[log.rfind('{'):log.rfind('}')+1])
    return float(result['input_i']), float(result['input_tp'])


def encode(src, dest):
    # 对整段施加恒定增益，保留原始气口、停顿、音高和时长。
    loudness, peak = measure(src, stereo=True)
    gain = min(TARGET-loudness, LIMIT-peak)
    for _ in range(3):
        run(src, f'{MONO},volume={gain:.3f}dB',
            ['-ar','48000','-ac','1','-c:a','libvorbis','-q:a','6',str(dest)])
        final, tp = measure(dest)
        if abs(TARGET-final) <= .2 and tp <= LIMIT:
            print(f'{src.name} -> {dest.name}  {final:.2f} LUFS  {tp:.2f} dBTP')
            return
        gain += min(TARGET-final, LIMIT-tp-.1)
    raise ValueError(f'{src.name} 转码后响度或峰值超出范围')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    args = ap.parse_args()
    FFMPEG = encoder()
    DEST.mkdir(parents=True, exist_ok=True)
    for label, event in FILES.items():
        encode(args.folder / (label+'.mp4'), DEST / (event+'.ogg'))
    # 本体会周期性请求 ambient。保留一小段原文件的空轨，避免待机时重复喊上场。
    run(args.folder / '上场.mp4', 'atrim=duration=0.1,volume=0',
        ['-ar','48000','-ac','1','-c:a','libvorbis',str(DEST/'idle.ogg')],track=2)
