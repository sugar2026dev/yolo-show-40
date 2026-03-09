# -*- coding: utf-8 -*-
"""
YOLO检测系统 - 主程序
基于QML界面的稳定版YOLO检测系统
"""

import sys
import os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtQml import qmlRegisterType, QQmlApplicationEngine
from PyQt5.QtCore import QUrl

# 添加当前目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from yolo_backend import QMLYOLOBackend, create_models_directory

def main():
    """主函数"""
    print("🚀 启动YOLO检测系统...")
    
    # 创建应用
    app = QApplication(sys.argv)
    
    # 创建模型目录
    create_models_directory()
    
    # 创建后端
    backend = QMLYOLOBackend()
    
    # 注册QML类型
    qmlRegisterType(QMLYOLOBackend, "YOLOBackend", 1, 0, "YOLOBackend")
    
    # 创建QML引擎
    engine = QQmlApplicationEngine()
    
    # 设置上下文属性
    engine.rootContext().setContextProperty("detectionBackend", backend)
    engine.rootContext().setContextProperty("availableModels", backend.model_manager.get_available_models())
    
    # 设置QML文件
    qml_file = "main.qml"
    if os.path.exists(qml_file):
        engine.load(QUrl.fromLocalFile(os.path.abspath(qml_file)))
        
        # 检查QML是否成功加载
        if not engine.rootObjects():
            print("❌ QML加载失败")
            return
        else:
            print("✅ QML加载成功")
    else:
        print(f"❌ QML文件不存在: {qml_file}")
        return
    
    print("✅ YOLO检测系统已启动")
    print("🔧 系统特性:")
    print("  - 使用优化的单线程方法")
    print("  - 跳帧处理，每2帧处理1帧")
    print("  - 目标帧率10fps，提高稳定性")
    print("  - 进度条正确从0开始并实时更新")
    print("  - 无队列管理问题，避免卡顿")
    print("📝 使用说明:")
    print("  1. 选择模型文件")
    print("  2. 选择视频文件")
    print("  3. 点击开始检测")
    print("  4. 观察稳定流畅的视频检测")
    
    # 运行应用
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()