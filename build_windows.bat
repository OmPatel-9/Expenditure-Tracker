@echo off
REM Build Windows .exe with PyInstaller
python -m pip install -r requirements-desktop.txt
pyinstaller main_oop.py ^
  --name ExpenseTracker ^
  --onefile ^
  --windowed ^
  --collect-all tkcalendar ^
  --collect-all matplotlib
echo.
echo Build complete. See dist\ExpenseTracker.exe
