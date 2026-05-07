# 划词翻译 (HCFY)

> 🚀 轻量级、便捷的 Windows 划词翻译工具

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org)
[![Tkinter](https://img.shields.io/badge/tkinter-builtin-green.svg)](https://docs.python.org/3/library/tkinter.html)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## ✨ 特性亮点

- 🌐 **网络翻译**：集成百度翻译 API，快速准确
- 🖱️ **悬浮窗设计**：小猫图标跟随鼠标，透明背景
- ⚡ **快速响应**：双击触发翻译，即时显示结果
- 💾 **历史记录**：本地 SQLite 存储翻译历史
- 📋 **一键复制**：快速复制翻译结果到剪贴板
- 🎛️ **系统托盘**：常驻后台，随时可用

---

## 🚀 快速开始

### 前置要求

1. **Python 环境**
   ```bash
   # 确保 Python 版本 >= 3.8
   python --version
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **百度翻译 API 配置**
   - 访问 [百度翻译开放平台](https://fanyi-api.baidu.com/)
   - 注册账号并创建应用，获取 App ID 和 App Key

### 运行项目

```bash
# 克隆项目
git clone <your-repo-url>
cd hcfy

# 安装依赖
pip install -r requirements.txt

# 运行项目
python main.py
```

### 打包发布

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包（带终端）
pyinstaller translate.spec

# 产物位置
dist/translate.exe
```

---

## 📁 项目结构

```
hcfy/
├── main.py                    # 应用入口
├── gui.py                     # GUI 主界面
├── tray.py                    # 系统托盘
├── translation.py             # 翻译服务
├── settings.py                # 设置管理
├── models.py                  # 数据模型
├── translate.spec             # PyInstaller 配置
├── requirements.txt           # 依赖列表
├── cat_icon.png               # 应用图标
└── README.md                  # 本文件
```

---

## 🎯 核心功能

### 已实现功能

- ✅ **双击触发翻译**：双击选中的文本自动翻译
- ✅ **百度翻译 API**：使用百度翻译进行文本翻译
- ✅ **悬浮窗显示**：小猫图标跟随鼠标，显示翻译结果
- ✅ **历史记录**：本地 SQLite 存储，支持查看历史翻译
- ✅ **系统托盘**：常驻后台，支持快捷操作
- ✅ **设置配置**：支持配置百度翻译 API 密钥

### 技术实现

| 功能 | 技术栈 | 实现文件 |
|------|--------|----------|
| GUI | Tkinter | `gui.py` |
| 系统托盘 | pystray | `tray.py` |
| HTTP 客户端 | requests | `translation.py` |
| 数据库 | SQLite | `settings.py` |
| 剪贴板 | pyperclip | `gui.py` |

---

## ⚙️ 配置说明

### 百度翻译 API 配置

1. 点击系统托盘的小猫图标
2. 选择"设置"
3. 在设置界面中输入 App ID 和 App Key
4. 点击"保存"

### 数据库位置

SQLite 数据库默认位置：
```
%APPDATA%/hcfy/settings.db
```

---

## 🧪 测试

```bash
# 运行测试
python -m pytest

# 测试 API 配置
python test_api_config.py
```

---

## 📚 文档索引

| 文档 | 说明 |
|------|------|
| [README.md](README.md) | 项目说明文档 |

---

## ⚠️ 常见问题

### Q: 运行报错？

**A**: 确保安装了所有依赖
```bash
pip install -r requirements.txt
```

### Q: 翻译失败？

**A**: 检查百度翻译 API 配置
- 确保 App ID 和 App Key 正确
- 确保网络连接正常
- 检查 API 调用配额

### Q: 悬浮窗不显示？

**A**: 检查日志输出
```bash
python main.py
```

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 开源协议

MIT License - 详见 LICENSE 文件

---

## 🙏 致谢

- [Tkinter](https://docs.python.org/3/library/tkinter.html) - Python 内置 GUI 框架
- [requests](https://requests.readthedocs.io/) - HTTP 客户端库
- [pystray](https://pystray.readthedocs.io/) - 系统托盘库
- [百度翻译 API](https://fanyi-api.baidu.com/) - 翻译服务

---

**最后更新**: 2026-03-16  
**当前版本**: v1.0.0  
**开发状态**: ✅ 开发中

---

<div align="center">

**🎉 划词翻译 - 让跨语言阅读如此简单！**

⭐ 如果这个项目对你有帮助，请给一个 Star 支持！

</div>