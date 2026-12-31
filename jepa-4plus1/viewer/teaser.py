"""Short README excerpt, sampled from the same development recording as the MP4."""
from compose import scene,W,HEIGHT,ROOT,FPS
from subprocess import Popen,PIPE

# Keep the original timing using the nearest rendered frame at 10 fps.
def main():
    output=ROOT/'media/recovery.gif'
    output.parent.mkdir(exist_ok=True)
    vf=('scale=672:-1:flags=lanczos,split[a][b];'
        '[a]palettegen=max_colors=192:stats_mode=full[p];'
        '[b][p]paletteuse=dither=none:diff_mode=rectangle')
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s',f'{W}x{HEIGHT}','-r','10','-i','-','-filter_complex_threads','2',
         '-filter_complex',vf,'-an','-loop','0',str(output)]
    with Popen(cmd,stdin=PIPE) as child:
        try:
            for frame in range(122):
                i=round(frame*FPS/10)
                child.stdin.write(scene(i).tobytes())
        finally:
            child.stdin.close()
    if child.returncode:
        raise SystemExit(child.returncode)
    print('README animation',output.stat().st_size,'bytes')


if __name__=='__main__':
    main()
