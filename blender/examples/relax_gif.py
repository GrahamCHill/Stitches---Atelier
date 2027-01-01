# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemble the audited Workbench panels with Pillow and FFmpeg."""
import csv,sys
from pathlib import Path
from subprocess import run
from PIL import Image,ImageDraw,ImageFont

repo=Path(__file__).resolve().parents[2]
transition='--transition' in sys.argv
folder=repo/'frames'/('transition' if transition else 'relax')
region='garment' if transition else 'shoulder'
names=['BEFORE    4.6.0','AFTER    4.6.1'] if transition else ['BEFORE','RELAXED']
rows=[list(csv.DictReader(open(folder/key/'audit.csv'))) for key in ('before','after')]
def font(size):
    for name in ['segoeuib.ttf','DejaVuSans-Bold.ttf','Arial Bold.ttf']:
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default(size)
for f in range(18,104):
    image=Image.open(folder/f'compare{f:03}.png').convert('RGB')
    canvas=Image.new('RGB',(1170,902),'#112031')
    draw=ImageDraw.Draw(canvas)
    def text(x,y,s,size=18,c='#f6f6ef'):
        draw.text((x,y),s,font=font(size),fill=c,anchor='lm')
    text(24,32,'STITCHES    /    ATELIER',17,'#f4b767')
    text(410,32,'FRONT')
    text(737,32,'SIDE')
    text(1039,32,'BACK')
    for col,center in enumerate([220,630,1040]):
        canvas.paste(image.crop((center-153,0,center+153,774)),(252+306*col,64))
    draw.line((0,450,1169,450),fill='#334354',width=2)
    for i,label in enumerate(names):
        y=64+387*i
        row=rows[i][f-1]
        assert int(row['frame'])==f
        color=['#ffad87','#69e0c6'][i]
        text(24,y+74,label,26,color)
        text(24,y+131,f'Peak {region} stretch',16)
        text(21,y+182,f"{float(row[region+'_peak_pct']):.1f}%",43,color)
        text(24,y+260,f'{region.title()}  /  95th percentile',15,'#c1cdd9')
        text(24,y+299,f"{float(row[region+'_p95_pct']):.1f}%",24)
    action='WALK' if f<=50 else ('TRANSITION' if f<65 else 'RUN')
    text(24,869,f'{action}    /    {f:03}',18)
    text(286,869,'EDGE STRETCH',15,'#c1cdd9')
    for i,(color,label) in enumerate([('#1447fa','−50%'),('#0a9180','0%'),('#ff9e0f','+25%'),('#f5120e','+50% or more')]):
        x=495+i*158
        draw.rounded_rectangle((x,859,x+21,880),radius=4,fill=color)
        text(x+30,869,label,17)
    if transition and 51<=f<65:
        text(24,52,'Quarter speed',13,'#69e0c6')
    canvas.save(folder/f'card{f:03}.png')
timing="setpts='N+3*clip(N-33,0,14)'," if transition else ''
output='kimono-transition.gif' if transition else 'kimono-relax.gif'
run(['ffmpeg','-v','error','-y','-framerate','20','-start_number','18','-i',str(folder/'card%03d.png'),
     '-filter_complex',timing+'split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
     '-fps_mode','vfr','-loop','0',str(repo/'docs/media'/output)],check=True)

