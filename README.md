# Design2Qt

[English](#english) | [中文](#中文)

---

## English

### Introduction

Design2Qt is a Claude Code skill that automatically converts Vue/CSS web designs to Qt QWidget UI files (.ui). It intelligently analyzes CSS layouts, detects page types (main interface vs dialogs), and generates production-ready Qt UI files with proper layouts, styling, and resource files.

### Features

- **Automatic Layout Detection**: Analyzes CSS flex layouts and converts to Qt layouts (QHBoxLayout, QVBoxLayout, QGridLayout)
- **Page Type Detection**: Automatically detects dialogs (with overlay backgrounds) vs main interfaces
- **Icon/Image Support**: Generates Qt resource files (.qrc) and includes image references in UI
- **Smart Color Mapping**: Maps status text colors (red for errors, green for success, etc.)
- **Build File Generation**: Generates CMakeLists.txt and .pro files for easy compilation

### Installation

#### Prerequisites

- Python 3.8+
- Claude Code CLI

#### Install the Skill

1. Clone or download this repository:
```bash
git clone https://github.com/lrm2017/Design2Qt.git
```

2. Copy the skill to your Claude Code skills directory:
```bash
# Linux/macOS
cp -r Design2Qt/skills/design-to-qt ~/.claude/skills/

# Or create a symlink
ln -s $(pwd)/Design2Qt/skills/design-to-qt ~/.claude/skills/design-to-qt
```

3. Restart Claude Code or reload skills.

### Usage

In Claude Code, use the skill to convert Vue designs:

```
Convert the Vue design at path/to/design/index.vue to Qt UI
```

Or use the Python script directly:

```bash
python skills/design-to-qt/lib/transform.py path/to/index.vue -o output.ui
```

### Input Format

The tool expects a Vue project structure:
```
design_folder/
├── index.vue          # Vue template file
└── assets/
    ├── index.css      # CSS styles
    └── img/           # Image assets
        ├── icon1.png
        └── icon2.png
```

### Output Files

For a **main interface**:
```
output_folder/
├── index.ui           # Qt UI file
├── CMakeLists.txt     # CMake build file
└── resources.qrc      # Qt resource file
```

For a **dialog** (auto-detected):
```
output_folder/
├── dialog.ui          # Qt Dialog UI file
└── resources.qrc      # Qt resource file
```

### Configuration

Screen dimensions can be configured:
```bash
python transform.py input.vue --width 1024 --height 600
```

### License

MIT License

---

## 中文

### 简介

Design2Qt 是一个 Claude Code 技能，可自动将 Vue/CSS 网页设计转换为 Qt QWidget UI 文件（.ui）。它能智能分析 CSS 布局，检测页面类型（主界面 vs 弹窗），并生成包含正确布局、样式和资源文件的 Qt UI 文件。

### 功能特点

- **自动布局检测**：分析 CSS flex 布局并转换为 Qt 布局（QHBoxLayout、QVBoxLayout、QGridLayout）
- **页面类型检测**：自动检测弹窗（带遮罩层背景）和主界面
- **图标/图片支持**：生成 Qt 资源文件（.qrc）并在 UI 中引用图片
- **智能颜色映射**：映射状态文本颜色（红色表示错误，绿色表示成功等）
- **构建文件生成**：生成 CMakeLists.txt 和 .pro 文件便于编译

### 安装

#### 前置要求

- Python 3.8+
- Claude Code CLI

#### 安装技能

1. 克隆或下载此仓库：
```bash
git clone https://github.com/lrm2017/Design2Qt.git
```

2. 将技能复制到 Claude Code 技能目录：
```bash
# Linux/macOS
cp -r Design2Qt/skills/design-to-qt ~/.claude/skills/

# 或创建符号链接
ln -s $(pwd)/Design2Qt/skills/design-to-qt ~/.claude/skills/design-to-qt
```

3. 重启 Claude Code 或重新加载技能。

### 使用方法

在 Claude Code 中使用技能转换 Vue 设计：

```
将 path/to/design/index.vue 的 Vue 设计转换为 Qt UI
```

或直接使用 Python 脚本：

```bash
python skills/design-to-qt/lib/transform.py path/to/index.vue -o output.ui
```

### 输入格式

工具期望的 Vue 项目结构：
```
design_folder/
├── index.vue          # Vue 模板文件
└── assets/
    ├── index.css      # CSS 样式
    └── img/           # 图片资源
        ├── icon1.png
        └── icon2.png
```

### 输出文件

对于**主界面**：
```
output_folder/
├── index.ui           # Qt UI 文件
├── CMakeLists.txt     # CMake 构建文件
└── resources.qrc      # Qt 资源文件
```

对于**弹窗**（自动检测）：
```
output_folder/
├── dialog.ui          # Qt 弹窗 UI 文件
└── resources.qrc      # Qt 资源文件
```

### 配置

可配置屏幕尺寸：
```bash
python transform.py input.vue --width 1024 --height 600
```

### 项目结构

```
Design2Qt/
└── skills/
    └── design-to-qt/
        ├── skill.json           # 技能配置
        ├── README.md            # 技能说明
        ├── RULES.md             # 转换规则手册
        ├── PROMPT_TEMPLATE.md   # 提示模板
        ├── IMPLEMENTATION.md    # 实现文档
        └── lib/
            ├── transform.py     # 主转换脚本
            ├── css_parser.py    # CSS 解析器
            ├── vue_parser.py    # Vue 解析器
            ├── qt_ui_generator.py  # Qt UI 生成器
            ├── preview_ui.py    # UI 预览工具
            └── verify.py        # 验证工具
```

### 许可证

MIT 许可证

---

## Contributing / 贡献

Issues and Pull Requests are welcome!

欢迎提交 Issue 和 Pull Request！
