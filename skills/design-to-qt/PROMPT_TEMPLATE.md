# Design to Qt AI转换提示词模板

本文档提供了AI在转换设计到Qt时应遵循的提示词模板和分析流程。

---

## 转换流程提示词

### 第一步：分析设计结构

```
请分析以下Vue/CSS设计文件的结构：

1. 识别主要区域划分（如：左侧面板、中央区域、右侧面板）
2. 识别每个区域内的子元素
3. 分析元素之间的位置关系（左右并排还是上下排列）
4. 识别功能分组（如：状态信息组、按钮组、工具栏）

重点关注：
- CSS中的 flex-direction、flex-wrap 属性
- margin-left、margin-top 等位置属性
- 元素的 width、height 属性
```

### 第二步：确定布局策略

```
根据分析结果，确定每个区域的布局策略：

对于每个容器，回答以下问题：
1. 子元素是左右排列还是上下排列？
2. 如果是左右排列 → 使用 QHBoxLayout
3. 如果是上下排列 → 使用 QVBoxLayout
4. 如果是规则网格 → 使用 QGridLayout

特别注意：
- 如果设计中两个元素是左右并排的，它们必须在同一个水平布局中
- 不要将并排元素分开到外部的垂直布局中
```

### 第三步：生成Qt UI代码

```
根据布局策略，生成Qt UI文件（.ui格式）：

1. 从最外层容器开始
2. 逐层创建布局和控件
3. 设置适当的样式表
4. 添加必要的间距和边距

代码结构示例：
<?xml version='1.0' encoding='utf-8'?>
<ui version="4.0">
  <widget class="QWidget" name="MainWindow">
    <layout class="QHBoxLayout" name="mainLayout">
      <item>
        <!-- 左侧区域 -->
      </item>
      <item>
        <!-- 中央区域 -->
      </item>
      <item>
        <!-- 右侧区域 -->
      </item>
    </layout>
  </widget>
</ui>
```

---

## 常见布局模式

### 模式1：三栏布局

```
设计特征：
- 左侧固定宽度面板
- 中央可伸缩区域
- 右侧固定宽度面板

Qt实现：
QHBoxLayout
├── QWidget (leftPanel, fixedWidth)
├── QWidget (centerPanel, expanding)
└── QWidget (rightPanel, fixedWidth)
```

### 模式2：内容区+工具栏

```
设计特征：
- 左侧主要内容
- 右侧垂直排列的工具按钮

Qt实现：
QHBoxLayout
├── QWidget (contentArea)
│   └── QVBoxLayout
│       ├── 内容项1
│       └── 内容项2
└── QWidget (toolBar, fixedWidth=60)
    └── QVBoxLayout
        ├── QPushButton (tool1)
        ├── QPushButton (tool2)
        └── QPushButton (tool3)
```

### 模式3：按钮网格+大按钮

```
设计特征：
- 左侧2x2或其他网格布局的小按钮
- 右侧一个大的操作按钮

Qt实现：
QHBoxLayout
├── QWidget (buttonGrid)
│   └── QGridLayout
│       ├── btn1 (row=0, col=0)
│       ├── btn2 (row=0, col=1)
│       └── btn3 (row=1, col=0, colspan=2)
└── QPushButton (mainAction, large)
```

### 模式4：表单布局

```
设计特征：
- 标签在左，值在右
- 多行表单项

Qt实现：
QFormLayout
├── row: "标签1" | QLabel(值1)
├── row: "标签2" | QLabel(值2)
└── row: "标签3" | QLineEdit
```

---

## 位置关系分析示例

### 示例：分析box_18和block_1的关系

```css
/* block_1 - 左侧内容区 */
.block_1 {
    width: 243px;
    height: 450px;
}

/* box_18 - 右侧工具栏 */
.box_18 {
    width: 60px;
    height: 454px;
}

/* section_3 - 父容器 */
.section_3 {
    width: 328px;  /* 243 + 60 + 间距 ≈ 328 */
    height: 454px;
}
```

**分析**：
- block_1宽度243px + box_18宽度60px ≈ 父容器宽度328px
- 两者高度相近（450px vs 454px）
- **结论**：block_1和box_18是左右并排关系，应使用QHBoxLayout

**错误做法**：
```xml
<layout class="QVBoxLayout">
    <item><widget name="block_1"/></item>
    <item><widget name="box_18"/></item>  <!-- 这会把工具栏放到下面！ -->
</layout>
```

**正确做法**：
```xml
<layout class="QHBoxLayout">
    <item><widget name="block_1"/></item>  <!-- 左侧内容区 -->
    <item><widget name="box_18"/></item>   <!-- 右侧工具栏 -->
</layout>
```

---

## 动态调整检查清单

在生成Qt UI代码后，请检查以下项目：

### 布局检查
- [ ] 设计中左右并排的元素是否在同一个水平布局中？
- [ ] 设计中上下排列的元素是否在同一个垂直布局中？
- [ ] 网格布局中的元素位置是否正确？
- [ ] 跨行/跨列的元素是否正确设置了rowspan/colspan？

### 元素检查
- [ ] 所有可见元素是否都已转换？
- [ ] 工具栏、侧边栏是否有遗漏？
- [ ] 按钮、标签等控件类型是否正确？

### 样式检查
- [ ] 背景色是否正确转换？
- [ ] 圆角是否正确设置？
- [ ] 字体大小和颜色是否正确？

### 比例检查
- [ ] 固定宽度的区域是否设置了正确的宽度？
- [ ] 可伸缩区域是否能够正确伸缩？
- [ ] 整体比例是否与设计一致？

---

## 修复常见问题的提示词

### 修复并排元素变上下排列

```
问题：设计中{元素A}和{元素B}是左右并排的，但生成的Qt UI中它们变成了上下排列。

请修复：
1. 找到包含{元素A}和{元素B}的父容器
2. 将父容器的布局从QVBoxLayout改为QHBoxLayout
3. 确保{元素A}和{元素B}都是该水平布局的直接子项

修复后的结构：
QHBoxLayout
├── {元素A}
└── {元素B}
```

### 修复遗漏的工具栏

```
问题：设计中右侧的工具栏（包含{工具1}、{工具2}等）在生成的Qt UI中没有出现。

请修复：
1. 在包含内容区的容器中添加水平布局
2. 在水平布局右侧添加工具栏容器
3. 工具栏使用垂直布局，包含各个工具按钮

修复后的结构：
QHBoxLayout (section容器)
├── QWidget (内容区)
└── QWidget (toolBar)
    └── QVBoxLayout
        ├── QPushButton ({工具1})
        ├── QPushButton ({工具2})
        └── ...
```

### 修复网格布局错误

```
问题：设计中的2x2按钮网格变成了4个按钮一行排列。

请修复：
1. 将QHBoxLayout改为QGridLayout
2. 为每个按钮指定正确的row和column
3. 如果有跨列按钮，设置colspan属性

修复后的结构：
QGridLayout
├── btn1 (row=0, column=0)
├── btn2 (row=0, column=1)
└── btn3 (row=1, column=0, colspan=2)
```
