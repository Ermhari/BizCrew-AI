@echo off
setlocal enabledelayedexpansion

echo ======================================================================
echo  BizCrew AI: Windows One-Command Test Target
echo ======================================================================

cd /d "%~dp0"

echo.
echo [STEP 1/2] Verifying and applying database migrations...
python scripts\migrate.py
if %ERRORLEVEL% neq 0 (
    echo [WARN] Database migration returned code %ERRORLEVEL%. Continuing to test suite...
)

echo.
echo [STEP 2/2] Running full pytest suite...
python -m pytest %*
set TEST_EXIT_CODE=%ERRORLEVEL%

echo.
echo ======================================================================
if %TEST_EXIT_CODE% equ 0 (
    echo  [RESULT] ALL TESTS PASSED.
) else (
    echo  [RESULT] TESTS FAILED with exit code %TEST_EXIT_CODE%.
)
echo ======================================================================

exit /b %TEST_EXIT_CODE%
