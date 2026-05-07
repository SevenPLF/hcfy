# 架构迁移指南

## 📋 迁移概述

本文档说明如何从旧版单一窗口架构迁移到新版双窗口架构。

---

## 🔄 主要变化

### 旧架构（v1.x）

```
FloatingWindow (单一窗口)
├── 显示小猫图标（可切换）
├── 显示翻译内容（可切换）
└── 跟随鼠标移动
```

**特点**：
- 一个窗口处理所有功能
- 小猫和翻译内容在同一窗口切换
- 窗口大小可变（翻译时变大）
- 始终跟随鼠标

### 新架构（v2.0）

```
WindowManager (协调器)
├── CatWindow (小猫图标窗口)
│   ├── 固定 27x27 大小
│   └── 仅作为状态指示器
└── TranslationWindow (翻译结果窗口)
    ├── 独立窗口
    ├── 固定位置显示
    └── 支持关闭操作
```

**特点**：
- 两个独立窗口，职责分离
- 小猫窗口始终跟随鼠标
- 翻译窗口固定位置显示
- 更好的用户体验

---

## 📁 文件变更

### 新增文件

| 文件名 | 说明 | 大小 |
|--------|------|------|
| `cat_window.py` | 小猫图标窗口类 | ~150 行 |
| `translation_window.py` | 翻译结果窗口类 | ~250 行 |
| `window_manager.py` | 窗口管理器类 | ~200 行 |
| `ARCHITECTURE.md` | 架构说明文档 | - |
| `QUICKSTART.md` | 快速入门指南 | - |
| `MIGRATION.md` | 迁移指南（本文档） | - |

### 修改文件

| 文件名 | 修改内容 | 影响范围 |
|--------|----------|----------|
| `main.py` | 整合 WindowManager | 核心逻辑变更 |

### 保留文件

以下文件保持不变，完全兼容：

- `keyboard_listener.py` - 键盘监听
- `translation.py` - 翻译功能
- `models.py` - 数据模型
- `settings.py` - 设置管理
- `gui.py` - 设置窗口
- `tray.py` - 系统托盘
- `history.py` - 历史记录
- `tts.py` - 语音朗读
- `cache.py` - 缓存管理
- `utils.py` - 工具函数

---

## 🔧 代码迁移

### 1. 替换 main.py

**旧代码**（第 29-76 行）：
```python
class FloatingWindow:
    def __init__(self):
        # 初始化主窗口
        self.root = tk.Tk()
        self.root.title("划词翻译")
        
        # 初始化 UI
        self._init_window()
        self._init_ui_components()
        
        # 启动鼠标跟随
        self._start_mouse_follow()
```

**新代码**：
```python
class FloatingWindow:
    def __init__(self):
        # 不创建主窗口，使用 WindowManager
        self.root = tk.Tk()
        self.root.title("划词翻译")
        self.root.withdraw()  # 隐藏主窗口
        
        # 初始化窗口管理器
        self.window_manager = WindowManager(
            cat_icon_path="cat_icon.png",
            opacity=self.settings_manager.get("opacity", 0.5)
        )
        
        # 启动窗口管理器
        self.window_manager.start()
```

### 2. 修改快捷键回调

**旧代码**：
```python
def _on_shortcut_pressed(self, hide: bool = True):
    """快捷键按下回调"""
    if hide:
        self.hide_window()
    else:
        self.show_window()
```

**新代码**：
```python
def _on_shortcut_pressed(self, hide: bool = True):
    """快捷键按下回调"""
    if hide:
        self.window_manager.hide_cat_window()
    else:
        self.window_manager.show_cat_window()
```

### 3. 修改选中内容回调

**旧代码**：
```python
def _on_selection_changed(self, text: str):
    """选中内容变化回调"""
    if text:
        self.root.after(0, self.update_selected_text, text)
        self.root.after(100, lambda: self.show_translation_window(
            self.root.winfo_pointerx(),
            self.root.winfo_pointery()
        ))
```

**新代码**：
```python
def _on_selection_changed(self, text: str):
    """选中内容变化回调"""
    if text:
        self.current_source_text = text
        # 触发翻译
        if text.strip():
            self._translate_text(text.strip())
```

### 4. 添加翻译结果处理

**新增方法**：
```python
def _show_translation_result(self, result: TranslationResult):
    """显示翻译结果窗口"""
    mouse_x, mouse_y = User32.get_cursor_pos()
    
    self.window_manager.show_translation_window(
        source_text=self.current_source_text,
        translation_text=result.text,
        position_x=mouse_x,
        position_y=mouse_y
    )

def _on_translation_window_close(self):
    """翻译窗口关闭回调"""
    self.current_source_text = ""
    self.current_translation = ""
```

### 5. 修改退出方法

**旧代码**：
```python
def exit_app(self, icon=None, item=None):
    """退出应用"""
    self.window_state.running = False
    self.keyboard_listener.stop()
    self.tray_manager.stop()
    self.root.destroy()
```

**新代码**：
```python
def exit_app(self, icon=None, item=None):
    """退出应用"""
    self.window_state.running = False
    self.keyboard_listener.stop()
    self.tray_manager.stop()
    self.window_manager.stop()  # 新增
    self.root.destroy()
```

---

## 🎯 功能对比

### 小猫图标显示

| 功能 | 旧架构 | 新架构 | 说明 |
|------|--------|--------|------|
| 显示/隐藏 | F2 切换 | F2 切换 | 保持不变 |
| 位置 | 鼠标右上角 | 鼠标右上角 (+3, -3) | 更精确 |
| 大小 | 可变 | 固定 27x27 | 新架构 |
| 跟随鼠标 | 是 | 是 | 保持不变 |
| 内容 | 图片/文字 | 图片/文字 | 保持不变 |

### 翻译窗口

| 功能 | 旧架构 | 新架构 | 说明 |
|------|--------|--------|------|
| 触发方式 | 划词后 | 划词后 | 保持不变 |
| 显示位置 | 替换小猫 | 独立窗口 | **重大变化** |
| 位置 | 鼠标位置 | 选中区域下方 | 更智能 |
| 跟随鼠标 | 是 | 否 | **重大变化** |
| 关闭方式 | 双击 | 双击/按钮 | 新增按钮 |
| 关闭后 | 回到小猫 | 回到小猫 | 保持不变 |

---

## 📊 性能对比

| 指标 | 旧架构 | 新架构 | 变化 |
|------|--------|--------|------|
| 内存占用 | ~50MB | ~55MB | +10% |
| CPU 占用 | <1% | <1% | 无变化 |
| 启动时间 | <2s | <2s | 无变化 |
| 翻译延迟 | 相同 | 相同 | 无变化 |
| 窗口切换 | 较快 | 快 | 略快 |

---

## ✅ 测试清单

迁移后请测试以下功能：

### 基本功能
- [ ] 按 F2 显示/隐藏小猫图标
- [ ] 小猫图标跟随鼠标移动
- [ ] 划词后自动翻译
- [ ] 翻译窗口正确显示
- [ ] 翻译窗口位置正确
- [ ] 双击关闭翻译窗口
- [ ] 点击按钮关闭翻译窗口
- [ ] 关闭后小猫图标重新显示

### 设置功能
- [ ] 修改透明度
- [ ] 修改背景颜色
- [ ] 修改字体
- [ ] 修改快捷键
- [ ] 设置保存成功

### 翻译功能
- [ ] 本地翻译正常
- [ ] 百度翻译正常
- [ ] 翻译既复制正常
- [ ] 自动朗读正常（如启用）

### 其他功能
- [ ] 系统托盘菜单正常
- [ ] 历史记录正常
- [ ] TTS 朗读正常
- [ ] 退出应用正常

---

## 🐛 已知问题

### 问题 1：主窗口隐藏导致设置窗口无法打开
**原因**：`self.root.withdraw()` 隐藏了主窗口
**解决**：设置窗口使用 `Toplevel`，不依赖主窗口

### 问题 2：翻译窗口位置偏移
**原因**：多显示器配置
**解决**：`_smart_position` 方法已支持多显示器

### 问题 3：小猫图标闪烁
**原因**：鼠标跟随线程更新频率过高
**解决**：已调整为 10ms 间隔

---

## 🔙 回滚方案

如需回滚到旧架构：

1. 备份新文件：
   ```bash
   copy cat_window.py cat_window.py.bak
   copy translation_window.py translation_window.py.bak
   copy window_manager.py window_manager.py.bak
   ```

2. 恢复旧版 `main.py`：
   ```bash
   git checkout HEAD -- main.py
   ```

3. 或使用备份：
   ```bash
   copy main.py.bak main.py
   ```

---

## 📞 获取帮助

如有问题，请查看：

1. **架构文档**：`ARCHITECTURE.md`
2. **快速入门**：`QUICKSTART.md`
3. **源代码**：
   - `window_manager.py` - 窗口管理逻辑
   - `cat_window.py` - 小猫窗口实现
   - `translation_window.py` - 翻译窗口实现

---

**迁移愉快！** 🚀
