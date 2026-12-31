@echo off
setlocal enabledelayedexpansion
title Vader, fourth pass
cd /d "%~dp0"
set "WHAT=Movie Duels is running. Close the game and the launcher and start this again"
tasklist 2>nul | find /i "MovieDuels-" >nul && goto bad
set "PY="
python -c "import sys;sys.exit(sys.version_info<(3,8))" >nul 2>nul && set "PY=python"
if not defined PY py -3 -c "import sys;sys.exit(sys.version_info<(3,8))" >nul 2>nul && set "PY=py -3"
set "WHAT=Python 3 was not found"
if not defined PY goto bad
echo.
echo  Putting the new Vader into Film Duels. This takes one to three minutes...
set "WHAT=see the line above. The installed pack was left as it was"
%PY% "%~dp0vader4.py" install > "%~dp0log.txt" 2>&1
set "R=!errorlevel!"
type "%~dp0log.txt"
if not "!R!"=="0" ( echo STOPPED %DATE% %TIME% >> "%~dp0log.txt" & goto bad )
echo OK %DATE% %TIME% >> "%~dp0log.txt"
echo.
echo  Done. Start the game with Film Duels.bat as before.
echo.
if not defined QUIET pause
exit /b 0
:bad
echo.
echo  STOPPED: !WHAT!
echo.
if not defined QUIET pause
exit /b 1
