# Design to Qt 技能实现文档 v2.0

## 概述

本技能将Vue/CSS设计图转换为Qt QWidget界面。v2.0版本增加了规则驱动的转换方式，让AI可以根据文档化的规则动态分析和调整生成的代码。

## 技能架构

```
skills/design-to-qt/
├── skill.json              # 技能配置和工作流程
├── README.md               # 使用说明
├── RULES.md                # 转换规则手册（核心）
├── PROMPT_TEMPLATE.md      # AI提示词模板
├── IMPLEMENTATION.md       # 本文档
└── lib/
    ├── css_parser.py       # CSS解析模块
    ├── vue_parser.py       # Vue文件解析模块（v2.1新增）
    ├── qt_ui_generator.py  # Qt UI生成模块
    ├── transform.py        # 主转换脚本
    ├── preview_ui.py       # UI预览与截图模块（v2.2新增）
    └── verify.py           # UI验证与编译模块（v2.2新增）
```

## 核心模块

### 1. Vue解析模块 (vue_parser.py) - v2.1新增

负责解析Vue文件的HTML结构，**动态提取UI元素**：

**数据类：**
- `VueElement`: Vue元素信息，包含tag、classes、text、children、attrs

**主要功能：**
- 解析Vue文件的template部分
- 动态提取左侧面板按钮列表
- 动态提取右侧工具栏按钮列表
- 动态提取底部按钮列表
- 根据CSS类名推断按钮颜色

**关键方法：**
```python
parser = parse_vue_file('index.vue')
left_buttons = parser.extract_left_panel_buttons()   # 左侧按钮
toolbar_buttons = parser.extract_toolbar_buttons()   # 工具栏按钮
bottom_buttons = parser.extract_bottom_buttons()     # 底部按钮
```

### 2. CSS解析模块 (css_parser.py)

负责解析CSS文件并提取布局信息：

**数据类：**
- `CSSSelector`: CSS选择器数据类
- `LayoutInfo`: 布局信息数据类，包含：
  - 尺寸：width, height
  - 边距：margin_*, padding_*
  - 背景：background_color
  - 边框：border_radius, border_width, border_color
  - 布局：flex_direction, justify_content, align_items
  - 文本：text_align, font_size, font_weight, color
  - 网格：grid_row, grid_col, grid_rowspan, grid_colspan
  - 扩展：spacing, stylesheet

**主要功能：**
- 解析CSS文件，提取选择器和属性
- 解析尺寸、边距、背景色等属性
- 解析flex布局属性
- 解析文本属性

### 2. Qt UI生成模块 (qt_ui_generator.py)

根据布局信息生成Qt的.ui文件：

**数据类：**
- `WidgetInfo`: 控件信息数据类

**主要功能：**
- 生成符合Qt规范的XML格式的.ui文件
- 支持多种布局类型：
  - QHBoxLayout（水平布局）
  - QVBoxLayout（垂直布局）
  - QGridLayout（网格布局，支持row/column/rowspan/colspan）
- 支持多种控件类型
- 自动转换CSS样式表为Qt样式表

### 3. 主转换脚本 (transform.py)

整合CSS解析和Qt UI生成功能：

**主要功能：**
- 智能构建控件树，符合Qt布局规范
- 根据位置关系确定布局方向
- 支持自定义样式表
- 生成CMakeLists.txt和.pro项目文件

## 转换逻辑

### 布局映射

| Web布局 | Qt布局 | 使用场景 |
|---------|--------|---------|
| flex-row | QHBoxLayout | 元素左右排列 |
| flex-col | QVBoxLayout | 元素上下排列 |
| flex-wrap | QGridLayout | 网格排列 |

### 控件映射

| Web控件 | Qt控件 |
|---------|--------|
| div（容器） | QWidget |
| div（分组） | QGroupBox |
| button | QPushButton |
| span（文本） | QLabel |
| input[radio] | QRadioButton |
| input[text] | QLineEdit |

### 位置关系分析

v2.0的核心改进是根据CSS中的位置信息判断元素的相对位置关系：

```python
# 如果两个元素的margin-top相近但margin-left不同
# → 水平布局（QHBoxLayout）

# 如果两个元素的margin-left相近但margin-top不同
# → 垂直布局（QVBoxLayout）
```

## v2.0 主要改进

### 1. 右侧工具栏支持

正确处理设计中的右侧工具栏（如绘制/模板/图形/运行/设置按钮）：

```
upperSection (QHBoxLayout)
├── drawingArea (QVBoxLayout)  // 左侧：图纸信息
└── verticalToolbar (QVBoxLayout)  // 右侧：工具按钮
    ├── 绘制
    ├── 模板
    ├── 图形
    ├── 运行
    └── 设置
```

### 2. 底部按钮网格布局

正确处理底部按钮区域（左侧网格+右侧大按钮）：

```
bottomSection (QHBoxLayout)
├── buttonGrid (QGridLayout)
│   ├── 参数设置 (row=0, col=0)
│   ├── 定位中心 (row=0, col=1)
│   └── 另存为用户数据 (row=1, col=0, colspan=2)
└── mainActionButton  // 打磨按钮
```

### 3. 规则文档

添加了详细的规则文档：
- **RULES.md**: 转换规则手册，包含布局分析、元素映射、位置关系等规则
- **PROMPT_TEMPLATE.md**: AI提示词模板，用于引导AI进行动态调整

## 使用方法

### 命令行使用

```bash
# 基本用法
python skills/design-to-qt/lib/transform.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.vue

# 自定义屏幕尺寸
python skills/design-to-qt/lib/transform.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.vue \
  --width 1280 --height 720

# 生成qmake项目文件
python skills/design-to-qt/lib/transform.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.vue \
  --qmake
```

### AI引导转换

1. 让AI阅读设计文件（Vue + CSS）
2. 让AI参考RULES.md中的规则
3. 让AI生成或调整Qt UI代码
4. 使用PROMPT_TEMPLATE.md中的提示词修复问题

### 预览与验证（v2.2）

```bash
# 分析UI文件并与设计对比（仅分析，不截图）
python skills/design-to-qt/lib/preview_ui.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.ui \
  --vue em03_design/src/views/lanhu_shijuedamojixitong/index.vue \
  --analyze-only

# 预览UI并截图（需要显示器）
python skills/design-to-qt/lib/preview_ui.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.ui

# 无头模式预览截图（使用offscreen）
QT_QPA_PLATFORM=offscreen python skills/design-to-qt/lib/preview_ui.py \
  em03_design/src/views/lanhu_shijuedamojixitong/index.ui \
  --no-show --delay 500
```

截图将保存到 `<项目目录>/qt_output/screenshot.png`

## 输出示例

### 输入
```
em03_design/src/views/lanhu_shijuedamojixitong/
├── index.vue
└── assets/
    └── index.css
```

### 输出
```
em03_design/src/views/lanhu_shijuedamojixitong/
├── index.ui           # Qt UI文件
├── CMakeLists.txt     # CMake项目文件
├── main.cpp           # 主程序
├── mainwindow.h       # 主窗口头文件
└── mainwindow.cpp     # 主窗口实现
```

## 编译运行

```bash
cd em03_design/src/views/lanhu_shijuedamojixitong

# 使用CMake编译
mkdir build && cd build
cmake ..
make
./VisualGrindingSystem
```

## 特性

### 自动化功能
- ✅ CSS布局信息解析
- ✅ 智能布局类型识别
- ✅ 生成符合Qt规范的.ui文件
- ✅ 自动生成CMakeLists.txt
- ✅ 支持生成.pro文件
- ✅ 自定义屏幕尺寸

### v2.2新增（预览与验证）
- ✅ UI预览功能（preview_ui.py）- 使用PyQt5直接加载.ui文件
- ✅ 自动截图功能 - 支持offscreen无头渲染
- ✅ UI文件分析 - 自动提取按钮、颜色、布局信息
- ✅ 与设计稿对比 - 分析按钮数量、颜色匹配度
- ✅ 生成对比报告 - 详细列出UI元素和匹配情况
- ✅ 修复Qt UI文件格式 - 添加必需的<class>元素
- ✅ 高度差异按钮布局 - 急停(大)与识别/对焦(小)正确布局
- ✅ 状态文本颜色 - 关闭(红)/空闲(绿)等状态值着色
- ✅ 标签与值分离 - "主轴：关闭"拆分为标签+值两个QLabel

### v2.1新增（动态解析）
- ✅ Vue文件HTML结构解析（vue_parser.py）
- ✅ 动态提取左侧面板按钮（不再硬编码）
- ✅ 动态提取右侧工具栏按钮（不再硬编码）
- ✅ 自动适应不同设计变体
- ✅ 按钮颜色智能推断

### v2.0新增
- ✅ 网格布局支持（row/column/colspan/rowspan）
- ✅ 右侧工具栏正确生成
- ✅ 底部按钮布局正确（网格+大按钮）
- ✅ RULES.md转换规则文档
- ✅ PROMPT_TEMPLATE.md提示词模板
- ✅ AI动态调整支持

## 局限性

1. 复杂动画效果无法自动转换
2. 部分CSS特性（如transform）不支持
3. 需要Qt Designer或其他工具完善UI细节
4. 图像资源需要手动处理

## 后续改进方向

1. 添加图像资源自动处理
2. 支持Qt Quick (QML)生成
3. ~~添加UI预览功能~~ ✅ 已实现
4. 更智能的布局推断算法
5. 支持更多CSS特性
6. 视觉相似度自动评分
