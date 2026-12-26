@echo off
if not defined GD set "GD=D:\Steam\steamapps\common\Jedi Academy\GameData"
if not exist "%GD%\Film Duels.bat" ( echo Film Duels is not installed. Run "2 Install Film Duels.bat" first. & pause & exit /b 1 )
call "%GD%\Film Duels.bat" %*
