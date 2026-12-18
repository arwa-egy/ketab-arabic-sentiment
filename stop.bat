@echo off
setlocal EnableExtensions DisableDelayedExpansion
title KETAB - Stop

rem ---------------------------------------------------------------
rem  Stops ONLY the KETAB server that start.bat launched.
rem  It reads the process id that backend\run.py saved in .ketab_run\,
rem  checks that this process really is backend\run.py, and only then
rem  stops it. Other Python / Node processes are never touched.
rem ---------------------------------------------------------------

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "RUNDIR=%ROOT%\.ketab_run"
set "PIDFILE=%RUNDIR%\server.pid"
set "PORTFILE=%RUNDIR%\server.port"

echo.
echo  Stopping KETAB...
if not exist "%PIDFILE%" goto :not_running

set "KPID="
set /p KPID=<"%PIDFILE%"
if not defined KPID goto :stale
echo %KPID%| findstr /R "^[0-9][0-9]*$" >nul || goto :stale

rem ---- make sure this PID is really our server (PIDs can be reused) ----
where powershell >nul 2>&1
if errorlevel 1 goto :check_tasklist
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = Get-CimInstance Win32_Process -Filter 'ProcessId=%KPID%' -ErrorAction SilentlyContinue; if ($p -and $p.CommandLine -like '*backend*run.py*') { exit 0 } else { exit 1 }" >nul 2>&1
if errorlevel 1 goto :stale
goto :kill

:check_tasklist
tasklist /FI "PID eq %KPID%" /FI "IMAGENAME eq python.exe" /NH 2>nul | find /I "python.exe" >nul
if errorlevel 1 goto :stale

:kill
taskkill /PID %KPID% /T /F >nul 2>&1
if errorlevel 1 goto :kill_failed
del "%PIDFILE%" "%PORTFILE%" >nul 2>&1
echo  KETAB stopped (process %KPID%).
goto :end

:stale
del "%PIDFILE%" "%PORTFILE%" >nul 2>&1
echo  KETAB is not running (an outdated state file was removed).
goto :end

:not_running
echo  KETAB is not running.
goto :end

:kill_failed
echo  Could not stop process %KPID%. Close the KETAB console window instead.

:end
echo.
timeout /t 3 >nul
exit /b 0
