@echo off
setlocal

cd /d "%~dp0"
echo ======================================================================
echo  BizCrew AI: Database Migration Runner
echo ======================================================================

python scripts\migrate.py %*
exit /b %ERRORLEVEL%
