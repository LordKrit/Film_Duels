@echo off
title Film Duels: clips pack
cd /d "%~dp0"
set "PACK=zzz_zz_zz_zz_zz_film_duels.pk3"
copy /b /y "clips_pack\%PACK%.001"+"clips_pack\%PACK%.002"+"clips_pack\%PACK%.003"+"clips_pack\%PACK%.004" "%PACK%"
set "S="
for %%s in ("%PACK%") do set "S=%%~zs"
if "%S%"=="362469043" ( echo Done: %PACK% ) else ( echo It did not work. The four pieces have to be in the folder clips_pack. )
set "FACE=zzz_zz_zz_zz_zz_film_duels_face.pk3"
copy /b /y "clips_pack\%FACE%.001"+"clips_pack\%FACE%.002" "%FACE%"
set "S="
for %%s in ("%FACE%") do set "S=%%~zs"
if "%S%"=="150520341" ( echo Done: %FACE% ) else ( echo It did not work. The two pieces have to be in the folder clips_pack. )
pause
