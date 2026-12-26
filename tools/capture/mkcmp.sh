cd /tmp/yp; rm -f lc.txt; i=0
for t in A1:anakin:dooku:Stunt_test,_Anakin_and_Dooku A3:anakin:dooku:Stunt_test,_second_choreography A2:anakin:dooku:Stunt_test,_close F2:obiwan:maul:The_Phantom_Menace,_Obi-Wan_and_Maul F3:quigon:maul:The_Phantom_Menace,_Qui-Gon_and_Maul F6:quigon:maul:The_Phantom_Menace,_Qui-Gon_and_Maul; do IFS=: read a b c n <<< $t; python3 cmp.py $a $b $c /tmp/yp/v_$a.mp4 bin >/dev/null; n=${n//_/ }; n=${n//,/\\,}
ffmpeg -nostdin -loglevel error -y -i v_$a.mp4 -vf "drawtext=text='$n':x=24:y=h-40:fontsize=22:fontcolor=white@0.9:box=1:boxcolor=black@0.4:boxborderw=6,fps=30" -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p w_$a.mp4
ffmpeg -nostdin -loglevel error -y -i v_$a.mp4 -vf "setpts=2.5*PTS,drawtext=text='$n\, slow':x=24:y=h-40:fontsize=22:fontcolor=white@0.9:box=1:boxcolor=black@0.4:boxborderw=6,fps=30" -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p s_$a.mp4
echo "file w_$a.mp4" >> lc.txt; echo "file s_$a.mp4" >> lc.txt; done
ffmpeg -nostdin -loglevel error -y -f concat -i lc.txt -c copy -movflags +faststart cmp_all.mp4; ffprobe -v error -show_entries format=duration,size -of csv=p=0 cmp_all.mp4
