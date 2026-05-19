@echo off
echo ===================================================
echo   Seazone CS Ops — Instalação de dependências
echo ===================================================
echo.

:: Verifica se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌  Python NAO encontrado!
    echo.
    echo    Instale pelo Microsoft Store OU em:
    echo    https://www.python.org/downloads/windows/
    echo.
    echo    Marque "Add Python to PATH" durante a instalação.
    echo.
    pause
    exit /b 1
)

echo ✅  Python encontrado:
python --version
echo.

:: Instala dependências
echo Instalando dependências...
py -m pip install --prefer-binary -r requirements.txt

echo.
echo ===================================================
echo   Instalação concluída!
echo   Execute start.bat para iniciar o servidor.
echo ===================================================
pause
