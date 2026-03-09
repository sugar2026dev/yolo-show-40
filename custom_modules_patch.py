# -*- coding: utf-8 -*-
"""
自定义模块补丁
解决ultralytics.nn.Addmodules问题
"""

import os
import torch
import torch.nn as nn
import sys
from pathlib import Path

def create_custom_modules():
    """创建自定义模块"""
    
    # 定义autopad函数
    def autopad(k, p=None, d=1):
        """自动计算填充大小"""
        if d > 1:
            k = d * (k - 1) + 1 if isinstance(k, int) else [d * (x - 1) + 1 for x in k]
        if p is None:
            p = k // 2 if isinstance(k, int) else [x // 2 for x in k]
        return p

    class CustomConv(nn.Module):
        """自定义Conv模块"""
        def __init__(self, c1, c2, k=1, s=1, p=None, g=1, d=1, act=True):
            super().__init__()
            self.conv = nn.Conv2d(c1, c2, k, s, autopad(k, p, d), groups=g, dilation=d, bias=False)
            self.bn = nn.BatchNorm2d(c2)
            self.act = nn.SiLU() if act is True else (act if isinstance(act, nn.Module) else nn.Identity())

        def forward(self, x):
            return self.act(self.bn(self.conv(x)))

    class CustomC3k2(nn.Module):
        """自定义C3k2模块"""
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
        """自定义Bottleneck模块"""
        def __init__(self, c1, c2, shortcut=True, g=1, e=0.5):
            super().__init__()
            c_ = int(c2 * e)
            self.cv1 = CustomConv(c1, c_, 1, 1)
            self.cv2 = CustomConv(c_, c2, 3, 1, g=g)
            self.add = shortcut and c1 == c2

        def forward(self, x):
            return x + self.cv2(self.cv1(x)) if self.add else self.cv2(self.cv1(x))

    return CustomConv, CustomC3k2, CustomBottleneck

def patch_ultralytics():
    """修补ultralytics以支持自定义模块"""
    try:
        # 创建自定义模块
        CustomConv, CustomC3k2, CustomBottleneck = create_custom_modules()
        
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
                'Conv': CustomConv,  # 别名支持
                'C3k2': CustomC3k2,  # 别名支持
            }
            
            # 将自定义模块添加到全局命名空间
            import builtins
            for name, module in custom_modules.items():
                setattr(builtins, name, module)
            
            # 调用原始函数
            return original_parse_model(d, ch, verbose)
        
        # 替换函数
        tasks.parse_model = patched_parse_model
        
        print("✅ ultralytics修补成功，支持自定义模型")
        return True
        
    except Exception as e:
        print(f"❌ ultralytics修补失败: {e}")
        return False

def create_addmodules_module():
    """创建Addmodules模块"""
    try:
        # 创建自定义模块
        CustomConv, CustomC3k2, CustomBottleneck = create_custom_modules()
        
        # 创建Addmodules类
        class Addmodules:
            """自定义模块注册器"""
            
            @staticmethod
            def register_module(name, module_class):
                """注册模块"""
                pass
            
            @staticmethod
            def get_module(name):
                """获取模块"""
                modules = {
                    'CustomConv': CustomConv,
                    'CustomC3k2': CustomC3k2,
                    'CustomBottleneck': CustomBottleneck,
                }
                return modules.get(name)
        
        # 创建ultralytics.nn模块
        import ultralytics.nn as nn_module
        
        # 添加Addmodules到ultralytics.nn
        nn_module.Addmodules = Addmodules
        
        print("✅ Addmodules模块创建成功")
        return True
        
    except Exception as e:
        print(f"❌ Addmodules模块创建失败: {e}")
        return False

def safe_load_model(model_path):
    """安全加载模型，处理自定义模块问题"""
    # 检查输入参数
    if not model_path or not model_path.strip():
        print("❌ 模型路径为空")
        return None
    
    if not os.path.exists(model_path):
        print(f"❌ 模型文件不存在: {model_path}")
        return None
    
    try:
        # 先尝试修补ultralytics
        patch_ultralytics()
        create_addmodules_module()
        
        # 加载模型
        from ultralytics import YOLO
        model = YOLO(model_path)
        
        print(f"✅ 模型加载成功: {model_path}")
        return model
        
    except Exception as e:
        print(f"❌ 模型加载失败: {e}")
        print("💡 请检查模型文件是否完整，或尝试重新下载模型")
        return None

if __name__ == "__main__":
    # 测试自定义模块
    print("测试自定义模块支持...")
    patch_ultralytics()
    create_addmodules_module()
    print("自定义模块支持系统就绪")

