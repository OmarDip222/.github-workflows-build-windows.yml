@echo off
setlocal
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.10+ no esta instalado o no esta en PATH.
  echo Instala Python desde python.org y vuelve a ejecutar este archivo.
  pause
  exit /b 1
)
python pes_immersion_manager_v0_3.py
