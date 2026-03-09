# YOLO模型目录

## 目录结构
- models/
  - yolov8/     # YOLOv8模型文件
  - yolov11/    # YOLOv11模型文件  
  - custom/     # 自定义模型文件
  - *.pt        # 根目录模型文件

## 使用方法
1. 将.pt模型文件放入对应目录
2. 在程序中选择模型进行检测
3. 支持拖拽文件到目录

## 支持的模型
- YOLOv8n, YOLOv8s, YOLOv8m, YOLOv8l, YOLOv8x
- YOLOv11n, YOLOv11s, YOLOv11m, YOLOv11l, YOLOv11x
- 自定义训练的模型

## 注意事项
- 模型文件必须是.pt格式
- 文件名建议使用模型名称
- 程序会自动扫描所有.pt文件
