@echo off
REM 资金分析平台 - Windows服务管理器
REM 提供启动、停止、重启、状态检查等功能

echo ========================================
echo 资金分析平台 - 服务管理器
echo ========================================

REM 检查参数
if "%1"=="" (
    echo 使用方法:
    echo   %0 start    - 启动服务
    echo   %0 stop     - 停止服务
    echo   %0 restart  - 重启服务
    echo   %0 status   - 查看服务状态
    echo   %0 help    - 显示帮助信息
    echo.
    echo 示例:
    echo   %0 start
    echo   %0 restart
    echo   %0 status
    goto :eof
)

REM 设置默认端口
set PORT=8000
set RELOAD=--reload

REM 解析参数
:parse_args
if "%~1"=="--port" (
    set PORT=%2
    shift
    shift
    goto parse_args
)
if "%~1"=="--no-reload" (
    set RELOAD=
    shift
    goto parse_args
)

REM 执行命令
if "%1"=="start" (
    call :start_service
) else if "%1"=="stop" (
    call :stop_service
) else if "%1"=="restart" (
    call :restart_service
) else if "%1"=="status" (
    call :show_status
) else if "%1"=="help" (
    call :show_help
) else (
    echo 错误: 未知命令 "%1"
    echo.
    call :show_help
)

goto :eof

:start_service
echo 正在启动资金分析平台服务...

REM 检查是否已在运行
tasklist /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq uvicorn*" 2>nul | find /I "python.exe" >nul
if not errorlevel 1 (
    echo 警告: 检测到服务已在运行
    tasklist /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq uvicorn*" /FO TABLE
    goto :eof
)

REM 设置环境
if not exist cases mkdir cases
if not exist temp_uploads mkdir temp_uploads
if not exist logs mkdir logs
if not exist static\css mkdir static\css
if not exist static\js mkdir static\js

echo ✅ 环境设置完成

REM 启动服务
set PYTHONPATH=%~dp0
start "资金分析平台 - FastAPI" /B python start_service.py --port %PORT% %RELOAD%

REM 等待服务启动
timeout /T 3 /NOBREAK >nul

REM 检查是否成功启动
tasklist /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq uvicorn*" 2>nul | find /I "python.exe" >nul
if not errorlevel 1 (
    echo.
    echo ✅ 服务启动成功！
    echo 🌐 访问地址: http://localhost:%PORT%
    echo 📊 API文档: http://localhost:%PORT%/docs
    echo 🔍 替代文档: http://localhost:%PORT%/redoc
    echo.
    echo 按任意键继续...
    pause >nul
) else (
    echo ❌ 服务启动失败，请检查日志
)
goto :eof

:stop_service
echo 正在停止资金分析平台服务...

REM 查找并停止Python进程
tasklist /FI "IMAGENAME eq python.exe" /FO CSV | findstr /I "uvicorn" > temp_processes.txt
if errorlevel 1 (
    echo ℹ️  未检测到运行中的服务
    goto :eof
)

for /f "tokens=2 delims=," %%i in (temp_processes.txt) do (
    set pid=%%i
    set pid=!pid:"=!
    taskkill /F /PID !pid! >nul 2>&1
    if not errorlevel 1 (
        echo ✅ 已停止进程 PID: !pid!
    ) else (
        echo ⚠️  进程 PID: !pid! 已不存在
    )
)

REM 清理临时文件
if exist temp_processes.txt del temp_processes.txt

echo ✅ 服务停止完成
goto :eof

:restart_service
echo 正在重启资金分析平台服务...
call :stop_service
timeout /T 2 /NOBREAK >nul
call :start_service
goto :eof

:show_status
echo 资金分析平台服务状态:
echo ----------------------------------------

tasklist /FI "IMAGENAME eq python.exe" /FO CSV | findstr /I "uvicorn" > temp_processes.txt
if errorlevel 1 (
    echo ❌ 服务未运行
    goto :eof
)

echo ✅ 服务正在运行
echo.
for /f "tokens=1,2 delims=," %%i in (temp_processes.txt) do (
    set name=%%i
    set pid=%%j
    set name=!name:"=!
    set pid=!pid:"=!
    echo    进程名: !name!
    echo    PID: !pid!
    echo.
)

REM 清理临时文件
if exist temp_processes.txt del temp_processes.txt
goto :eof

:show_help
echo.
echo 使用方法:
echo   %0 start    - 启动服务
echo   %0 stop     - 停止服务  
echo   %0 restart  - 重启服务
echo   %0 status   - 查看服务状态
echo   %0 help    - 显示帮助信息
echo.
echo 选项:
echo   --port PORT    - 指定端口号 (默认: 8000)
echo   --no-reload    - 禁用自动重载 (生产环境使用)
echo.
echo 示例:
echo   %0 start
echo   %0 start --port 8080
echo   %0 restart --no-reload
echo   %0 status
goto :eof