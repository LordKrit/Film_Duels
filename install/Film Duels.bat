@echo off
title Movie Duels: Film Duels (experimental)
cd /d "D:\Steam\steamapps\common\Jedi Academy\GameData"
if not exist "MD\zzz_zz_zz_zz_zz_film_duels.pk3" ( echo Film Duels is not installed. & pause & exit /b 1 )
rem The game only starts by itself when it thinks the launcher opened it
set MOVIEDUELS_LAUNCHER=md-launcher-7f3a9c21
start "" "MovieDuels-SP.x86_64.exe" +set cl_renderer MovieDuels-RendMD-rend2 +set com_rend2 1 +set helpusobi 1 +set g_filmCombat 1 %*
