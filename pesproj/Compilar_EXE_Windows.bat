@echo off
setlocal
cd /d "%~dp0"

echo ================================================
echo   PES IMMERSION MANAGER - BUILD WINDOWS EXE
echo ================================================
echo.

where py >nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se encontro Python Launcher ^(py^).
    echo Instala Python 3.10+ desde python.org y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)

py -3 -m pip install --upgrade pip
if errorlevel 1 goto :error

py -3 -m pip install --upgrade pyinstaller
if errorlevel 1 goto :error

echo.
echo [1/3] Limpiando builds anteriores...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

if exist PES_Immersion_Manager_v0_3.spec (
    echo [2/3] Construyendo desde el archivo .spec...
    py -3 -m PyInstaller --clean --noconfirm PES_Immersion_Manager_v0_3.spec
) else (
    echo [ERROR] Falta PES_Immersion_Manager_v0_3.spec
    goto :error
)

if errorlevel 1 goto :error

if exist "dist\PES_Immersion_Manager.exe" (
    echo.
    echo [3/3] BUILD OK
    echo.
    echo EXE generado en:
    echo %CD%\dist\PES_Immersion_Manager.exe
    echo.
    echo Prueba recomendada:
    echo 1. Ejecuta el EXE.
    echo 2. Pulsa DEMO.
    echo 3. Luego abre un save ML/BL real.
    echo.
    pause
    exit /b 0
)

echo [ERROR] PyInstaller termino pero no se encontro el EXE.
goto :error

:error
echo.
echo [BUILD FALLIDO]
echo Revisa el mensaje anterior y, si existe, build\PES_Immersion_Manager\warn-PES_Immersion_Manager.txt
pause
exit /b 1
