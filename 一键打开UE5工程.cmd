@echo off
setlocal
cd /d "%~dp0"
if not exist "BoxPushingGame.uproject" (
  echo [ERROR] BoxPushingGame.uproject was not found in this folder.
  pause
  exit /b 1
)
start "" "BoxPushingGame.uproject"
echo Requested opening BoxPushingGame.uproject with the default .uproject association.
echo Unreal Engine 5.5 and a valid .uproject file association are required.
endlocal
