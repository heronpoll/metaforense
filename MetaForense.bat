@echo off
REM Abre o MetaForense usando o Python do ambiente virtual do projeto.
REM Evita o erro "No module named metaforense", que acontece quando o
REM comando roda com o Python do sistema em vez do .venv.

setlocal
set "RAIZ=%~dp0"
set "PYTHON=%RAIZ%.venv\Scripts\pythonw.exe"

if not exist "%PYTHON%" (
    echo Ambiente virtual nao encontrado em "%RAIZ%.venv".
    echo Rode primeiro:  python -m venv .venv  ^&^&  .venv\Scripts\pip install -e ".[dev]"
    pause
    exit /b 1
)

start "" "%PYTHON%" -m metaforense
endlocal
