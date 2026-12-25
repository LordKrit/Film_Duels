@echo off
title Copy Mace and Palpatine for Claude's video
cd /d "%~dp0"
set "PK=D:\Steam\steamapps\common\Jedi Academy\GameData\MD\MD_Models_PT.pk3"
if not exist "%PK%" ( echo MD_Models_PT.pk3 was not found. & pause & exit /b 1 )
if not exist models_for_video mkdir models_for_video
echo Copying the two characters out of MD_Models_PT.pk3 (it only reads that file)...
"%SystemRoot%\System32\tar.exe" -xf "%PK%" -C models_for_video "models/players/macewindu/*" "models/players/palpatine/*" "shaders/*"
cd models_for_video
if exist ..\models_for_video.zip del ..\models_for_video.zip
"%SystemRoot%\System32\tar.exe" -a -cf ..\models_for_video.zip models shaders
cd ..
if exist models_for_video.zip ( echo Done. You can close this window. ) else ( echo It did not work. Tell Claude. )
pause
