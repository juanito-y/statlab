@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Installation, une seule fois, quelques minutes...
  py -3 -m venv .venv 2>nul || python -m venv .venv
)
if not exist .venv\Scripts\python.exe (
  echo Python est introuvable. Installe-le depuis python.org en cochant "Add to PATH".
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import django, pandas, scipy, seaborn, openpyxl" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo L installation a echoue. Verifie ta connexion Internet.
  pause
  exit /b 1
)
.venv\Scripts\python.exe run.py
pause
