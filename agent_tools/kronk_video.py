"""Encode Blender frames from kronk_motion.py with the project's imageio FFmpeg."""
from pathlib import Path
import subprocess
import imageio_ffmpeg

directory = Path(__file__).resolve().parent/'output/kronk_motion'
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
titles = ['Walk','Attack','Defend']
fonts = Path('C:/Windows/Fonts')


def encode(name,inputs,filters,duration):
    dest = directory/(name+'.mp4')
    subprocess.run([ffmpeg,'-loglevel','error','-y',*inputs,*filters,
                    '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p',
                    '-an','-movflags','+faststart',str(dest)],cwd=fonts,check=True)
    total,seconds = imageio_ffmpeg.count_frames_and_secs(str(dest))
    assert total == duration*24 and abs(seconds-duration)<.02,(name,total,seconds)
    print(name,total,seconds)


def pictures(index):
    return ['-framerate','24','-start_number',str(index*72+1),'-i',str(directory/'f_%04d.png')]


def label(title,x=22):
    return ("drawtext=fontfile=segoeuib.ttf:fontsize=23:fontcolor=white:"
            f"text='{title}':box=1:boxborderw=10:boxcolor=0x172327@0.83:x={x}:y=22")


if __name__ == '__main__':
    for i,title in enumerate(titles):
        encode('Kronk_'+title,pictures(i),['-frames:v','72','-vf','hqdn3d=4:3:3:2'],3)
    clips = sum((['-i',str(directory/f'Kronk_{title}.mp4')] for title in titles),[])
    for stacked,tag,duration in [(False,'Motion',9),(True,'Lineup',3)]:
        graph = []
        for i,title in enumerate(titles):
            scale = 'scale=630:540:flags=lanczos,' if stacked else ''
            graph.append(f'[{i}:v]{scale}{label(title)}[v{i}]')
        graph.append('[v0][v1][v2]'+('hstack=inputs=3' if stacked else 'concat=n=3:v=1:a=0'))
        encode('Kronk_'+tag,clips,['-filter_complex',';'.join(graph)],duration)

