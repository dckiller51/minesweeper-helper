@echo off
rem Fabrique dist\MinesweeperHelper.exe (Windows 10/11, Python 3.10+ requis).
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% -m venv .venv || goto :error
call .venv\Scripts\activate.bat || goto :error
python -m pip install --upgrade pip || goto :error
python -m pip install -r requirements.txt pyinstaller || goto :error
pyinstaller --noconfirm --clean --onefile --windowed --name MinesweeperHelper ^
  --icon assets\mines.ico --add-data "mines_helper\glyphs.npz;mines_helper" --add-data "mines_helper\adventure.npz;mines_helper" ^
  --add-data "assets\mines.ico;assets" --collect-submodules mines_helper MinesweeperHelper.pyw || goto :error
echo.
echo  OK : dist\MinesweeperHelper.exe
pause
exit /b 0
:error
echo.
echo  Echec de la fabrication (voir les messages ci-dessus).
pause
exit /b 1
