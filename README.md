# Expense Tracker — Desktop (PyInstaller)

## 1) Create a virtual environment
**Windows**
```
python -m venv .venv
.venv\Scripts\activate
```
**macOS/Linux**
```
python -m venv .venv
source .venv/bin/activate
```

## 2) Install dependencies
```
pip install -r requirements-desktop.txt
```

## 3) Run from source (optional)
```
python main_oop.py
```

## 4) Build an executable
**Windows**
```
build_windows.bat
```
**macOS**
```
bash build_mac.sh
```

Output will be in `dist/`:
- Windows: `dist/ExpenseTracker.exe`
- macOS: `dist/ExpenseTracker`

> macOS: Right-click → Open the first time to bypass Gatekeeper for unsigned apps.

## 5) Data location
CSV is saved by default to your Documents folder as `ExpenseTrackerData.csv`.
