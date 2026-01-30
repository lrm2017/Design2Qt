# Design to Qt 技能 v2.0

将Vue/CSS设计图转换为Qt QWidget界面的智能技能。

## 特性

- **规则驱动**：基于RULES.md中的规则进行转换，而非硬编码逻辑
- **AI辅助**：AI可根据规则动态分析和调整生成的代码
- **位置感知**：正确处理元素的相对位置关系（左右/上下）
- **完整转换**：不遗漏侧边栏、工具栏等元素

## 文件结构

```
skills/design-to-qt/
├── skill.json           # 技能配置和工作流程
├── README.md            # 本文档
├── RULES.md             # 转换规则手册（核心）
├── PROMPT_TEMPLATE.md   # AI提示词模板
├── IMPLEMENTATION.md    # 技术实现文档
└── lib/
    ├── css_parser.py       # CSS解析工具
    ├── qt_ui_generator.py  # Qt UI生成工具
    └── transform.py        # 自动转换脚本
```

## 使用方法

### 方式1：AI引导转换（推荐）

让AI阅读设计文件和规则文档，然后根据规则生成Qt UI代码。

```
请根据 @skills/design-to-qt/RULES.md 中的规则，
分析 @em03_design/src/views/xxx/index.vue 和对应的CSS文件，
生成Qt UI文件。

重点检查：
1. 并排元素是否在同一水平布局中
2. 右侧工具栏是否正确生成
3. 底部按钮布局是否正确
```

### 方式2：自动脚本转换

使用Python脚本进行基础转换，然后让AI根据规则调整。

```bash
# 基本转换
python lib/transform.py /path/to/component.vue

# 自定义屏幕尺寸
python lib/transform.py /path/to/component.vue --width 1280 --height 720
```

### 方式3：手动调整

直接阅读RULES.md，手动编写或修改Qt UI文件。

## 核心规则摘要

### 布局方向判断

| 元素位置关系 | Qt布局 |
|------------|--------|
| A在B的左侧/右侧 | QHBoxLayout |
| A在B的上方/下方 | QVBoxLayout |
| 规则网格排列 | QGridLayout |

### 关键规则

1. **并排元素必须在同一水平布局中**
   - 错误：将左右并排的元素放在垂直布局的不同item中
   - 正确：将它们放在同一个QHBoxLayout的item中

2. **位置关系优先**
   - 先分析CSS中的位置属性（margin、left、top等）
   - 根据位置关系确定布局方向，而非默认使用某种布局

3. **不遗漏元素**
   - 特别注意右侧工具栏、底部按钮等容易遗漏的区域
   - 检查设计中的所有可见元素是否都已转换

## 常见问题修复

### 并排元素变上下排列

**问题**：设计中左右并排的元素变成了上下排列

**修复**：
1. 检查原设计中元素的CSS位置
2. 如果margin-top相近但margin-left不同，应使用QHBoxLayout
3. 将这些元素放到同一个水平布局中

### 工具栏遗漏

**问题**：设计中的右侧工具栏没有生成

**修复**：
1. 在内容区的父容器中使用QHBoxLayout
2. 左侧放内容区，右侧放工具栏
3. 工具栏内部使用QVBoxLayout垂直排列按钮

### 网格布局错误

**问题**：2x2按钮网格变成了一行4个按钮

**修复**：
1. 使用QGridLayout
2. 为每个按钮指定row和column
3. 跨列按钮设置colspan

## 完整规则文档

详细规则请参考 [RULES.md](./RULES.md)

## 提示词模板

AI调整提示词请参考 [PROMPT_TEMPLATE.md](./PROMPT_TEMPLATE.md)

## 版本历史

### v2.0.0
- 添加RULES.md转换规则文档
- 添加PROMPT_TEMPLATE.md提示词模板
- 支持AI动态分析和调整
- 修复右侧工具栏遗漏问题
- 修复底部按钮布局问题
- 添加网格布局支持

### v1.0.0
- 初始版本
- 基本CSS解析和Qt UI生成
