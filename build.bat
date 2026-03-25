@echo off
chcp 65001 >nul
title 打包工具 - 本地随机抽题器（模块化）

echo ============================================
echo   本地随机抽题器  ^|  一键打包脚本（模块化）
echo ============================================
echo.

:: ── 切换到脚本所在目录 ────────────────────────────
cd /d "%~dp0"

:: ── 自动寻找并激活 conda 环境（不依赖绝对路径） ────
echo [1/4] 检查并激活 Python 环境 ...

set "CONDA_FOUND=0"
for /f "delims=" %%i in ('where conda 2^>nul') do (
    set "CONDA_EXE=%%i"
    set "CONDA_FOUND=1"
    goto :found_conda
)
:found_conda

if "%CONDA_FOUND%"=="1" (
    :: 从 conda.exe 路径推导 activate.bat 位置
    for %%i in ("%CONDA_EXE%") do set "CONDA_SCRIPTS=%%~dpi"
    set "CONDA_ACTIVATE=%CONDA_SCRIPTS%activate.bat"
    if exist "%CONDA_ACTIVATE%" (
        call "%CONDA_ACTIVATE%" open_research
        if %errorlevel% neq 0 (
            echo       [警告] conda 环境 open_research 激活失败，回退到当前 Python。
        ) else (
            echo       已激活 conda 环境：open_research
        )
    ) else (
        echo       [提示] 找到 conda 但未找到 activate.bat，使用当前 Python。
    )
) else (
    echo       [提示] 未检测到 conda，使用当前 Python。
)

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到可用 Python，请先安装 Python 或修复 PATH。
    pause
    exit /b 1
)
for /f "delims=" %%v in ('python --version 2^>^&1') do echo       Python 版本：%%v
echo.

:: ── 检查 / 安装 PyInstaller ───────────────────────
echo [2/4] 检查 PyInstaller 是否已安装 ...
python -m PyInstaller --version >nul 2>&1
if %errorlevel% neq 0 (
    echo       未找到 PyInstaller，正在安装 ...
    python -m pip install pyinstaller
    if %errorlevel% neq 0 (
        echo [错误] PyInstaller 安装失败，请检查网络或手动执行：
        echo       python -m pip install pyinstaller
        pause
        exit /b 1
    )
) else (
    for /f "delims=" %%v in ('python -m PyInstaller --version 2^>^&1') do echo       已安装版本：%%v
)
echo.

:: ── 清理旧产物 ────────────────────────────────────
echo [3/4] 清理旧的构建产物 ...
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist
if exist "*.spec" del /q "*.spec"
echo       OK
echo.

:: ── 执行打包（模块化入口 main.py）──────────────────
echo [4/4] 开始打包 main.py ...
echo.
python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "本地随机抽题器" ^
    --hidden-import tkinterdnd2 ^
    main.py

if %errorlevel% neq 0 (
    echo.
    echo [错误] 打包失败，请查看上方错误信息。
    pause
    exit /b 1
)

echo.
echo ============================================
echo   打包成功！
echo   输出路径：%~dp0dist\本地随机抽题器.exe
echo ============================================
echo.

:: ── 询问是否立即运行 exe ──────────────────────────
set /p RUN="是否立即运行程序？(Y/N): "
if /i "%RUN%"=="Y" (
    start "" "%~dp0dist\本地随机抽题器.exe"
)

pause
