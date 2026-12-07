
@echo off
cd /d "%~dp0"

echo Installing AutoProfi...

if not exist venv (
    python -m venv venv
)

call venv\Scripts\activate.bat

python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo Installation finished.
pause
