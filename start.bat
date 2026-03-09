@echo off
chcp 65001 >nul
title YOLO目标检测系统

echo ================================================
echo 基于YOLO的行人车辆目标检测系统
echo ================================================
echo.

echo 正在检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python环境，请先安装Python 3.7+
    pause
    exit /b 1
)

echo 正在检查依赖包...
python -c "import PyQt5, cv2, ultralytics, torch" >nul 2>&1
if errorlevel 1 (
    echo 正在安装依赖包...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo 错误: 依赖包安装失败
        pause
        exit /b 1
    )
)

echo 正在启动程序...
python main.py

if errorlevel 1 (
    echo 程序运行出错
    pause
)

