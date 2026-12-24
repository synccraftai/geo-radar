@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
pushd "%~dp0"
py -3 -V >nul 2>&1
if errorlevel 1 (
 python -B app.py
) else (
 py -3 -B app.py
)
if errorlevel 1 pause
popd
endlocal
