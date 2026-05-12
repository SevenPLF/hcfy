"""
OCR服务模块
负责文字识别功能，支持本地PaddleOCR和在线百度OCR API
"""
from typing import Tuple, Optional
from PIL import Image
import numpy as np
import base64
import io


class OCRService:
    """
    OCR服务类
    
    支持多种OCR引擎：
    1. PaddleOCR（本地，默认）
    2. 百度OCR API（在线，备选）
    3. 模拟模式（用于测试）
    """
    
    def __init__(self, settings_manager):
        """
        初始化OCR服务
        
        Args:
            settings_manager: 设置管理器实例
        """
        self.settings_manager = settings_manager
        self.ocr_engine = None
        self.engine_name = "未初始化"
        
        # 初始化OCR引擎
        self._init_ocr_engine()
    
    def _init_ocr_engine(self):
        """初始化OCR引擎"""
        # 获取OCR引擎类型
        ocr_engine_type = self.settings_manager.get("ocr_engine", "paddleocr")
        
        if ocr_engine_type == "paddleocr":
            self._init_paddleocr()
        elif ocr_engine_type == "baidu_ocr":
            self._init_baidu_ocr()
        elif ocr_engine_type == "mock":
            self._init_mock_ocr()
        else:
            print(f"未知的OCR引擎类型：{ocr_engine_type}，尝试使用PaddleOCR")
            self._init_paddleocr()
    
    def _init_paddleocr(self):
        """初始化PaddleOCR引擎"""
        try:
            from paddleocr import PaddleOCR
            
            # 获取PaddleOCR配置
            use_angle_cls = self.settings_manager.get("paddleocr_use_angle_cls", True)
            lang = self.settings_manager.get("paddleocr_lang", "ch")
            use_gpu = self.settings_manager.get("paddleocr_use_gpu", False)
            
            # 创建PaddleOCR实例
            self.ocr_engine = PaddleOCR(
                use_angle_cls=use_angle_cls,
                lang=lang,
                use_gpu=use_gpu,
                show_log=False
            )
            
            self.engine_name = "PaddleOCR"
            print(f"PaddleOCR初始化成功（语言：{lang}，GPU：{use_gpu}）")
            
        except ImportError:
            print("PaddleOCR未安装，将使用模拟模式")
            self._init_mock_ocr()
        except Exception as e:
            print(f"PaddleOCR初始化失败：{e}，将使用模拟模式")
            self._init_mock_ocr()
    
    def _init_baidu_ocr(self):
        """初始化百度OCR API"""
        try:
            # 获取百度OCR配置
            app_id = self.settings_manager.get("baidu_ocr_app_id", "")
            api_key = self.settings_manager.get("baidu_ocr_api_key", "")
            secret_key = self.settings_manager.get("baidu_ocr_secret_key", "")
            
            if not api_key or not secret_key:
                print("百度OCR API密钥未配置，将使用模拟模式")
                self._init_mock_ocr()
                return
            
            # 百度OCR API配置（暂不实现，使用占位符）
            self.ocr_engine = {
                "type": "baidu_ocr",
                "app_id": app_id,
                "api_key": api_key,
                "secret_key": secret_key
            }
            
            self.engine_name = "百度OCR"
            print("百度OCR配置成功")
            
        except Exception as e:
            print(f"百度OCR初始化失败：{e}，将使用模拟模式")
            self._init_mock_ocr()
    
    def _init_mock_ocr(self):
        """初始化模拟OCR引擎（用于测试）"""
        self.ocr_engine = {"type": "mock"}
        self.engine_name = "模拟OCR"
        print("已切换到模拟OCR模式（用于测试）")
    
    def recognize_text(self, image: Image.Image) -> Tuple[bool, str]:
        """
        识别图片中的文字
        
        Args:
            image: PIL图像对象
            
        Returns:
            (是否成功, 识别结果或错误信息)
        """
        if not self.ocr_engine:
            return False, "OCR引擎未初始化"
        
        try:
            # 图像预处理
            processed_image = self._preprocess_image(image)
            
            # 根据引擎类型调用不同的识别方法
            if self.engine_name == "PaddleOCR":
                return self._recognize_with_paddleocr(processed_image)
            elif self.engine_name == "百度OCR":
                return self._recognize_with_baidu_ocr(processed_image)
            elif self.engine_name == "模拟OCR":
                return self._recognize_with_mock(processed_image)
            else:
                return False, "未知的OCR引擎"
                
        except Exception as e:
            return False, f"OCR识别失败：{e}"
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        图像预处理
        
        Args:
            image: 原始图像
            
        Returns:
            处理后的图像
        """
        try:
            # 转换为RGB模式（如果需要）
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # 可以添加更多预处理步骤：
            # - 图像增强
            # - 去噪
            # - 二值化
            # - 旋转校正
            
            return image
            
        except Exception as e:
            print(f"图像预处理失败：{e}")
            return image
    
    def _recognize_with_paddleocr(self, image: Image.Image) -> Tuple[bool, str]:
        """
        使用PaddleOCR识别文字
        
        Args:
            image: PIL图像对象
            
        Returns:
            (是否成功, 识别结果或错误信息)
        """
        try:
            # 将PIL图像转换为numpy数组
            img_array = np.array(image)
            
            # 执行OCR识别
            result = self.ocr_engine.ocr(img_array, cls=True)
            
            # 解析结果
            if not result or not result[0]:
                return True, ""  # 识别成功但没有文字
            
            # 提取文字内容
            text_lines = []
            for line in result[0]:
                if line and len(line) >= 2:
                    text = line[1][0]  # 获取识别的文字
                    text_lines.append(text)
            
            # 合并所有文字行
            recognized_text = "\n".join(text_lines)
            
            print(f"PaddleOCR识别成功，共{len(text_lines)}行文字")
            return True, recognized_text
            
        except Exception as e:
            return False, f"PaddleOCR识别失败：{e}"
    
    def _recognize_with_baidu_ocr(self, image: Image.Image) -> Tuple[bool, str]:
        """
        使用百度OCR API识别文字
        
        Args:
            image: PIL图像对象
            
        Returns:
            (是否成功, 识别结果或错误信息)
        """
        try:
            # TODO: 实现百度OCR API调用
            # 这里暂时返回模拟结果
            return self._recognize_with_mock(image)
            
        except Exception as e:
            return False, f"百度OCR识别失败：{e}"
    
    def _recognize_with_mock(self, image: Image.Image) -> Tuple[bool, str]:
        """
        使用模拟OCR识别文字（用于测试）
        
        Args:
            image: PIL图像对象
            
        Returns:
            (是否成功, 识别结果或错误信息)
        """
        try:
            # 获取图像尺寸信息
            width, height = image.size
            
            # 生成模拟识别结果
            # 根据图像尺寸生成不同的模拟文本
            if width > 300 and height > 100:
                # 较大的图像，返回一段英文文本
                mock_text = "Hello, this is a sample text from screenshot.\n" \
                           "这是一段从截图中识别的示例文字。\n" \
                           "Welcome to the screenshot translation feature!"
            else:
                # 较小的图像，返回简短文本
                mock_text = "Sample text for testing"
            
            print(f"模拟OCR识别成功，图像尺寸：{width}x{height}")
            return True, mock_text
            
        except Exception as e:
            return False, f"模拟OCR识别失败：{e}"
    
    def get_engine_name(self) -> str:
        """
        获取当前使用的OCR引擎名称
        
        Returns:
            OCR引擎名称
        """
        return self.engine_name
    
    def is_ready(self) -> bool:
        """
        检查OCR引擎是否就绪
        
        Returns:
            OCR引擎是否就绪
        """
        return self.ocr_engine is not None


if __name__ == "__main__":
    # 测试代码
    print("=== OCR服务测试 ===")
    
    # 模拟设置管理器
    class MockSettingsManager:
        def get(self, key, default=None):
            defaults = {
                "ocr_engine": "paddleocr",
                "paddleocr_use_angle_cls": True,
                "paddleocr_lang": "ch",
                "paddleocr_use_gpu": False
            }
            return defaults.get(key, default)
    
    settings_manager = MockSettingsManager()
    ocr_service = OCRService(settings_manager)
    
    print(f"\nOCR引擎：{ocr_service.get_engine_name()}")
    print(f"引擎就绪：{ocr_service.is_ready()}")
    
    if ocr_service.is_ready():
        # 测试识别（需要实际图片）
        print("\n提示：请准备一张包含文字的图片进行测试")
        # from PIL import Image
        # image = Image.open("test_image.png")
        # success, text = ocr_service.recognize_text(image)
        # print(f"识别结果：{text}")
    
    print("\n=== 测试完成 ===")
