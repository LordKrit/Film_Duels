@echo off
setlocal
title Remove Film Duels
if not defined GD set "GD=D:\Steam\steamapps\common\Jedi Academy\GameData"
tasklist 2>nul | find /i "MovieDuels-" >nul && ( echo Close the game first. & pause & exit /b 1 )
if exist "%GD%\MD\zzz_zz_zz_zz_zz_film_duels.pk3" del "%GD%\MD\zzz_zz_zz_zz_zz_film_duels.pk3"
if exist "%GD%\MD\zzz_zz_zz_zz_zz_film_duels_face.pk3" del "%GD%\MD\zzz_zz_zz_zz_zz_film_duels_face.pk3"
if exist "%GD%\Film Duels.bat" del "%GD%\Film Duels.bat"
echo The Film Duels pack is removed. The fighting code stays in the game and is off unless g_filmCombat is 1.
if not defined QUIET pause
