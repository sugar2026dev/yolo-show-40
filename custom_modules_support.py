# -*- coding: utf-8 -*-
"""
自定义模块支持系统
支持用户自定义的Conv和C3k2检测头
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from ultralytics.nn.modules import Conv, C3
from ultralytics.nn.tasks import parse_model

# 定义autopad函数（兼容不同ultralytics版本）
def autopad(k, p=None, d=1):
    """自动计算填充大小"""
    if d > 1:
        k = d * (k - 1) + 1 if isinstance(k, int) else [d * (x - 1) + 1 for x in k]
    if p is None:
        p = k // 2 if isinstance(k, int) else [x // 2 for x in k]
    return p

class CustomConv(nn.Module):
    """
    自定义Conv模块
    替换原始的Conv模块
    """
    def __init__(self, c1, c2, k=1, s=1, p=None, g=1, d=1, act=True):
        super().__init__()
        self.conv = nn.Conv2d(c1, c2, k, s, autopad(k, p, d), groups=g, dilation=d, bias=False)
        self.bn = nn.BatchNorm2d(c2)
        self.act = nn.SiLU() if act is True else (act if isinstance(act, nn.Module) else nn.Identity())

    def forward(self, x):
        return self.act(self.bn(self.conv(x)))

class CustomC3k2(nn.Module):
    """
    自定义C3k2模块
    替换原始的C3模块
    """
    def __init__(self, c1, c2, n=1, shortcut=True, g=1, e=0.5):
        super().__init__()
        c_ = int(c2 * e)
        self.cv1 = CustomConv(c1, c_, 1, 1)
        self.cv2 = CustomConv(c1, c_, 1, 1)
        self.cv3 = CustomConv(2 * c_, c2, 1)
        self.m = nn.Sequential(*(CustomBottleneck(c_, c_, shortcut, g, e=1.0) for _ in range(n)))

    def forward(self, x):
        return self.cv3(torch.cat((self.m(self.cv1(x)), self.cv2(x)), 1))

class CustomBottleneck(nn.Module):
    """
    自定义Bottleneck模块
    用于C3k2模块内部
    """
    def __init__(self, c1, c2, shortcut=True, g=1, e=0.5):
        super().__init__()
        c_ = int(c2 * e)
        self.cv1 = CustomConv(c1, c_, 1, 1)
        self.cv2 = CustomConv(c_, c2, 3, 1, g=g)
        self.add = shortcut and c1 == c2

    def forward(self, x):
        return x + self.cv2(self.cv1(x)) if self.add else self.cv2(self.cv1(x))

# 注册自定义模块到ultralytics
def register_custom_modules():
    """注册自定义模块到ultralytics系统"""
    try:
        # 尝试导入ultralytics的模块注册系统
        from ultralytics.nn.modules import register_module
        
        # 注册自定义模块
        register_module('CustomConv', CustomConv)
        register_module('CustomC3k2', CustomC3k2)
        register_module('CustomBottleneck', CustomBottleneck)
        
        print("✓ 自定义模块注册成功")
        return True
        
    except ImportError:
        print("✗ 无法导入ultralytics模块注册系统")
        return False
    except Exception as e:
        print(f"✗ 模块注册失败: {e}")
        return False

def create_custom_model_yaml():
    """创建支持自定义模块的模型YAML配置"""
    yaml_content = """
# YOLOv11 with custom modules
backbone:
  # [from, repeats, module, args]
  - [-1, 1, CustomConv, [64, 3, 2]]  # P1/2
  - [-1, 1, CustomConv, [128, 3, 2]]  # P2/4
  - [-1, 2, CustomC3k2, [128, True]]
  - [-1, 1, CustomConv, [256, 3, 2]]  # P3/8
  - [-1, 2, CustomC3k2, [256, True]]
  - [-1, 1, CustomConv, [512, 3, 2]]  # P4/16
  - [-1, 2, CustomC3k2, [512, True]]
  - [-1, 1, CustomConv, [1024, 3, 2]]  # P5/32
  - [-1, 2, CustomC3k2, [1024, True]]

head:
  - [-1, 1, CustomConv, [512, 1, 1]]
  - [-1, 1, nn.Upsample, [None, 2, 'nearest']]
  - [[-1, 6], 1, torch.cat, [1]]
  - [-1, 1, CustomC3k2, [512, False]]
  - [-1, 1, CustomConv, [256, 1, 1]]
  - [-1, 1, nn.Upsample, [None, 2, 'nearest']]
  - [[-1, 4], 1, torch.cat, [1]]
  - [-1, 1, CustomC3k2, [256, False]]
  - [-1, 1, CustomConv, [256, 3, 2]]
  - [[-1, 14], 1, torch.cat, [1]]
  - [-1, 1, CustomC3k2, [512, False]]
  - [-1, 1, CustomConv, [512, 3, 2]]
  - [[-1, 10], 1, torch.cat, [1]]
  - [-1, 1, CustomC3k2, [1024, False]]
  - [[17, 20, 23], 1, Detect, [nc, anchors]]  # Detect(P3, P4, P5)
"""
    return yaml_content

def patch_ultralytics():
    """修补ultralytics以支持自定义模块"""
    try:
        # 修补ultralytics的模块解析
        import ultralytics.nn.tasks as tasks
        
        # 保存原始函数
        original_parse_model = tasks.parse_model
        
        def patched_parse_model(d, ch, verbose=True):
            # 添加自定义模块支持
            custom_modules = {
                'CustomConv': CustomConv,
                'CustomC3k2': CustomC3k2,
                'CustomBottleneck': CustomBottleneck,
            }
            
            # 将自定义模块添加到全局命名空间
            import builtins
            for name, module in custom_modules.items():
                setattr(builtins, name, module)
            
            # 调用原始函数
            return original_parse_model(d, ch, verbose)
        
        # 替换函数
        tasks.parse_model = patched_parse_model
        
        print("✓ ultralytics修补成功")
        return True
        
    except Exception as e:
        print(f"✗ ultralytics修补失败: {e}")
        return False

def load_custom_model(model_path):
    """加载自定义模型"""
    try:
        # 注册自定义模块
        register_custom_modules()
        
        # 修补ultralytics
        patch_ultralytics()
        
        # 加载模型
        from ultralytics import YOLO
        model = YOLO(model_path)
        
        print("✓ 自定义模型加载成功")
        return model
        
    except Exception as e:
        print(f"✗ 自定义模型加载失败: {e}")
        return None

if __name__ == "__main__":
    # 测试自定义模块支持
    print("测试自定义模块支持...")
    
    # 注册模块
    register_custom_modules()
    
    # 修补ultralytics
    patch_ultralytics()
    
    print("自定义模块支持系统就绪")
