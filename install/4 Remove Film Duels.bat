@echo off
setlocal
title Remove Film Duels
if not defined GD set "GD=D:\Steam\steamapps\common\Jedi Academy\GameData"
set "BK=%GD%\backup-before-film-duels"
tasklist 2>nul | find /i "MovieDuels-" >nul && ( echo Close the game first. & pause & exit /b 1 )
if exist "%GD%\MD\zzz_zz_zz_zz_zz_film_duels.pk3" del "%GD%\MD\zzz_zz_zz_zz_zz_film_duels.pk3"
if exist "%GD%\Film Duels.bat" del "%GD%\Film Duels.bat"
if exist "%BK%\StudioCore.dll" copy /y "%BK%\StudioCore.dll" "%GD%\StudioCore.dll" >nul
if exist "%BK%\MovieDuels-RendMD-rend2_x86_64.dll" copy /y "%BK%\MovieDuels-RendMD-rend2_x86_64.dll" "%GD%\MovieDuels-RendMD-rend2_x86_64.dll" >nul
echo Film Duels is removed. Your game is as it was before.
pause
