#!/bin/bash

echo "================================================"
echo "基于YOLO的行人车辆目标检测系统"
echo "================================================"
echo

echo "正在检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3环境，请先安装Python 3.7+"
    exit 1
fi

echo "正在检查依赖包..."
python3 -c "import PyQt5, cv2, ultralytics, torch" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "正在安装依赖包..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "错误: 依赖包安装失败"
        exit 1
    fi
fi

echo "正在启动程序..."
python3 main.py

if [ $? -ne 0 ]; then
    echo "程序运行出错"
    read -p "按回车键退出..."
fi

