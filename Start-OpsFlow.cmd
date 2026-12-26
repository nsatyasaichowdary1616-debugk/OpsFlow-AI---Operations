@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || goto incomplete
for %%F in (requirements-demo.txt launch_demo.py api.py migrations\sqlite.sql dist\index.html) do if not exist "%%F" goto incomplete
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "ENV_PY=.venv\Scripts\python.exe"
if not exist "%ENV_PY%" goto detect
"%ENV_PY%" -c "import sys;sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,14)))" >nul 2>&1 && goto setup
:detect
for %%V in (3.12 3.13 3.11 3.14) do (
  py -%%V -c "import venv" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -m venv .venv || goto environment
    goto setup
  )
)
python -c "import sys,venv;sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,14)))" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv || goto environment
:setup
"%ENV_PY%" --version
if not exist ".venv\ready-v3" goto install
"%ENV_PY%" -c "import fastapi,uvicorn,pypdfium2,sqlalchemy,reportlab" >nul 2>&1 && goto run
:install
echo Installing local dependencies. First launch needs an internet connection.
"%ENV_PY%" -m pip install -r "%~dp0requirements-demo.txt" || goto packages
echo installed>".venv\ready-v3"
:run
"%ENV_PY%" launch_demo.py
if errorlevel 1 goto failed
popd
exit /b 0
:incomplete
echo OpsFlow cannot see the full project. Close this window.
echo Right-click the downloaded ZIP and choose Extract All.
echo Run Start-OpsFlow.cmd inside the extracted OpsFlow folder.
echo Make sure requirements-demo.txt and launch_demo.py are beside it.
goto failed
:missing
echo No compatible Python detected. Install 64-bit Python 3.12 from python.org
echo with the Python launcher and Add Python to PATH enabled, then try again.
goto failed
:environment
echo Could not prepare Python. Extract the ZIP into a new writable folder.
goto failed
:packages
echo Package installation failed. Check your connection and the error above.
:failed
echo For a read-only preview, open OFFLINE_DEMO.html in the extracted folder.
pause
exit /b 1
