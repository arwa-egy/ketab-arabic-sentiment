@echo off
setlocal EnableExtensions DisableDelayedExpansion
title KETAB - Arabic Book Review Sentiment
chcp 65001 >nul 2>&1

rem ---------------------------------------------------------------
rem  KETAB launcher: double-click to start the website.
rem  1) finds (or creates) the Python virtual environment
rem  2) installs missing packages only
rem  3) starts the backend (it also serves the website)
rem  4) opens the browser once the model has finished loading
rem ---------------------------------------------------------------

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
cd /d "%ROOT%" || goto :err_cd

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

echo.
echo  =====================================================
echo    KETAB  ^|  Arabic Book Review Sentiment (LSTM)
echo  =====================================================
echo.

rem ---- Project files present? ------------------------------------
if not exist "%ROOT%\backend\run.py" goto :err_files
if not exist "%ROOT%\frontend\index.html" goto :err_files
if not exist "%ROOT%\arabic_sentiment_model\arabic_sentiment_lstm.keras" goto :err_model
if not exist "%ROOT%\arabic_sentiment_model\config.json" goto :err_model

rem ---- 1. Virtual environment ------------------------------------
set "VENV="
for %%D in (venv .venv env .env) do if not defined VENV if exist "%ROOT%\%%D\Scripts\python.exe" set "VENV=%ROOT%\%%D"
if defined VENV goto :have_venv

echo [1/4] No virtual environment found - creating "venv" in the project folder...
set "BASEPY="
py -3.11 -c "import sys" >nul 2>&1 && set "BASEPY=py -3.11"
if not defined BASEPY py -3.10 -c "import sys" >nul 2>&1 && set "BASEPY=py -3.10"
if not defined BASEPY py -3.9 -c "import sys" >nul 2>&1 && set "BASEPY=py -3.9"
if not defined BASEPY python -c "import sys; sys.exit(0 if (3,9)<=sys.version_info[:2]<=(3,11) else 1)" >nul 2>&1 && set "BASEPY=python"
if not defined BASEPY goto :err_python
%BASEPY% -m venv "%ROOT%\venv"
if errorlevel 1 goto :err_venv
set "VENV=%ROOT%\venv"

:have_venv
set "PY=%VENV%\Scripts\python.exe"
"%PY%" -c "import sys; sys.exit(0 if (3,9)<=sys.version_info[:2]<=(3,11) else 1)" >nul 2>&1
if errorlevel 1 goto :err_pyver
echo [1/4] Virtual environment: %VENV%
"%PY%" --version

rem ---- 2. Dependencies (pip runs only if something is missing) -----
echo [2/4] Checking dependencies...
"%PY%" "%ROOT%\backend\check_env.py"
if not errorlevel 1 goto :deps_ok
echo        Installing missing packages - the first run can take several minutes...
"%PY%" -m pip install --disable-pip-version-check -r "%ROOT%\backend\requirements.txt"
if errorlevel 1 goto :err_pip
"%PY%" "%ROOT%\backend\check_env.py" >nul 2>&1
if errorlevel 1 goto :err_pip
:deps_ok

rem ---- 3. Start the server ----------------------------------------
echo [3/4] Starting KETAB - loading the LSTM model, please wait...
echo [4/4] Your browser opens automatically when it is ready.
echo        Close this window, press Ctrl+C, or run stop.bat to quit.
echo.
set "KETAB_OPEN_BROWSER=1"
"%PY%" "%ROOT%\backend\run.py"
set "EXITCODE=%ERRORLEVEL%"
echo.
if "%EXITCODE%"=="0" goto :stopped_ok
echo  KETAB exited with error code %EXITCODE%. Read the messages above.
goto :end_pause

:stopped_ok
echo  KETAB has stopped. Double-click start.bat to run it again.
goto :end_pause

rem ---------------------------- errors -----------------------------
:err_cd
echo ERROR: could not open the project folder.
goto :fail
:err_files
echo ERROR: backend\run.py or frontend\index.html is missing.
echo        Make sure start.bat sits in the Arabic_Sentiment project folder
echo        next to the "backend" and "frontend" folders.
goto :fail
:err_model
echo ERROR: the trained model files are missing from the "arabic_sentiment_model" folder.
echo        Needed: arabic_sentiment_lstm.keras, config.json, tokenizer.pkl, preprocessing.py
echo        Re-run the export cells of the training notebook to recreate them.
goto :fail
:err_python
echo ERROR: Python 3.9, 3.10 or 3.11 was not found.
echo        The model was trained with Python 3.11 and TensorFlow 2.15.1, which does not
echo        support Python 3.12 or newer. Install Python 3.11 from https://www.python.org/downloads/
echo        (tick "Add python.exe to PATH" and keep the "py launcher" option), then run start.bat again.
goto :fail
:err_venv
echo ERROR: could not create the virtual environment.
goto :fail
:err_pyver
echo ERROR: the virtual environment "%VENV%"
echo        uses an unsupported Python version. TensorFlow 2.15.1 needs Python 3.9 - 3.11.
echo        Rename or delete that folder (start.bat will then create a fresh "venv"),
echo        or recreate it with Python 3.11.
goto :fail
:err_pip
echo ERROR: installing the dependencies failed. Check your internet connection and
echo        the pip messages above. (See "Troubleshooting" in README.md.)
goto :fail

:fail
set "EXITCODE=1"
:end_pause
echo.
pause
exit /b %EXITCODE%
