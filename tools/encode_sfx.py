"""从试听时使用的 WAV 导出 48 kHz 单声道游戏音效。"""
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WAV = ROOT / 'build/sfx-preview'
DEST = ROOT / 'src/assets/cobblemon/sounds/pokemon/huangplus'
SAMPLES = {'quick':'01-quick', 'edge':'02-edge', 'cleave':'03-cleave',
           'send_out':'04-draw', 'recall':'05-sheathe', 'faint':'06-faint',
           'slam':'07-slam', 'charge':'08-charge'}

def main():
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    DEST.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as folder:
        for name in (*SAMPLES, 'idle'):
            source = (['-i',str(WAV/(SAMPLES[name]+'.wav'))] if name != 'idle' else
                      ['-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','0.12'])
            subprocess.run([ffmpeg,'-nostdin','-loglevel','error',*source,'-map_metadata','-1',
                            '-ar','48000','-ac','1','-c:a','libvorbis','-q:a','6',
                            str(Path(folder)/(name+'.ogg'))],check=True)
        for ogg in Path(folder).glob('*.ogg'):
            ogg.replace(DEST/ogg.name)
        # 1.2.x 的战斗人声已由三种独立的随机挥剑声替代。
        (DEST/'attack.ogg').unlink(missing_ok=True)

if __name__ == '__main__':
    main()
