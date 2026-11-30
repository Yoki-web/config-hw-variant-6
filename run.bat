@echo off
setlocal DisableDelayedExpansion
set "config_input=%~f1"
if defined config_input if not exist "%config_input%" (
    >&2 echo File not found: "%config_input%"
    exit /b 1
)
pushd "%~dp0" || exit /b 1

set "config_python=python"
set "config_flags="
if defined PYTHON set "config_python=%PYTHON%"
if exist ".venv\Scripts\python.exe" set "config_python=.venv\Scripts\python.exe"

"%config_python%" -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if not errorlevel 1 goto run

py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    >&2 echo Python 3.10 or newer is required. Install Python or set PYTHON to python.exe.
    popd
    exit /b 1
)
set "config_python=py"
set "config_flags=-3"

:run
if defined config_input (
    "%config_python%" %config_flags% -B -m src.main < "%config_input%"
) else (
    "%config_python%" %config_flags% -B -m src.main
)
set "config_exit=%ERRORLEVEL%"
popd
exit /b %config_exit%
