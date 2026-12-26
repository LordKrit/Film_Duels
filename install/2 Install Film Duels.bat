@echo off
setlocal enabledelayedexpansion
title Film Duels (experimental): install
cd /d "%~dp0"
set "HERE=%~dp0"
rem Two folders to adapt: the game, and the Movie Duels source (with src and build in it). Both can also be set before the start
if not defined MD9 set "MD9=%HERE%..\MD9-update-dec23"
if not defined GD set "GD=D:\Steam\steamapps\common\Jedi Academy\GameData"
set "BK=%GD%\backup-before-film-duels"
set "PACK=zzz_zz_zz_zz_zz_film_duels.pk3"
set "LOG=%HERE%film_duels_log.txt"
echo Started %DATE% %TIME% > "%LOG%"
echo.
echo  1/4  checking...
set "WHAT=the game folder was not found"
if not exist "%GD%\StudioCore.dll" goto bad
set "WHAT=Movie Duels is running. Close the game and start this again"
tasklist 2>nul | find /i "MovieDuels-" >nul && goto bad
rem The clips pack comes in four pieces, GitHub takes no files over 100 MB. Here they become one file
set "S1="
for %%s in ("%HERE%%PACK%") do set "S1=%%~zs"
if "!S1!"=="362469043" goto packok
echo       putting the clips pack together...
set "CP=%HERE%clips_pack\%PACK%"
copy /b /y "%CP%.001"+"%CP%.002"+"%CP%.003"+"%CP%.004" "%HERE%%PACK%" >> "%LOG%" 2>&1
:packok
set "WHAT=%PACK% is not complete. The four pieces have to be in the folder clips_pack"
set "S1="
for %%s in ("%HERE%%PACK%") do set "S1=%%~zs"
if not "!S1!"=="362469043" goto bad
set "WHAT=the source folder MD9-update-dec23 was not found"
if not exist "%MD9%\src\code\game\md_modern.cpp" goto bad
if not exist "%MD9%\build\CMakeCache.txt" goto bad
set "WHAT=src_film_duels.zip is missing"
if not exist "%HERE%src_film_duels.zip" goto bad
set "WHAT=MovieDuels-RendMD-rend2_x86_64.dll is missing or not complete"
set "S2="
for %%s in ("%HERE%MovieDuels-RendMD-rend2_x86_64.dll") do set "S2=%%~zs"
if not "!S2!"=="4051456" goto bad
set "CM=cmake.exe"
where cmake.exe >nul 2>nul || set "CM=C:\Program Files\CMake\bin\cmake.exe"

echo  2/4  building the game module (a few minutes)...
set "WHAT=the source could not be unpacked. Nothing was changed in the game"
"%SystemRoot%\System32\tar.exe" -xmf "%HERE%src_film_duels.zip" -C "%MD9%\src" >> "%LOG%" 2>&1 || goto bad
set "WHAT=the build failed. Nothing was changed in the game. Tell Claude: film duels build stopped"
"%CM%" -S "%MD9%\src" -B "%MD9%\build" >> "%LOG%" 2>&1 || goto bad
"%CM%" --build "%MD9%\build" --config Release --parallel --target MovieDuels-gamex86_64 >> "%LOG%" 2>&1 && goto built
"%CM%" --build "%MD9%\build" --config Release --target MovieDuels-gamex86_64 >> "%LOG%" 2>&1 || goto bad
:built
if not exist "%HERE%out" mkdir "%HERE%out"
del /q "%HERE%out\*.dll" >nul 2>nul
for /r "%MD9%\build" %%f in (MovieDuels-gamex86_64.dl?) do copy /y "%%f" "%HERE%out\" >> "%LOG%" 2>&1
if not exist "%HERE%out\MovieDuels-gamex86_64.dll" goto bad

echo  3/4  keeping your current game module and RendMD in backup-before-film-duels...
set "WHAT=the backup could not be made. Nothing was changed in the game"
if exist "%BK%\done.txt" goto install
if not exist "%BK%" mkdir "%BK%" || goto bad
copy /y "%GD%\StudioCore.dll" "%BK%\" >> "%LOG%" 2>&1 || goto bad
if exist "%GD%\MovieDuels-RendMD-rend2_x86_64.dll" copy /y "%GD%\MovieDuels-RendMD-rend2_x86_64.dll" "%BK%\" >> "%LOG%" 2>&1 || goto bad
echo %DATE% %TIME% > "%BK%\done.txt"

:install
echo  4/4  installing...
set "WHAT=a file could not be copied. Run 4 Remove Film Duels.bat to go back"
copy /y "%HERE%%PACK%" "%GD%\MD\" >> "%LOG%" 2>&1 || goto bad
copy /y "%HERE%out\MovieDuels-gamex86_64.dll" "%GD%\StudioCore.dll" >> "%LOG%" 2>&1 || goto bad
copy /y "%HERE%MovieDuels-RendMD-rend2_x86_64.dll" "%GD%\" >> "%LOG%" 2>&1 || goto bad
copy /y "%HERE%Film Duels.bat" "%GD%\" >> "%LOG%" 2>&1 || goto bad
echo OK %DATE% %TIME% >> "%LOG%"
echo.
echo  Done. Start "3 Play Film Duels.bat". The normal game plays as before.
echo.
pause
exit /b 0
:bad
cd /d "%HERE%"
echo.
echo  STOPPED: !WHAT!
echo STOPPED: !WHAT! >> "%LOG%"
echo.
pause
exit /b 1
