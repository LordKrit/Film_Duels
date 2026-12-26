@echo off
setlocal enabledelayedexpansion
title Film Duels (experimental): install for Update 9 of 25 December
cd /d "%~dp0"
set "HERE=%~dp0"
rem Two folders to adapt: the game, and the Movie Duels source (with src and build in it). Both can also be set before the start
if not defined MD9 set "MD9=%HERE%..\MD9-update-dec25"
if not defined GD set "GD=D:\Steam\steamapps\common\Jedi Academy\GameData"
set "BK=%GD%\backup-before-film-duels-dec25"
set "PACK=zzz_zz_zz_zz_zz_film_duels.pk3"
set "SIZE=362469043"
rem The same clips for characters with the face skeleton, such as Maul
set "FACE=zzz_zz_zz_zz_zz_film_duels_face.pk3"
set "FSIZE=150520341"
set "LOG=%HERE%film_duels_log.txt"
echo Started %DATE% %TIME% > "%LOG%"
echo.
echo  1/4  checking...
set "WHAT=the game folder was not found: %GD%"
if not exist "%GD%\MovieDuels-gamex86_64.dll" goto bad
set "WHAT=Movie Duels is running. Close the game and the launcher and start this again"
tasklist 2>nul | find /i "MovieDuels-" >nul && goto bad
rem From GitHub the clips pack comes in four pieces. Here they become one file
call :size "%HERE%%PACK%"
if "!S0!"=="%SIZE%" goto packok
set "CP=%HERE%clips_pack\%PACK%"
if not exist "%CP%.004" goto packbad
echo       putting the clips pack together...
copy /b /y "%CP%.001"+"%CP%.002"+"%CP%.003"+"%CP%.004" "%HERE%%PACK%" >> "%LOG%" 2>&1
call :size "%HERE%%PACK%"
if "!S0!"=="%SIZE%" goto packok
:packbad
set "WHAT=%PACK% is missing or not complete"
goto bad
:packok
call :size "%HERE%%FACE%"
if "!S0!"=="%FSIZE%" goto faceok
set "CP=%HERE%clips_pack\%FACE%"
if not exist "%CP%.002" goto facebad
echo       putting the clips for the face skeleton together...
copy /b /y "%CP%.001"+"%CP%.002" "%HERE%%FACE%" >> "%LOG%" 2>&1
call :size "%HERE%%FACE%"
if "!S0!"=="%FSIZE%" goto faceok
:facebad
set "WHAT=%FACE% is missing or not complete"
goto bad
:faceok
set "WHAT=src_film_duels.zip is missing"
if not exist "%HERE%src_film_duels.zip" goto bad
set "WHAT=the source of the 25 December build was not found. Set the folder MD9 at the top of this file"
if not exist "%MD9%\src\shared\game\g_main.c" goto bad
if not exist "%MD9%\build\CMakeCache.txt" goto bad
set "WHAT=this source has no Film Duels in it. Put source\patch\film_duels_for_update9_a57167c.patch into it first"
"%SystemRoot%\System32\findstr.exe" MD_FilmDuel_Frame "%MD9%\src\shared\game\g_main.c" >nul 2>nul
if errorlevel 1 goto bad
set "CM=cmake.exe"
where cmake.exe >nul 2>nul || set "CM=C:\Program Files\CMake\bin\cmake.exe"

echo  2/4  building the game module (a few minutes)...
set "WHAT=the source could not be unpacked. Nothing was changed in the game"
"%SystemRoot%\System32\tar.exe" -xmf "%HERE%src_film_duels.zip" -C "%MD9%\src" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
set "WHAT=the build failed. Nothing was changed in the game. Tell Claude: film duels build stopped"
"%CM%" -S "%MD9%\src" -B "%MD9%\build" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
"%CM%" --build "%MD9%\build" --config Release --parallel --target MovieDuels-gamex86_64 >> "%LOG%" 2>&1
if not errorlevel 1 goto built
"%CM%" --build "%MD9%\build" --config Release --target MovieDuels-gamex86_64 >> "%LOG%" 2>&1
if errorlevel 1 goto bad
:built
if not exist "%HERE%out" mkdir "%HERE%out"
del /q "%HERE%out\MovieDuels-gamex86_64.dll" >nul 2>nul
for /r "%MD9%\build" %%f in (MovieDuels-gamex86_64.dl?) do copy /y "%%f" "%HERE%out\" >> "%LOG%" 2>&1
if not exist "%HERE%out\MovieDuels-gamex86_64.dll" goto bad

rem With StudioCore.dll in the game, MovieDuels-gamex86_64.dll is an add-on in front of the game module and stays as it is
set "MOD=MovieDuels-gamex86_64.dll"
if exist "%GD%\StudioCore.dll" set "MOD=StudioCore.dll"
echo  3/4  keeping your current files in backup-before-film-duels-dec25...
set "WHAT=the backup could not be made. Nothing was changed in the game"
if exist "%BK%\done.txt" goto install
if not exist "%BK%" mkdir "%BK%"
if not exist "%BK%" goto bad
copy /y "%GD%\!MOD!" "%BK%\" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
if exist "%GD%\MD\%PACK%" copy /y "%GD%\MD\%PACK%" "%BK%\" >> "%LOG%" 2>&1
echo %DATE% %TIME% > "%BK%\done.txt"

:install
echo  4/4  installing...
set "WHAT=a file could not be copied. Is the disk full, or the game still open?"
copy /y "%HERE%%PACK%" "%GD%\MD\" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
copy /y "%HERE%%FACE%" "%GD%\MD\" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
copy /y "%HERE%out\MovieDuels-gamex86_64.dll" "%GD%\!MOD!" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
copy /y "%HERE%Film Duels.bat" "%GD%\" >> "%LOG%" 2>&1
if errorlevel 1 goto bad
echo OK %DATE% %TIME% >> "%LOG%"
echo.
echo  Done. Start "3 Play Film Duels.bat". The normal game plays as before.
echo.
if not defined QUIET pause
exit /b 0

:size
set "S0="
for %%s in ("%~1") do set "S0=%%~zs"
exit /b 0

:bad
cd /d "%HERE%"
echo.
echo  STOPPED: !WHAT!
echo STOPPED: !WHAT! >> "%LOG%"
echo.
if not defined QUIET pause
exit /b 1
