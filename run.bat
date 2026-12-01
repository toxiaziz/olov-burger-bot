@echo off
cd /d "%~dp0"
if not exist bot.py (
  echo bot.py topilmadi.
  pause
  exit /b
)
set PY=python
py -3.13 --version >nul 2>&1 && set PY=py -3.13
if not exist .venv\Scripts\python.exe %PY% -m venv .venv
.venv\Scripts\python -m pip install -r "food_bot_extracted\food_bot\requirements.txt"
if errorlevel 1 (
  echo.
  echo Kutubxonalarni o'rnatishda xato yuz berdi.
  pause
  exit /b
)
.venv\Scripts\python bot.py
echo.
echo Bot to'xtadi.
pause
