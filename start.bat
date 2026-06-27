@echo off
setlocal

set ROOT_DIR=%~dp0
set BACKEND_DIR=%ROOT_DIR%backend
set FRONTEND_DIR=%ROOT_DIR%frontend

if not exist "%BACKEND_DIR%" (
  echo [ERROR] backend directory not found: %BACKEND_DIR%
  exit /b 1
)

if not exist "%FRONTEND_DIR%" (
  echo [ERROR] frontend directory not found: %FRONTEND_DIR%
  exit /b 1
)

echo Starting backend on http://127.0.0.1:8001
start "AI Short Drama Backend" /D "%BACKEND_DIR%" cmd /k "python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload"

echo Starting frontend on http://127.0.0.1:5174
start "AI Short Drama Frontend" /D "%FRONTEND_DIR%" cmd /k "npm run dev"

echo.
echo Backend:  http://127.0.0.1:8001
echo Frontend: http://127.0.0.1:5174
echo.
echo Press any key to close this launcher window.
pause >nul
