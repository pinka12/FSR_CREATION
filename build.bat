@echo off
REM Build script for Insurance Claim Processor

echo ========================================
echo Building Insurance Claim Processor
echo ========================================
echo.

REM Check if virtual environment is activated
if not defined VIRTUAL_ENV (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo Installing dependencies from requirements.txt...
pip install -r requirements.txt

echo.
echo Installing PyInstaller if not already installed...
pip install pyinstaller

echo.
echo Cleaning previous build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__
for /d /r %%d in (__pycache__) do @if exist "%%d" rmdir /s /q "%%d"

echo.
echo Building executable with PyInstaller...
pyinstaller main.spec

echo.
if exist "dist\InsuranceClaimProcessor.exe" (
    echo ========================================
    echo Build completed successfully!
    echo ========================================
    echo.
    echo Executable location: dist\InsuranceClaimProcessor.exe
    echo.
    echo The .env file with all credentials is bundled in the executable.
    echo Users only need the .exe file - no additional setup required!
    echo.
) else (
    echo ========================================
    echo Build failed!
    echo ========================================
    echo Please check the output above for errors.
    echo.
)

pause
