@echo off
setlocal

cd /d "%~dp0"

set "PYTHON_EXE=python"

echo Starting ImageGen Streamlit app...
echo URL: http://127.0.0.1:8501
echo.

start "" powershell -NoProfile -ExecutionPolicy Bypass -Command "$url='http://127.0.0.1:8501'; for ($i=0; $i -lt 30; $i++) { try { Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 1 | Out-Null; Start-Process $url; exit } catch { Start-Sleep -Seconds 1 } }; Start-Process $url"
"%PYTHON_EXE%" -m streamlit run "scripts\streamlit_app.py" --server.address 127.0.0.1 --server.port 8501

pause
