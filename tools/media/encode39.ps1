$filter=@"
[0:v]setsar=1,split=7[a][b][c][d][e][f][g];
[a]crop=1920:768:0:0,pad=1920:1080:0:156:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='STITCHES / ATELIER   3.9':fontsize=31:fontcolor=0xf2efe9:x=70:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='FRONT':fontsize=31:fontcolor=0xf2efe9:x=1620:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='HOODIE':fontsize=28:fontcolor=0xf2efe9:x=145:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='ZIP JACKET':fontsize=28:fontcolor=0xf2efe9:x=612:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='CARGO TROUSERS':fontsize=28:fontcolor=0xf2efe9:x=1079:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SLEEVED DRESS':fontsize=28:fontcolor=0xf2efe9:x=1546:y=976[v0];
[b]crop=1920:768:0:768,pad=1920:1080:0:156:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='STITCHES / ATELIER   3.9':fontsize=31:fontcolor=0xf2efe9:x=70:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SIDE':fontsize=31:fontcolor=0xf2efe9:x=1620:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='HOODIE':fontsize=28:fontcolor=0xf2efe9:x=145:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='ZIP JACKET':fontsize=28:fontcolor=0xf2efe9:x=612:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='CARGO TROUSERS':fontsize=28:fontcolor=0xf2efe9:x=1079:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SLEEVED DRESS':fontsize=28:fontcolor=0xf2efe9:x=1546:y=976[v1];
[c]crop=1920:768:0:1536,pad=1920:1080:0:156:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='STITCHES / ATELIER   3.9':fontsize=31:fontcolor=0xf2efe9:x=70:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='BACK':fontsize=31:fontcolor=0xf2efe9:x=1620:y=61,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='HOODIE':fontsize=28:fontcolor=0xf2efe9:x=145:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='ZIP JACKET':fontsize=28:fontcolor=0xf2efe9:x=612:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='CARGO TROUSERS':fontsize=28:fontcolor=0xf2efe9:x=1079:y=976,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SLEEVED DRESS':fontsize=28:fontcolor=0xf2efe9:x=1546:y=976[v2];
[d]split=3[p][q][r];
[p]crop=480:768:12:0[s0];
[q]crop=480:768:0:768[s1];
[r]crop=480:768:12:1536[s2];
[s0][s1][s2]hstack=3,scale=1680:896:flags=lanczos,pad=1920:1080:120:92:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='01    /    HOODIE':fontsize=28:fontcolor=0xf2efe9:x=120:y=26,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='FRONT':fontsize=28:fontcolor=0xf2efe9:x=355:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SIDE':fontsize=28:fontcolor=0xf2efe9:x=915:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='BACK':fontsize=28:fontcolor=0xf2efe9:x=1475:y=1017[v3];
[e]split=3[p][q][r];
[p]crop=480:768:484:0[s0];
[q]crop=452:768:482:768,pad=480:768:14:0:color=0x959ea4[s1];
[r]crop=480:768:484:1536[s2];
[s0][s1][s2]hstack=3,scale=1680:896:flags=lanczos,pad=1920:1080:120:92:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='02    /    ZIP JACKET':fontsize=28:fontcolor=0xf2efe9:x=120:y=26,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='FRONT':fontsize=28:fontcolor=0xf2efe9:x=355:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SIDE':fontsize=28:fontcolor=0xf2efe9:x=915:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='BACK':fontsize=28:fontcolor=0xf2efe9:x=1475:y=1017[v4];
[f]split=3[p][q][r];
[p]crop=480:768:956:0[s0];
[q]crop=480:768:940:768[s1];
[r]crop=480:768:956:1536[s2];
[s0][s1][s2]hstack=3,scale=1680:896:flags=lanczos,pad=1920:1080:120:92:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='03    /    CARGO TROUSERS':fontsize=28:fontcolor=0xf2efe9:x=120:y=26,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='FRONT':fontsize=28:fontcolor=0xf2efe9:x=355:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SIDE':fontsize=28:fontcolor=0xf2efe9:x=915:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='BACK':fontsize=28:fontcolor=0xf2efe9:x=1475:y=1017[v5];
[g]split=3[p][q][r];
[p]crop=480:768:1428:0[s0];
[q]crop=480:768:1432:768[s1];
[r]crop=480:768:1428:1536[s2];
[s0][s1][s2]hstack=3,scale=1680:896:flags=lanczos,pad=1920:1080:120:92:color=0x1d242a,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='04    /    SLEEVED DRESS':fontsize=28:fontcolor=0xf2efe9:x=120:y=26,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='FRONT':fontsize=28:fontcolor=0xf2efe9:x=355:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='SIDE':fontsize=28:fontcolor=0xf2efe9:x=915:y=1017,drawtext=fontfile='C\:/Windows/Fonts/segoeui.ttf':text='BACK':fontsize=28:fontcolor=0xf2efe9:x=1475:y=1017[v6];
[v0][v1][v2][v3][v4][v5][v6]concat=n=7:v=1:a=0,format=yuv420p[out]
"@
ffmpeg -loglevel error -y -framerate 20 -start_number 17 -i frames/game39_%03d.png -filter_complex_threads 4 -filter_complex $filter -map '[out]' -threads 6 -c:v libx264 -crf 16 -preset fast -movflags +faststart Game39.mp4
if ($LASTEXITCODE) { throw 'Video encoding failed' }
ffmpeg -loglevel error -y -framerate 20 -start_number 17 -i frames/game39_%03d.png -filter_complex "fps=10,scale=720:864:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" -loop 0 Game39.gif
ffprobe -v error -select_streams v -show_entries stream=width,height,duration,nb_frames Game39.mp4


