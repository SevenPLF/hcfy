# 划词翻译 - 新架构说明文档

## 📋 产品形态重新设计

### 核心变化

本次重构将原来的单一悬浮窗拆分为**两个独立窗口**：

1. **小猫图标窗口**（CatWindow）- 状态指示器
2. **翻译结果窗口**（TranslationWindow）- 翻译结果展示

---

## 🎯 新架构设计

### 1. 窗口组件

#### 小猫图标窗口（CatWindow）
- **位置**：鼠标右上角（向右偏移 3px，向上偏移 3px）
- **大小**：固定 27x27 像素
- **行为**：
  - 按 F2 显示/隐藏
  - 只显示小猫图片，不变化
  - 始终跟随鼠标移动
  - 作为应用状态指示器

#### 翻译结果窗口（TranslationWindow）
- **触发**：当选中内容并获取到翻译结果时
- **位置**：选中内容下方（固定位置，不跟随鼠标）
- **内容**：
  - 原文（浅蓝色背景）
  - 译文（浅绿色背景）
  - 关闭按钮
- **行为**：
  - 翻译完成时自动显示
  - 显示后固定位置
  - 支持双击或点击关闭按钮关闭
  - 关闭后回到小猫图标状态

### 2. 窗口管理器（WindowManager）

负责协调两个窗口的生命周期：
- 管理小猫窗口的显示/隐藏
- 管理翻译窗口的显示/隐藏
- 处理窗口间的状态切换
- 提供鼠标跟随功能

---

## 📁 文件结构

```
hcfy/
├── main.py                  # 主程序入口
├── cat_window.py            # 小猫图标窗口类
├── translation_window.py    # 翻译结果窗口类
├── window_manager.py        # 窗口管理器类
├── keyboard_listener.py     # 键盘监听器
├── translation.py           # 翻译功能
├── models.py                # 数据模型
├── settings.py              # 设置管理
├── gui.py                   # GUI 组件（设置窗口等）
├── tray.py                  # 系统托盘
├── history.py               # 历史记录
├── tts.py                   # 语音朗读
└── cache.py                 # 缓存管理
```

---

## 🔄 工作流程

### 完整用户旅程

```
1. 启动应用
   ↓
2. 按 F2 → 显示小猫图标在鼠标右上角（27x27）
   ↓
3. 移动鼠标 → 小猫图标跟随移动（偏移 3px）
   ↓
4. 划词选择文字 → 触发翻译
   ↓
5. 翻译完成 → 在选中区域下方显示翻译窗口
   ↓
6. 查看翻译 → 翻译窗口固定不动
   ↓
7. 关闭翻译（双击或点击关闭按钮）
   ↓
8. 回到小猫图标状态
```

### 状态转换图

```
[隐藏状态]
    ↓ F2
[小猫图标显示] ←---+
    ↓ 划词翻译      |
[翻译窗口显示] ---+ 关闭
                  ↓
            [小猫图标显示]
```

---

## 🛠️ 技术实现细节

### CatWindow 类

```python
class CatWindow:
    """小猫图标窗口类（状态指示器）"""
    
    def __init__(self, icon_path: str = "cat_icon.png"):
        # 创建 27x27 固定大小窗口
        # 设置无边框、置顶
        # 加载图标
    
    def show(self, x, y):
        # 显示在鼠标右上角（x+3, y-3）
    
    def update_position(self, x, y):
        # 跟随鼠标移动
    
    def hide(self):
        # 隐藏窗口
```

### TranslationWindow 类

```python
class TranslationWindow:
    """翻译结果窗口类（独立悬浮窗）"""
    
    def __init__(self, opacity: float = 0.9):
        # 创建独立窗口
        # 初始化 UI 组件（原文、译文、关闭按钮）
        # 绑定双击和拖拽事件
    
    def show(self, x, y, source_text, translation_text):
        # 智能定位（在选中区域下方）
        # 显示翻译内容
    
    def hide(self):
        # 隐藏窗口
    
    def _smart_position(self, mouse_x, mouse_y):
        # 智能定位算法（支持多显示器）
```

### WindowManager 类

```python
class WindowManager:
    """窗口管理器类"""
    
    def __init__(self, cat_icon_path, opacity):
        # 创建 CatWindow 和 TranslationWindow
        # 设置回调函数
    
    def start(self):
        # 启动鼠标跟随线程
    
    def show_cat_window(self):
        # 显示小猫窗口
    
    def show_translation_window(self, source_text, translation_text, x, y):
        # 显示翻译窗口
    
    def toggle_windows(self):
        # 切换窗口状态（用于 F2）
```

---

## 🎨 UI 设计

### 小猫窗口
- **尺寸**：27x27 像素
- **内容**：小猫图标（或文字🐱）
- **背景**：透明
- **透明度**：0.5（可配置）

### 翻译窗口
- **尺寸**：宽度 400px，高度自适应（80-500px）
- **原文区域**：
  - 背景色：#E3F2FD（浅蓝色）
  - 字体色：#0D47A1（深蓝色）
- **译文区域**：
  - 背景色：#E8F5E9（浅绿色）
  - 字体色：#1B5E20（深绿色）
- **关闭按钮**：
  - 背景色：#f44336（红色）
  - 文字：✕ 关闭 (双击或点击)

---

## ⚙️ 配置选项

### 可通过设置调整的选项

1. **小猫窗口**
   - 透明度（`opacity`）
   - 图标路径（`cat_icon_path`）

2. **翻译窗口**
   - 透明度（默认 0.9）
   - 字体（`font_family`, `font_size`, `font_bold`）
   - 背景颜色（`bg_color`）

---

## 📝 使用指南

### 基本操作

1. **启动应用**
   ```bash
   python main.py
   ```

2. **显示/隐藏小猫图标**
   - 按 `F2` 显示小猫图标
   - 再按 `F2` 隐藏

3. **划词翻译**
   - 确保小猫图标显示
   - 用鼠标选中文字
   - 翻译窗口自动显示

4. **关闭翻译窗口**
   - 双击翻译窗口
   - 或点击关闭按钮

### 高级功能

- **拖拽翻译窗口**：点击并拖动可移动位置
- **翻译既复制**：翻译结果自动复制到剪贴板
- **自动朗读**：翻译完成后自动朗读（需配置）

---

## 🔧 开发指南

### 添加新功能

1. **修改小猫窗口**
   - 编辑 `cat_window.py`
   - 无需修改其他文件

2. **修改翻译窗口**
   - 编辑 `translation_window.py`
   - 可添加新按钮、新样式

3. **修改窗口管理逻辑**
   - 编辑 `window_manager.py`
   - 添加新的窗口交互逻辑

### 调试技巧

```python
# 启用调试日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 在 WindowManager 中添加日志
print(f"小猫窗口状态：{self.cat_visible}")
print(f"翻译窗口状态：{self.translation_visible}")
```

---

## 🐛 已知问题与解决方案

### 问题 1：小猫图标不跟随鼠标
**原因**：鼠标跟随线程未启动
**解决**：检查 `window_manager.start()` 是否调用

### 问题 2：翻译窗口位置不对
**原因**：多显示器配置
**解决**：`_smart_position` 方法已支持多显示器

### 问题 3：图标加载失败
**原因**：图片文件不存在
**解决**：使用文字🐱代替

---

## 📊 性能优化

### 内存管理
- 小猫窗口使用固定大小，内存占用极低
- 翻译窗口按需创建，关闭后隐藏

### CPU 使用
- 鼠标跟随线程使用 10ms 间隔，CPU 占用<1%
- 翻译窗口不跟随鼠标，无额外开销

---

## 🚀 未来扩展

### 可能的功能增强

1. **小猫图标动画**
   - 添加眨眼、摇头等动画效果

2. **翻译窗口主题**
   - 支持多种配色方案

3. **窗口透明度渐变**
   - 鼠标悬停时透明度变化

4. **快捷操作**
   - 翻译窗口上添加"复制"、"收藏"按钮

---

## 📞 技术支持

如有问题，请查看：
- 主程序：`main.py`
- 窗口管理：`window_manager.py`
- 小猫窗口：`cat_window.py`
- 翻译窗口：`translation_window.py`

---

**版本**：v2.0（新架构）
**更新日期**：2026-03-10
