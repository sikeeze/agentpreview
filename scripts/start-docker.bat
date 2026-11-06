@echo off
rem Start Docker Desktop backend + app containers for AI Agent Monitor (development).
rem Docker Desktop's backend does not auto-start on this machine (RISKS.md R04),
rem so the backend binary is launched manually here before `docker compose up`.

setlocal

set "DOCKER_BIN=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin"

echo [1/3] Starting Docker Desktop backend...
start "" "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"

set /a tries=0
:wait_backend
"%DOCKER_BIN%\docker.exe" ps >nul 2>&1
if %errorlevel%==0 goto backend_ok
set /a tries+=1
if %tries% gtr 30 (
    echo ERROR: Docker backend did not come up after 150s. Check RISKS.md R04.
    exit /b 1
)
timeout /t 5 /nobreak >nul
goto wait_backend
:backend_ok
echo [2/3] Docker backend is up.

echo [3/3] Starting containers (redis, reverb)...
docker compose up -d
if %errorlevel% neq 0 (
    echo ERROR: docker compose failed.
    exit /b 1
)

docker compose ps
echo Done.
endlocal
