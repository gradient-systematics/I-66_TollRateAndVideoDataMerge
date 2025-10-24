@echo off
setlocal

REM Prefer a project-local venv if it exists
if exist "%CD%\.venv\Scripts\activate.bat" (
  call "%CD%\.venv\Scripts\activate.bat"
  echo [autoenv] Activated .venv
) else (
  echo [autoenv] .venv not found; using system/default Python
)
