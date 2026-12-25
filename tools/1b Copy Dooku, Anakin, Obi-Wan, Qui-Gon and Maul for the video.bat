@echo off
title Copy Dooku, Anakin, Obi-Wan, Qui-Gon and Maul for Claude's video
cd /d "%~dp0"
set "PK=D:\Steam\steamapps\common\Jedi Academy\GameData\MD\MD_Models_PT.pk3"
if not exist "%PK%" ( echo MD_Models_PT.pk3 was not found. & pause & exit /b 1 )
if not exist duelists_for_video mkdir duelists_for_video
echo Copying the characters out of MD_Models_PT.pk3 (it only reads that file)...
"%SystemRoot%\System32\tar.exe" -xf "%PK%" -C duelists_for_video "models/players/dooku/*" "models/players/anakin/*" "models/players/obiwan_ep1/*" "models/players/obiwan_ep2/*" "models/players/obiwan_ep3/*" "models/players/quigon/*" "models/players/darthmaul/*" "shaders/*"
cd duelists_for_video
if exist ..\duelists_for_video.zip del ..\duelists_for_video.zip
"%SystemRoot%\System32\tar.exe" -a -cf ..\duelists_for_video.zip models shaders
cd ..
if exist duelists_for_video.zip ( echo Done. You can close this window. ) else ( echo It did not work. Tell Claude. )
pause
