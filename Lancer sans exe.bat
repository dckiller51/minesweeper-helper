@echo off
rem Lance Minesweeper Helper directement depuis les sources (Python 3.10+ requis).
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\pythonw.exe (
  %PY% -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt
)
start "" .venv\Scripts\pythonw.exe MinesweeperHelper.pyw
