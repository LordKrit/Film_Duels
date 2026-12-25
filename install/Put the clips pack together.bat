@echo off
title Film Duels: clips pack
cd /d "%~dp0"
set "PACK=zzz_zz_zz_zz_zz_film_duels.pk3"
copy /b /y "clips_pack\%PACK%.001"+"clips_pack\%PACK%.002"+"clips_pack\%PACK%.003"+"clips_pack\%PACK%.004" "%PACK%"
set "S="
for %%s in ("%PACK%") do set "S=%%~zs"
if "%S%"=="329518194" ( echo Done: %PACK% ) else ( echo It did not work. The four pieces have to be in the folder clips_pack. )
pause
