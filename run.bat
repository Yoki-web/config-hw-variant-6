@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "config_python=python"
if defined PYTHON set "config_python=%PYTHON%"
if exist ".venv\Scripts\python.exe" set "config_python=.venv\Scripts\python.exe"

"%config_python%" -B -m src.main
set "config_exit=%ERRORLEVEL%"
popd
exit /b %config_exit%
