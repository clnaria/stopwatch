@echo off
rem Builds a standalone clna-stopwatch.exe into the "dist" folder.
cd /d "%~dp0"
if not exist .venv (
    py -m venv .venv || goto :error
)
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip >nul
rem pillow converts the PNG into the icon of the exe file.
python -m pip install -r requirements.txt pyinstaller pillow || goto :error
pyinstaller --noconfirm --onefile --windowed --name clna-stopwatch --icon assets\icon.png --add-data "assets;assets" --workpath build\windows stopwatch.py || goto :error
echo.
echo Done: dist\clna-stopwatch.exe
pause
exit /b 0
:error
echo.
echo Build failed.
pause
exit /b 1
