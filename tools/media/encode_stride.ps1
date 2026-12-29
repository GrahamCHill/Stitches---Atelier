$filter=@"
[0:v]eq=gamma=1.28:saturation=1.08,split=3[all][first][second];
[all]pad=1920:1080:0:120:color=0x181c21,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='STITCHES / ATELIER   3.5                                     WALK    TO    RUN':fontsize=32:fontcolor=white:x=70:y=45,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='01    HOODIE                          02    ZIP JACKET                     03    CARGO TROUSERS              04    SLEEVED DRESS':fontsize=26:fontcolor=0xd3dadd:x=(w-tw)/2:y=1006[a];
[first]crop=960:540:0:124,scale=1920:1080:flags=lanczos[b];
[second]crop=960:540:960:216,scale=1920:1080:flags=lanczos[c];
[a][b][c]concat=n=3:v=1:a=0,format=yuv420p[out]
"@
ffmpeg -loglevel error -y -framerate 20 -start_number 17 -i frames/walk%03d.png -filter_complex $filter -map '[out]' -threads 6 -c:v libx264 -crf 16 -preset fast -movflags +faststart Stride.mp4
ffmpeg -loglevel error -y -framerate 20 -start_number 17 -i frames/walk%03d.png -filter_complex "fps=10,eq=gamma=1.28:saturation=1.08,scale=896:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 Stride.gif
ffprobe -v error -select_streams v -show_entries stream=width,height,duration,nb_frames Stride.mp4
