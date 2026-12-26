@echo off
title Movie Duels: Film Duels (experimental)
cd /d "%~dp0"
if not exist "MovieDuels-SP.x86_64.exe" ( echo This file belongs into the GameData folder of the game. Use "3 Play Film Duels.bat". & pause & exit /b 1 )
if not exist "MD\zzz_zz_zz_zz_zz_film_duels.pk3" ( echo Film Duels is not installed. & pause & exit /b 1 )
rem With RendMD if it is there, else with the renderer you play with
set "REND="
if exist "MovieDuels-rdsp-RendMD9_x86_64.dll" set "REND=+set cl_renderer MovieDuels-rdsp-RendMD9 +set com_rend2 1"
rem The game only starts by itself when it thinks the launcher opened it
set MOVIEDUELS_LAUNCHER=md-launcher-7f3a9c21
start "" "MovieDuels-SP.x86_64.exe" %REND% +set helpusobi 1 +set g_filmCombat 1 %*
