"""Encode Godot viewport captures at the sampled 20 fps. Run using system Python."""
import subprocess
from pathlib import Path

d = Path('godot/frames/gd40')
font = r"fontfile='C\:/Windows/Fonts/segoeui.ttf'"
bold = r"fontfile='C\:/Windows/Fonts/seguisb.ttf'"
ink = '0x19222c'
cream = '0xf7f4ed'
mint = '0x9de3c7'

def caption(label,x,y,size=29,color=cream,heavy=False,enable=""):
    return f"drawtext={bold if heavy else font}:text='{label}':fontsize={size}:fontcolor={color}:x={x}:y={y}"+enable

def lower(labels,centers):
    return [caption(title,f'{x}-text_w/2',1019,27) for title,x in zip(labels,centers)]

def title(main):
    filters=[caption('STITCH   /   GODOT 4.5',48,25,27,mint,True), caption(main,'960-text_w/2',24,29,cream,True)]
    for action,start,end in [('WALK',0,32),('RUN',33,85),('FORWARD BOW',86,117),('TORSO TURN',118,157)]:
        filters.append(caption(action,'1872-text_w',25,27,mint,True,f":enable='between(n,{start},{end})'"))
    return filters

inputs=[]
filters=[]
outputs=[]
angles=['FRONT','SIDE','BACK']
names=['HOODIE','ZIP JACKET','TEE + CARGO TROUSERS','SLEEVED DRESS']
for i in range(3):
    assert all((d / f'frame{i}_{f:03d}.png').exists() for f in range(17,175))
    inputs+=['-framerate','20','-start_number','17','-i',str(d/f'frame{i}_%03d.png')]
    filters.append(f'[{i}:v]setsar=1,split=5[main{i}]'+''.join(f'[g{i}{j}]' for j in range(4)))
    layout=['crop=1920:920:0:80',f'pad=1920:1080:0:80:color={ink}']
    layout+=title(angles[i])+lower(names,[260,726,1194,1660])+['format=yuv420p']
    filters.append(f'[main{i}]'+','.join(layout)+f'[clip{i}]')
for j,name in enumerate(names):
    for i in range(3):
        if i==1:
            x=[10,482,948,1420][j]
            crop=f'crop=468:764:{x}:158,scale=564:920:flags=lanczos,setsar=1'
        else:
            crop=f'crop=456:920:{36+464*j}:80'
        filters.append(f'[g{i}{j}]'+crop+f'[s{i}{j}]')
    layout=['hstack=3',f'pad=1920:1080:222:80:color={ink}']+title(name)+lower(angles,[450,960,1470])+['format=yuv420p']
    filters.append(''.join(f'[s{i}{j}]' for i in range(3))+','.join(layout)+f'[clip{j+3}]')
for i in range(7):
    outputs+=['-map',f'[clip{i}]','-threads','2','-c:v','libx264','-crf','16','-preset','veryfast','-an',str(d/f'clip{i}.mp4')]

def encode(options):
    subprocess.run(['ffmpeg','-y','-loglevel','error',*options],check=True)
encode(inputs+['-filter_complex_threads','4','-filter_complex',';'.join(filters)]+outputs)
(d/'edit.txt').write_text(''.join(f"file 'clip{i}.mp4'\n" for i in range(7)))
encode(['-f','concat','-safe','0','-i',str(d/'edit.txt'),'-c','copy','-movflags','+faststart','Game40.mp4'])
stack=';'.join(f'[{i}:v]fps=10,crop=1920:920:0:80,scale=720:346:flags=lanczos,setsar=1[a{i}]' for i in range(3))
stack+=';[a0][a1][a2]vstack=3,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4'
encode(inputs+['-filter_complex',stack,'-loop','0','Game40.gif'])
for name in ['Game40.mp4','Game40.gif']:
    subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height,duration,nb_frames',name],check=True)

