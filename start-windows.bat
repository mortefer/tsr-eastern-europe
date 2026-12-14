@echo off
rem Windows: double-click this file. It starts tsr.py.
cd /d "%~dp0"
if not exist tsr.py echo Unpack the whole zip first: right-click it, Extract All. Then start this file in the new folder.
if not exist tsr.py pause
if not exist tsr.py exit /b 1
set TSRPY=
py -3 -c "" >nul 2>nul && set TSRPY=py -3
if not defined TSRPY python -c "" >nul 2>nul && set TSRPY=python
if not defined TSRPY echo Python is not installed. Get it from https://www.python.org/downloads/ and start this file again.
if not defined TSRPY pause
if not defined TSRPY exit /b 1
%TSRPY% tsr.py %*
set TSRERR=%ERRORLEVEL%
echo.
pause
exit /b %TSRERR%
