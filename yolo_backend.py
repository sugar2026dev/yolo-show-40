# -*- coding: utf-8 -*-
"""
QML YOLO检测后端 - 稳定版
使用优化的单线程方法，确保视频检测稳定运行
"""

import os
import sys
import time
import tempfile
from pathlib import Path
from PyQt5.QtCore import QObject, pyqtSignal, QThread, pyqtSlot, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QApplication
import cv2
import numpy as np
import torch
from ultralytics import YOLO
from custom_modules_patch import safe_load_model, patch_ultralytics

class StableVideoDetectionThread(QThread):
    """稳定的视频检测线程"""
    frame_processed = pyqtSignal(np.ndarray, np.ndarray, list, float)  # 原始帧，处理后的帧，检测结果，推理时间
    video_finished = pyqtSignal()
    progress_updated = pyqtSignal(int)
    video_stopped = pyqtSignal()
    
    def __init__(self, model, video_path, confidence, iou_threshold):
        super().__init__()
        self.model = model
        self.video_path = video_path
        self.confidence = confidence
        self.iou_threshold = iou_threshold
        self.is_running = True
        self.is_paused = False
        self.current_frame = 0
        self.total_frames = 0
        
        # 性能优化参数
        self.frame_skip = 2  # 跳帧处理，每2帧处理1帧
        self.target_fps = 10  # 目标帧率，降低到10fps提高稳定性
        self.frame_interval = 1.0 / self.target_fps
        self.last_time = 0
        
    def run(self):
        """运行视频检测"""
        try:
            cap = cv2.VideoCapture(self.video_path)
            if not cap.isOpened():
                print(f"❌ 无法打开视频文件: {self.video_path}")
                return

            # 获取视频信息
            self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            original_fps = cap.get(cv2.CAP_PROP_FPS)
            
            print(f"🎬 视频信息: {self.total_frames} 帧, 原始FPS: {original_fps:.2f}")
            print(f"⚡ 优化设置: 目标FPS={self.target_fps}, 跳帧={self.frame_skip}")

            frame_count = 0
            self.last_time = time.time()
            
            while self.is_running and cap.isOpened():
                if self.is_paused:
                    time.sleep(0.1)
                    continue

                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # 跳帧处理，提高速度
                if frame_count % self.frame_skip != 0:
                    continue
                
                self.current_frame = frame_count

                # 执行检测
                start_time = time.time()
                results = self.model(frame, conf=self.confidence, iou=self.iou_threshold)
                inference_time = (time.time() - start_time) * 1000

                # 处理检测结果
                detections = []
                if results and len(results) > 0:
                    result = results[0]
                    if result.boxes is not None:
                        boxes = result.boxes.xyxy.cpu().numpy()
                        confidences = result.boxes.conf.cpu().numpy()
                        class_ids = result.boxes.cls.cpu().numpy().astype(int)
                        
                        # 获取类别名称
                        class_names = result.names
                        
                        for i, (box, conf, class_id) in enumerate(zip(boxes, confidences, class_ids)):
                            detection = {
                                'className': class_names.get(class_id, f'Class {class_id}'),
                                'confidence': float(conf),
                                'x1': int(box[0]),
                                'y1': int(box[1]),
                                'x2': int(box[2]),
                                'y2': int(box[3])
                            }
                            detections.append(detection)

                # 绘制检测结果
                annotated_frame = frame.copy()
                for det in detections:
                    x1, y1, x2, y2 = det['x1'], det['y1'], det['x2'], det['y2']
                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    label = f"{det['className']}: {det['confidence']:.2f}"
                    cv2.putText(annotated_frame, label, (x1, y1-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                # 发送原始帧和检测结果帧
                self.frame_processed.emit(frame, annotated_frame, detections, inference_time)

                # 更新进度 - 在循环内部
                if self.total_frames > 0:
                    progress = int((self.current_frame / self.total_frames) * 100)
                    progress = max(0, min(100, progress))
                    self.progress_updated.emit(progress)

                # 控制播放速度
                self.control_frame_rate()

            cap.release()
            self.video_finished.emit()
            
        except Exception as e:
            print(f"❌ 视频检测过程中出错: {e}")
            self.video_stopped.emit()
        finally:
            self.is_running = False

    def control_frame_rate(self):
        """控制帧率"""
        current_time = time.time()
        elapsed = current_time - self.last_time
        
        if elapsed < self.frame_interval:
            sleep_time = self.frame_interval - elapsed
            time.sleep(sleep_time)
        
        self.last_time = time.time()

    def pause(self):
        """暂停视频"""
        self.is_paused = True
        print("⏸️ 视频检测已暂停")

    def resume(self):
        """恢复视频"""
        self.is_paused = False
        print("▶️ 视频检测已恢复")

    def stop(self):
        """停止视频检测"""
        self.is_running = False
        self.is_paused = False

class DetectionThread(QThread):
    """图像检测线程"""
    detection_finished = pyqtSignal(list, float)
    image_updated = pyqtSignal(str)
    detection_stopped = pyqtSignal()

    def __init__(self, model, image_path, confidence, iou_threshold, backend=None):
        super().__init__()
        self.model = model
        self.image_path = image_path
        self.confidence = confidence
        self.iou_threshold = iou_threshold
        self.backend = backend
        self.is_running = True

    def run(self):
        """运行检测"""
        try:
            if not self.is_running:
                return

            # 加载图像
            image = cv2.imread(self.image_path)
            if image is None:
                return

            # 执行检测
            start_time = time.time()
            results = self.model(image, conf=self.confidence, iou=self.iou_threshold)
            inference_time = (time.time() - start_time) * 1000

            if not self.is_running:
                return

            # 处理检测结果
            detections = []
            if results and len(results) > 0:
                result = results[0]
                if result.boxes is not None:
                    boxes = result.boxes.xyxy.cpu().numpy()
                    confidences = result.boxes.conf.cpu().numpy()
                    class_ids = result.boxes.cls.cpu().numpy().astype(int)
                    
                    class_names = result.names
                    
                    for i, (box, conf, class_id) in enumerate(zip(boxes, confidences, class_ids)):
                        if not self.is_running:
                            return
                            
                        detection = {
                            'className': class_names.get(class_id, f'Class {class_id}'),
                            'confidence': float(conf),
                            'x1': int(box[0]),
                            'y1': int(box[1]),
                            'x2': int(box[2]),
                            'y2': int(box[3])
                        }
                        detections.append(detection)

            # 绘制检测结果
            if self.is_running:
                annotated_image = self.draw_detections(image, detections)
                
                # 发送检测完成信号
                self.detection_finished.emit(detections, inference_time)
                
                # 使用后端的保存逻辑
                if hasattr(self, 'backend'):
                    # 保存检测结果用于手动保存和自动保存
                    self.backend.last_result_image = annotated_image
                    self.backend.last_annotated_frame = annotated_image
                    
                    output_path = self.backend.save_result_image(annotated_image)
                    if output_path:
                        self.image_updated.emit(output_path)
                        print(f"✅ 检测结果图像已处理: {output_path}")
                    else:
                        self.image_updated.emit(self.image_path)
                        print(f"✅ 检测完成，发送原图: {self.image_path}")
                else:
                    self.image_updated.emit(self.image_path)
                    print(f"✅ 检测完成，发送原图: {self.image_path}")
                
                # 延迟清理临时文件
                if hasattr(self, 'backend'):
                    QTimer.singleShot(5000, self.backend.cleanup_temp_files)

        except Exception as e:
            print(f"检测错误: {e}")
        finally:
            self.detection_stopped.emit()

    def draw_detections(self, image, detections):
        """绘制检测结果"""
        annotated_image = image.copy()
        
        for detection in detections:
            x1, y1, x2, y2 = detection['x1'], detection['y1'], detection['x2'], detection['y2']
            conf = detection['confidence']
            class_name = detection['className']
            
            # 绘制边界框
            cv2.rectangle(annotated_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # 绘制标签
            label = f"{class_name}: {conf:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            cv2.rectangle(annotated_image, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), (0, 255, 0), -1)
            cv2.putText(annotated_image, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        return annotated_image

    def stop(self):
        """停止检测"""
        self.is_running = False

class LocalModelManager:
    """本地模型管理器"""
    
    def __init__(self, models_dir="models"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(exist_ok=True)
        self.current_model = None
        self.available_models = []
        self.scan_models()
    
    def scan_models(self):
        """扫描本地模型文件"""
        self.available_models = []
        
        if not self.models_dir.exists():
            return
        
        # 扫描.pt文件
        for model_file in self.models_dir.glob("*.pt"):
            model_name = model_file.stem
            self.available_models.append(model_name)
        
        # 扫描子目录中的.pt文件
        for subdir in self.models_dir.iterdir():
            if subdir.is_dir():
                for model_file in subdir.glob("*.pt"):
                    model_name = f"{subdir.name}/{model_file.stem}"
                    self.available_models.append(model_name)
        
        print(f"📁 发现 {len(self.available_models)} 个模型文件")
        for model in self.available_models:
            print(f"  - {model}")
    
    def get_available_models(self):
        """获取可用模型列表"""
        return self.available_models
    
    def load_model(self, model_name):
        """加载模型"""
        try:
            # 查找模型文件
            model_path = None
            
            # 首先在根目录查找
            root_path = self.models_dir / f"{model_name}.pt"
            if root_path.exists():
                model_path = root_path
            else:
                # 在子目录中查找
                for subdir in self.models_dir.iterdir():
                    if subdir.is_dir():
                        sub_path = subdir / f"{model_name}.pt"
                        if sub_path.exists():
                            model_path = sub_path
                            break
            
            if not model_path:
                print(f"❌ 模型文件不存在: {model_name}")
                return None
            
            # 使用安全加载
            model = safe_load_model(str(model_path))
            if model:
                self.current_model = model
            else:
                return None
            
            print(f"✅ 模型加载成功: {model_name}")
            return model
            
        except Exception as e:
            print(f"❌ 模型加载失败: {e}")
            return None
    
    def load_custom_model(self, model_path):
        """加载自定义模型"""
        try:
            if not os.path.exists(model_path):
                print(f"❌ 模型文件不存在: {model_path}")
                return None
            
            # 检查是否是同一个文件
            model_path_obj = Path(model_path)
            if model_path_obj.parent.resolve() == self.models_dir.resolve():
                # 如果文件已经在models目录中，直接加载
                model = safe_load_model(model_path)
                if model:
                    self.current_model = model
                    print(f"✅ 模型加载成功: {model_path_obj.stem}")
                    return model
                else:
                    return None
            
            # 将模型复制到models目录
            model_name = model_path_obj.stem
            dest_path = self.models_dir / f"{model_name}.pt"
            
            import shutil
            shutil.copy2(model_path, dest_path)
            
            # 重新扫描模型
            self.scan_models()
            
            # 加载模型
            model = safe_load_model(str(dest_path))
            if model:
                self.current_model = model
            else:
                return None
            
            print(f"✅ 自定义模型加载成功: {model_name}")
            return model
            
        except Exception as e:
            print(f"❌ 自定义模型加载失败: {e}")
            return None
    
    def get_current_model(self):
        """获取当前模型"""
        return self.current_model

class QMLYOLOBackend(QObject):
    """QML YOLO检测后端 - 稳定版"""
    
    # 信号定义
    detectionFinished = pyqtSignal(list, float)
    imageUpdated = pyqtSignal(str)
    detectionStopped = pyqtSignal()
    modelLoaded = pyqtSignal(str)
    errorOccurred = pyqtSignal(str)
    modelsUpdated = pyqtSignal(list)
    
    # 视频检测信号
    videoFrameProcessed = pyqtSignal(np.ndarray, list, float)
    videoFinished = pyqtSignal()
    videoProgressUpdated = pyqtSignal(int)
    videoStopped = pyqtSignal()
    videoFileSelected = pyqtSignal(str)
    
    # 批量处理信号
    batchFilesSelected = pyqtSignal(list)
    batchProcessingFinished = pyqtSignal()
    batchProgressUpdated = pyqtSignal(int, int)  # 当前索引, 总数量
    
    
    # 文件选择信号
    imageFileSelected = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        # 自动修补ultralytics
        patch_ultralytics()
        
        self.model_manager = LocalModelManager()
        self.detection_thread = None
        self.video_thread = None
        self.current_image_path = None
        self.current_video_path = None
        self.is_video_playing = False
        self.is_video_paused = False
        self.auto_save_results = False
        
        
        # 检测参数
        self.confidence = 0.45
        self.iou_threshold = 0.27
        
        # 批量处理控制
        self.batch_processing_active = False
        self.batch_detection_results = []  # 存储批量检测结果
        
        # 发送初始模型列表
        self.modelsUpdated.emit(self.model_manager.get_available_models())
    
    # QML可调用的方法
    @pyqtSlot(str)
    def loadModel(self, model_name):
        """加载模型 - QML可调用"""
        try:
            self.current_model = self.model_manager.load_model(model_name)
            if self.current_model:
                self.modelLoaded.emit(f"模型 {model_name} 加载成功")
                print(f"✅ 模型 {model_name} 加载成功")
            else:
                self.errorOccurred.emit(f"模型 {model_name} 加载失败")
        except Exception as e:
            self.errorOccurred.emit(f"模型加载错误: {str(e)}")
    
    @pyqtSlot()
    def selectModelFile(self):
        """选择模型文件 - QML可调用"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                None, "选择模型文件", str(self.model_manager.models_dir), 
                "PyTorch模型 (*.pt);;所有文件 (*)"
            )
            
            if file_path:
                self.current_model = self.model_manager.load_custom_model(file_path)
                if self.current_model:
                    self.modelLoaded.emit("自定义模型加载成功")
                    # 更新模型列表
                    self.modelsUpdated.emit(self.model_manager.get_available_models())
                    print(f"✅ 自定义模型加载成功: {file_path}")
                else:
                    self.errorOccurred.emit("模型文件无效")
        except Exception as e:
            self.errorOccurred.emit(f"模型选择错误: {str(e)}")
    
    @pyqtSlot()
    def refreshModels(self):
        """刷新模型列表 - QML可调用"""
        try:
            print("🔄 开始刷新模型列表...")
            self.model_manager.scan_models()
            models = self.model_manager.get_available_models()
            print(f"📋 发现 {len(models)} 个模型: {models}")
            self.modelsUpdated.emit(models)
            print("✅ 模型列表已刷新")
        except Exception as e:
            print(f"❌ 刷新模型错误: {e}")
            self.errorOccurred.emit(f"刷新模型列表错误: {str(e)}")
    
    @pyqtSlot()
    def selectInputFile(self):
        """选择输入文件 - QML可调用"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                None, "选择输入文件", "", 
                "图像文件 (*.jpg *.jpeg *.png *.bmp *.tiff);;视频文件 (*.mp4 *.avi *.mov);;所有文件 (*)"
            )
            
            if file_path:
                self.current_image_path = file_path
                # 立即发送输入图像更新信号
                self.imageUpdated.emit(file_path)
                print(f"✅ 输入文件选择: {file_path}")
                print(f"✅ 输入图像已发送到界面")
        except Exception as e:
            self.errorOccurred.emit(f"文件选择错误: {str(e)}")
    
    @pyqtSlot(str, float, float)
    def startDetection(self, mode, confidence, iou_threshold):
        """开始检测 - QML可调用"""
        try:
            if not self.model_manager.get_current_model():
                self.errorOccurred.emit("请先加载模型")
                return
            
            if not self.current_image_path:
                self.errorOccurred.emit("请先选择输入文件")
                return
            
            # 根据检测模式设置进度
            if mode == "image":
                # 图像检测：从0%开始
                self.videoProgressUpdated.emit(0)
                self.on_image_detection_started()
            else:
                # 视频检测：从0%开始
                self.videoProgressUpdated.emit(0)
            
            # 停止之前的检测
            if self.detection_thread and self.detection_thread.isRunning():
                self.detection_thread.stop()
                self.detection_thread.wait()
            
            # 创建新的检测线程
            self.detection_thread = DetectionThread(
                self.model_manager.get_current_model(), 
                self.current_image_path, 
                confidence, 
                iou_threshold,
                self
            )
            
            # 连接信号
            self.detection_thread.detection_finished.connect(self.on_image_detection_finished)
            self.detection_thread.image_updated.connect(self.imageUpdated.emit)
            self.detection_thread.detection_stopped.connect(self.detectionStopped.emit)
            
            # 启动检测
            self.detection_thread.start()
            
            # 图像检测时添加进度更新
            if mode == "image":
                # 模拟检测进度：0% -> 25% -> 50% -> 75% -> 90% -> 100%
                QTimer.singleShot(50, lambda: self.videoProgressUpdated.emit(25))
                QTimer.singleShot(100, lambda: self.videoProgressUpdated.emit(50))
                QTimer.singleShot(150, lambda: self.videoProgressUpdated.emit(75))
                QTimer.singleShot(200, lambda: self.videoProgressUpdated.emit(90))
                QTimer.singleShot(250, lambda: self.videoProgressUpdated.emit(100))
            
            print("✅ 检测已开始")
            
        except Exception as e:
            self.errorOccurred.emit(f"检测启动错误: {str(e)}")
            # 检测失败时也要更新状态
            self.detectionStopped.emit()
    
    @pyqtSlot()
    def stopDetection(self):
        """停止检测 - QML可调用"""
        try:
            if self.detection_thread and self.detection_thread.isRunning():
                self.detection_thread.stop()
                self.detection_thread.wait()
                print("✅ 检测已停止")
        except Exception as e:
            self.errorOccurred.emit(f"停止检测错误: {str(e)}")
    
    # 视频检测相关方法
    @pyqtSlot()
    def selectVideoFile(self):
        """选择视频文件 - QML可调用"""
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                None, "选择视频文件", "", 
                "视频文件 (*.mp4 *.avi *.mov *.mkv *.wmv);;所有文件 (*)"
            )
            
            if file_path:
                self.current_video_path = file_path
                print(f"✅ 视频文件已选择: {file_path}")
                
                # 提取视频第一帧作为预览
                self.extract_video_preview(file_path)
                
                self.videoFileSelected.emit(file_path)
            else:
                print("❌ 未选择视频文件")
        except Exception as e:
            self.errorOccurred.emit(f"选择视频文件错误: {str(e)}")
    
    def extract_video_preview(self, video_path):
        """提取视频第一帧作为预览"""
        try:
            import cv2
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                # 保存第一帧为预览图像
                preview_path = self.save_video_frame(frame)
                if preview_path:
                    # 发送预览图像到输入区域
                    self.imageUpdated.emit(preview_path)
                    print(f"✅ 视频预览已生成: {preview_path}")
                    # 存储预览路径，用于后续检测
                    self.current_image_path = preview_path
            else:
                print("❌ 无法提取视频预览")
        except Exception as e:
            print(f"提取视频预览错误: {e}")
    
    @pyqtSlot(str, float, float)
    def startVideoDetection(self, video_path, confidence, iou_threshold):
        """开始视频检测 - QML可调用"""
        try:
            if not self.current_model:
                self.errorOccurred.emit("请先加载模型")
                return
            
            if not video_path:
                self.errorOccurred.emit("请先选择视频文件")
                return
            
            # 停止之前的检测
            self.stopVideoDetection()
            
            # 创建稳定的视频检测线程
            self.video_thread = StableVideoDetectionThread(
                self.current_model, video_path, confidence, iou_threshold
            )
            
            # 连接信号
            self.video_thread.frame_processed.connect(self.on_video_frame_processed)
            self.video_thread.video_finished.connect(self.on_video_finished)
            self.video_thread.progress_updated.connect(self.on_video_progress_updated)
            self.video_thread.video_stopped.connect(self.on_video_stopped)
            
            # 启动线程
            self.video_thread.start()
            self.is_video_playing = True
            self.is_video_paused = False
            
            # 视频检测开始时设置进度为0%
            self.videoProgressUpdated.emit(0)
            
            print(f"✅ 稳定视频检测已开始: {video_path}")
            
        except Exception as e:
            self.errorOccurred.emit(f"开始视频检测错误: {str(e)}")
    
    @pyqtSlot()
    def stopVideoDetection(self):
        """停止视频检测 - QML可调用"""
        try:
            if self.video_thread and self.video_thread.isRunning():
                self.video_thread.stop()
                self.video_thread.wait()
                self.is_video_playing = False
                self.is_video_paused = False
                print("✅ 视频检测已停止")
        except Exception as e:
            self.errorOccurred.emit(f"停止视频检测错误: {str(e)}")
    
    @pyqtSlot()
    def pauseVideoDetection(self):
        """暂停视频检测 - QML可调用"""
        try:
            if self.video_thread and self.video_thread.isRunning() and not self.is_video_paused:
                self.video_thread.pause()
                self.is_video_paused = True
                print("⏸️ 视频检测已暂停")
            else:
                print("⚠️ 视频检测未运行或已暂停")
        except Exception as e:
            print(f"❌ 暂停视频检测错误: {e}")
            self.errorOccurred.emit(f"暂停视频检测错误: {str(e)}")
    
    @pyqtSlot()
    def resumeVideoDetection(self):
        """恢复视频检测 - QML可调用"""
        try:
            if self.video_thread and self.video_thread.isRunning() and self.is_video_paused:
                self.video_thread.resume()
                self.is_video_paused = False
                print("▶️ 视频检测已恢复")
            else:
                print("⚠️ 视频检测未运行或未暂停")
        except Exception as e:
            print(f"❌ 恢复视频检测错误: {e}")
            self.errorOccurred.emit(f"恢复视频检测错误: {str(e)}")
    
    # 视频检测信号处理
    def on_video_frame_processed(self, original_frame, annotated_frame, detections, inference_time):
        """视频帧处理完成"""
        try:
            # 保存最后的结果帧用于最终保存
            self.last_original_frame = original_frame
            self.last_annotated_frame = annotated_frame
            self.last_detections = detections
            
            # 保存用于显示的临时文件
            original_path = self.save_temp_frame_for_display(original_frame, is_result=False)
            result_path = self.save_temp_frame_for_display(annotated_frame, is_result=True)
            
            if original_path:
                # 发送原始视频帧到输入区域
                self.imageUpdated.emit(original_path)
                print(f"✅ 原始视频帧已发送到输入区域: {original_path}")
            
            if result_path:
                # 发送检测结果到结果区域
                self.imageUpdated.emit(result_path)
                print(f"✅ 检测结果已发送到结果区域: {result_path}")
            
            # 发送检测结果
            self.detectionFinished.emit(detections, inference_time)
            
            # 发送视频帧处理信号
            self.videoFrameProcessed.emit(annotated_frame, detections, inference_time)
            
            print(f"📹 实时显示 - 检测到 {len(detections)} 个目标")
            
        except Exception as e:
            print(f"处理视频帧错误: {e}")
    
    def on_video_finished(self):
        """视频处理完成"""
        self.is_video_playing = False
        self.is_video_paused = False
        
        # 设置进度条为100%
        self.videoProgressUpdated.emit(100)
        print("✅ 视频检测完成，进度条设置为100%")
        
        self.videoFinished.emit()
        
        # 根据自动保存设置决定是否保存结果
        if self.auto_save_results:
            # 保存最后的结果帧
            if hasattr(self, 'last_annotated_frame') and self.last_annotated_frame is not None:
                result_path = self.save_final_result(self.last_annotated_frame)
                if result_path:
                    print(f"✅ 自动保存已启用，结果已保存: {result_path}")
                else:
                    print("❌ 自动保存失败")
            else:
                print("❌ 没有检测结果可保存")
        else:
            print("ℹ️ 自动保存已关闭，结果未保存")
        
        # 清理临时文件
        self.cleanup_temp_files()
    
    def on_video_progress_updated(self, progress):
        """视频进度更新"""
        # 确保进度值在0-100范围内
        progress = max(0, min(100, progress))
        self.videoProgressUpdated.emit(progress)
        print(f"📊 视频进度: {progress}%")
    
    def on_video_stopped(self):
        """视频检测停止"""
        self.is_video_playing = False
        self.is_video_paused = False
        self.videoStopped.emit()
        print("⏹️ 视频检测已停止")
    
    def on_image_detection_finished(self, detections, inference_time):
        """图像检测完成"""
        self.detectionFinished.emit(detections, inference_time)
        # 图像检测完成时设置进度为100%
        self.videoProgressUpdated.emit(100)
        print(f"✅ 图像检测完成: {len(detections)} 个目标")
        
        # 如果是批量处理模式，保存检测结果到批量结果列表
        if hasattr(self, 'batch_files') and self.batch_files and hasattr(self, 'last_annotated_frame') and self.last_annotated_frame is not None:
            # 保存当前检测结果到批量结果列表
            result_info = {
                'file_path': self.current_image_path,
                'detections': detections,
                'inference_time': inference_time,
                'annotated_frame': self.last_annotated_frame.copy(),
                'timestamp': int(time.time())
            }
            self.batch_detection_results.append(result_info)
            print(f"📁 批量检测结果已保存到列表: {len(self.batch_detection_results)} 个结果")
        
        # 检查是否需要自动保存
        if self.auto_save_results:
            if hasattr(self, 'last_annotated_frame') and self.last_annotated_frame is not None:
                result_path = self.save_final_result(self.last_annotated_frame)
                if result_path:
                    print(f"✅ 自动保存已启用，结果已保存: {result_path}")
                else:
                    print("❌ 自动保存失败")
            else:
                print("❌ 没有检测结果可保存")
        else:
            print("ℹ️ 自动保存已关闭，结果未保存")
        
        # 如果是批量处理模式，延迟切换到下一个文件
        if hasattr(self, 'batch_files') and self.batch_files:
            QTimer.singleShot(2000, self.processNextBatchFileAfterDetection)  # 2秒后切换到下一个文件
    
    def on_image_detection_started(self):
        """图像检测开始"""
        # 图像检测开始时设置进度为0%
        self.videoProgressUpdated.emit(0)
        print("🔄 图像检测开始")
    
    def save_temp_frame_for_display(self, frame, is_result=False):
        """保存临时帧用于显示"""
        try:
            import tempfile
            import os
            
            # 使用系统临时目录
            temp_dir = tempfile.gettempdir()
            timestamp = int(time.time() * 1000)
            
            if is_result:
                temp_path = os.path.join(temp_dir, f"temp_video_result_{timestamp}.jpg")
            else:
                temp_path = os.path.join(temp_dir, f"temp_video_frame_{timestamp}.jpg")
            
            # 使用较低质量保存，提高速度
            cv2.imwrite(temp_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            # 返回绝对路径
            abs_path = os.path.abspath(temp_path)
            
            if is_result:
                print(f"✅ 临时结果帧已生成（用于显示）: {abs_path}")
            else:
                print(f"✅ 临时原始帧已生成（用于显示）: {abs_path}")
            
            return abs_path
        except Exception as e:
            print(f"保存临时帧错误: {e}")
            return None

    def save_video_frame(self, frame, is_result=False):
        """保存视频帧为临时图像"""
        try:
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            timestamp = int(time.time() * 1000)
            if is_result:
                output_path = output_dir / f"video_result_{timestamp}.jpg"
            else:
                output_path = output_dir / f"video_frame_{timestamp}.jpg"
            
            cv2.imwrite(str(output_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            abs_path = output_path.resolve()
            
            if is_result:
                print(f"✅ 视频结果帧已生成: {abs_path}")
            else:
                print(f"✅ 原始视频帧已保存: {abs_path}")
            
            return str(abs_path)
        except Exception as e:
            print(f"保存视频帧错误: {e}")
            return None
    
    def save_final_result(self, image):
        """保存最终检测结果"""
        try:
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            timestamp = int(time.time())
            output_path = output_dir / f"video_detection_result_{timestamp}.jpg"
            
            cv2.imwrite(str(output_path), image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            abs_path = output_path.resolve()
            print(f"✅ 最终检测结果已保存: {abs_path}")
            
            return str(abs_path)
        except Exception as e:
            print(f"保存最终结果错误: {e}")
            return None
    
    def save_batch_result(self, image, file_name):
        """保存批量检测结果"""
        try:
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            output_path = output_dir / file_name
            
            cv2.imwrite(str(output_path), image, [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            abs_path = output_path.resolve()
            return str(abs_path)
        except Exception as e:
            print(f"保存批量结果错误: {e}")
            return None

    def save_result_image(self, image):
        """保存结果图像"""
        try:
            # 检查是否应该保存结果
            if not self.auto_save_results:
                # 如果自动保存关闭，只保存临时文件用于显示
                return self.save_temp_frame_for_display(image, is_result=True)
            
            # 自动保存开启时，保存到output目录
            output_dir = Path("output")
            output_dir.mkdir(exist_ok=True)
            
            timestamp = int(time.time())
            output_path = output_dir / f"detection_result_{timestamp}.jpg"
            
            cv2.imwrite(str(output_path), image)
            
            abs_path = output_path.resolve()
            print(f"✅ 结果图像已生成: {abs_path}")
            print(f"✅ 结果图像已自动保存")
            
            return str(abs_path)
        except Exception as e:
            print(f"保存结果图像错误: {e}")
            return None

    def cleanup_temp_files(self):
        """清理临时文件"""
        try:
            import tempfile
            import os
            import glob
            
            temp_dir = tempfile.gettempdir()
            
            # 清理临时视频文件
            temp_patterns = [
                os.path.join(temp_dir, "temp_video_frame_*.jpg"),
                os.path.join(temp_dir, "temp_video_result_*.jpg")
            ]
            
            for pattern in temp_patterns:
                temp_files = glob.glob(pattern)
                for temp_file in temp_files:
                    try:
                        os.unlink(temp_file)
                        print(f"🗑️ 已清理临时文件: {temp_file}")
                    except:
                        pass
                        
            print("✅ 临时文件清理完成")
        except Exception as e:
            print(f"清理临时文件错误: {e}")
    
    @pyqtSlot(bool)
    def setAutoSaveResults(self, enabled):
        """设置自动保存结果 - QML可调用"""
        self.auto_save_results = enabled
        print(f"自动保存结果设置: {'开启' if enabled else '关闭'}")
    
    @pyqtSlot(result=str)
    def saveCurrentResultManually(self):
        """手动保存当前检测结果 - QML可调用"""
        try:
            # 检查是否在批量处理模式
            if hasattr(self, 'batch_files') and self.batch_files and hasattr(self, 'batch_detection_results') and self.batch_detection_results:
                # 批量处理模式：保存所有检测结果
                saved_files = []
                for i, result_info in enumerate(self.batch_detection_results):
                    try:
                        # 生成文件名
                        file_name = f"batch_detection_{i+1}_{result_info['timestamp']}.jpg"
                        output_path = self.save_batch_result(result_info['annotated_frame'], file_name)
                        if output_path:
                            saved_files.append(output_path)
                            print(f"✅ 批量检测结果 {i+1} 已保存: {output_path}")
                    except Exception as e:
                        print(f"❌ 保存批量检测结果 {i+1} 失败: {e}")
                
                if saved_files:
                    print(f"✅ 批量手动保存完成，共保存 {len(saved_files)} 个文件")
                    return f"批量保存完成，共 {len(saved_files)} 个文件"
                else:
                    print("❌ 批量手动保存失败")
                    return ""
            else:
                # 单文件模式：保存当前检测结果
                if hasattr(self, 'last_annotated_frame') and self.last_annotated_frame is not None:
                    result_path = self.save_final_result(self.last_annotated_frame)
                    if result_path:
                        print(f"✅ 手动保存检测结果成功: {result_path}")
                        return result_path
                    else:
                        print("❌ 手动保存检测结果失败")
                        return ""
                else:
                    print("❌ 没有检测结果可保存")
                    return ""
        except Exception as e:
            print(f"❌ 手动保存检测结果错误: {e}")
            return ""
    
    @pyqtSlot()
    def selectBatchFiles(self):
        """选择批量文件 - QML可调用"""
        try:
            from PyQt5.QtWidgets import QFileDialog
            
            # 创建文件对话框
            file_dialog = QFileDialog()
            file_dialog.setFileMode(QFileDialog.ExistingFiles)
            file_dialog.setNameFilter("图像文件 (*.jpg *.jpeg *.png *.bmp *.tiff);;视频文件 (*.mp4 *.avi *.mov *.mkv);;所有文件 (*)")
            
            if file_dialog.exec_():
                selected_files = file_dialog.selectedFiles()
                if selected_files:
                    # 发送批量文件选择信号
                    self.batchFilesSelected.emit(selected_files)
                    print(f"✅ 选择了 {len(selected_files)} 个文件进行批量处理")
                    return selected_files
            return []
        except Exception as e:
            print(f"❌ 批量文件选择失败: {str(e)}")
            return []
    
    @pyqtSlot(list)
    def processBatchFiles(self, file_paths):
        """处理批量文件 - QML可调用"""
        try:
            print(f"🔄 开始批量处理 {len(file_paths)} 个文件")
            
            # 存储批量文件列表
            self.batch_files = file_paths
            self.current_batch_index = 0
            self.batch_processing_active = True
            
            # 清空之前的批量检测结果
            self.batch_detection_results = []
            
            # 开始处理第一个文件
            self.processNextBatchFile()
            
        except Exception as e:
            print(f"❌ 批量处理失败: {str(e)}")
            self.errorOccurred.emit(f"批量处理失败: {str(e)}")
    
    def processNextBatchFile(self):
        """处理下一个批量文件"""
        try:
            if self.current_batch_index < len(self.batch_files):
                file_path = self.batch_files[self.current_batch_index]
                print(f"📁 处理文件 {self.current_batch_index + 1}/{len(self.batch_files)}: {file_path}")
                
                # 重置进度条为0
                self.videoProgressUpdated.emit(0)
                
                # 发送批量进度更新
                self.batchProgressUpdated.emit(self.current_batch_index, len(self.batch_files))
                
                # 根据文件类型确定检测模式
                if file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                    mode = "video"
                else:
                    mode = "image"
                
                # 设置当前文件路径
                if mode == "image":
                    self.current_image_path = file_path
                    # 发送图像文件选择信号
                    self.imageFileSelected.emit(file_path)
                else:
                    self.current_video_path = file_path
                    # 发送视频文件选择信号
                    self.videoFileSelected.emit(file_path)
                
                # 执行检测
                self.startDetection(mode, self.confidence, self.iou_threshold)
                
            else:
                # 批量处理完成
                print("🎉 批量处理完成")
                self.batchProcessingFinished.emit()
                
        except Exception as e:
            print(f"❌ 处理批量文件失败: {str(e)}")
            self.errorOccurred.emit(f"处理批量文件失败: {str(e)}")
    
    def processNextBatchFileAfterDetection(self):
        """检测完成后处理下一个批量文件"""
        try:
            # 检查是否还在批量处理模式
            if not self.batch_processing_active:
                print("批量处理已停止，不再自动处理下一个文件")
                return
                
            # 增加索引
            self.current_batch_index += 1
            
            if self.current_batch_index < len(self.batch_files):
                # 还有文件需要处理，继续下一个
                self.processNextBatchFile()
            else:
                # 批量处理完成，停止自动处理
                print("🎉 批量处理完成")
                self.batch_processing_active = False
                self.batchProcessingFinished.emit()
                # 停止自动处理，但保持批量模式以便手动切换
                
        except Exception as e:
            print(f"❌ 处理下一个批量文件失败: {str(e)}")
            self.errorOccurred.emit(f"处理下一个批量文件失败: {str(e)}")
    
    @pyqtSlot()
    def nextBatchFile(self):
        """切换到下一个批量文件 - QML可调用"""
        if hasattr(self, 'batch_files') and self.current_batch_index < len(self.batch_files) - 1:
            self.current_batch_index += 1
            self.processNextBatchFile()
    
    @pyqtSlot()
    def previousBatchFile(self):
        """切换到上一个批量文件 - QML可调用"""
        if hasattr(self, 'batch_files') and self.current_batch_index > 0:
            self.current_batch_index -= 1
            self.processNextBatchFile()
    
    @pyqtSlot(result=int)
    def getCurrentBatchIndex(self):
        """获取当前批量文件索引 - QML可调用"""
        return getattr(self, 'current_batch_index', 0)
    
    @pyqtSlot(result=int)
    def getTotalBatchFiles(self):
        """获取批量文件总数 - QML可调用"""
        return len(getattr(self, 'batch_files', []))
    
    

def create_models_directory():
    """创建模型目录结构"""
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    
    # 创建说明文件
    readme_content = """# YOLO模型目录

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
"""
    
    with open(models_dir / "README.md", "w", encoding="utf-8") as f:
        f.write(readme_content)
    
    print("✅ 模型目录结构创建完成")
    print(f"📁 模型目录: {models_dir.absolute()}")

if __name__ == "__main__":
    # 测试后端
    app = QApplication(sys.argv)
    backend = QMLYOLOBackend()
    
    # 创建模型目录
    create_models_directory()
    
    print("QML YOLO后端初始化完成")
    sys.exit(app.exec_())
