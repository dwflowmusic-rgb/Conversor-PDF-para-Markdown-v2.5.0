@echo off
chcp 65001 >nul
title PDF to Markdown Converter

:: Navegar para diretório do script
cd /d "%~dp0"

:: Criar pasta de logs se não existir
if not exist "logs" mkdir logs

:: Definir arquivo de log com timestamp
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set datetime=%%I
set LOGFILE=logs\gui_error_%datetime:~0,8%_%datetime:~8,6%.log

echo ============================================== >> "%LOGFILE%"
echo Iniciando PDF to Markdown Converter >> "%LOGFILE%"
echo Data/Hora: %date% %time% >> "%LOGFILE%"
echo ============================================== >> "%LOGFILE%"

:: Verificar se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python não encontrado no PATH >> "%LOGFILE%"
    echo.
    echo ERRO: Python não encontrado!
    echo Instale Python 3.9+ e adicione ao PATH.
    echo.
    pause
    exit /b 1
)

:: Capturar versão do Python
for /f "tokens=*" %%v in ('python --version 2^>^&1') do set PYTHON_VERSION=%%v
echo Python: %PYTHON_VERSION% >> "%LOGFILE%"

:: Verificar dependências
echo Verificando dependências... >> "%LOGFILE%"
python -c "import pypdf, yaml" 2>>"%LOGFILE%"
if errorlevel 1 (
    echo [ERRO] Dependências não instaladas >> "%LOGFILE%"
    echo.
    echo Instalando dependências...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERRO] Falha ao instalar dependências >> "%LOGFILE%"
        echo ERRO: Falha ao instalar dependências!
        pause
        exit /b 1
    )
)

:: Executar GUI com captura de erros
echo Iniciando interface gráfica... >> "%LOGFILE%"
echo.
echo Iniciando PDF to Markdown Converter...
echo (Log de erros: %LOGFILE%)
echo.

python src/main.py --gui 2>>"%LOGFILE%"
set EXIT_CODE=%errorlevel%

:: Verificar resultado
if %EXIT_CODE% NEQ 0 (
    echo. >> "%LOGFILE%"
    echo [ERRO] Aplicação encerrada com código: %EXIT_CODE% >> "%LOGFILE%"
    echo.
    echo ============================================
    echo ERRO: Aplicação encerrada com problemas!
    echo Código de saída: %EXIT_CODE%
    echo.
    echo Verifique o log: %LOGFILE%
    echo ============================================
    echo.
    type "%LOGFILE%"
    echo.
    pause
) else (
    echo Aplicação encerrada normalmente. >> "%LOGFILE%"
)

exit /b %EXIT_CODE%
