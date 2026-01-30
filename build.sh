#!/bin/bash
# Build script for Insurance Claim Processor (Linux/Mac)

echo "========================================"
echo "Building Insurance Claim Processor"
echo "========================================"
echo ""

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
fi

echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

echo ""
echo "Installing PyInstaller if not already installed..."
pip install pyinstaller

echo ""
echo "Cleaning previous build artifacts..."
rm -rf build dist
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

echo ""
echo "Building executable with PyInstaller..."
pyinstaller main.spec

echo ""
if [ -f "dist/InsuranceClaimProcessor" ]; then
    echo "========================================"
    echo "Build completed successfully!"
    echo "========================================"
    echo ""
    echo "Executable location: dist/InsuranceClaimProcessor"
    echo ""
    echo "The .env file with all credentials is bundled in the executable."
    echo "Users only need the executable file - no additional setup required!"
    echo ""
else
    echo "========================================"
    echo "Build failed!"
    echo "========================================"
    echo "Please check the output above for errors."
    echo ""
fi
