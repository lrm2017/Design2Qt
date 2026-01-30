# Design to Qt 转换规则手册

本文档定义了将Web设计（Vue/CSS）转换为Qt界面的完整规则。AI应根据这些规则动态分析和调整生成的Qt UI代码。

## 核心原则

1. **布局优先于绝对定位**：Qt使用布局管理器，不使用绝对坐标
2. **保持视觉层次**：转换后的Qt界面应保持原设计的视觉层次关系
3. **位置关系决定布局方向**：根据元素的相对位置（左右/上下）决定使用水平/垂直布局
4. **功能分组**：将功能相关的元素组合在一起

---

## 第一章：布局分析规则

### 1.1 判断布局方向的规则

**规则1：相对位置决定布局方向**
```
如果元素A在元素B的左侧或右侧 → 使用水平布局（QHBoxLayout）
如果元素A在元素B的上方或下方 → 使用垂直布局（QVBoxLayout）
```

**规则2：CSS flex-direction映射**
```
flex-direction: row    → QHBoxLayout
flex-direction: column → QVBoxLayout
flex-wrap: wrap        → QGridLayout（配合计算列数）
```

**规则3：根据CSS位置属性判断**
```css
/* 如果两个元素的margin-left相近，但margin-top不同 → 垂直布局 */
.element1 { margin-left: 10px; margin-top: 20px; }
.element2 { margin-left: 10px; margin-top: 80px; }

/* 如果两个元素的margin-top相近，但margin-left不同 → 水平布局 */
.element1 { margin-left: 10px; margin-top: 20px; }
.element2 { margin-left: 120px; margin-top: 20px; }
```

### 1.2 嵌套布局规则

**规则4：外部容器包含内部容器**
```
外层容器（如 group_9）
├── 上部区域（水平布局）
│   ├── 左侧内容区
│   └── 右侧工具栏（如果存在）
└── 下部区域
```

**规则5：并排元素必须在同一水平布局中**
```
如果设计中两个元素是左右并排的：
- 必须放在同一个QHBoxLayout中
- 不能将它们放在外部的垂直布局中分开

错误示例：
QVBoxLayout
├── elementA  // 这会让A在B上方
└── elementB

正确示例：
QVBoxLayout
└── QHBoxLayout
    ├── elementA  // A和B左右并排
    └── elementB
```

### 1.3 网格布局识别规则

**规则6：识别网格布局的条件**
```
1. CSS使用 flex-wrap: wrap
2. 子元素宽度固定且一行放不下所有元素
3. 子元素呈规则的行列排布
```

**规则7：计算网格尺寸**
```
列数 = floor(容器宽度 / (子元素宽度 + 间距))
行数 = ceil(子元素数量 / 列数)
```

### 1.4 特殊布局识别规则（v2.2新增）

**规则7.1：高度差异表示特殊布局**
```css
/* 如果同一容器内的元素高度差异很大，说明不是简单的并排关系 */
.button_A { height: 104px; }  /* 大按钮 */
.button_B { height: 45px; }   /* 小按钮 */
.button_C { height: 45px; }   /* 小按钮 */

/* 正确布局：A在左侧，B/C在右侧垂直堆叠 */
QHBoxLayout
├── button_A (min-height: 104px)
└── QVBoxLayout
    ├── button_B (min-height: 45px)
    └── button_C (min-height: 45px)
```

**规则7.2：负margin表示位置覆盖**
```css
/* 负margin通常表示元素需要与前一个元素在同一列 */
.element_B { margin-left: 10px; }
.element_C { margin: 58px 0 0 -102px; }  /* 负margin-left使C与B对齐 */

/* 这表示B和C应该垂直堆叠，而不是水平排列 */
```

**规则7.3：同宽度+margin-left表示堆叠**
```
如果多个元素：
1. 宽度相同
2. 第一个有正margin-left
3. 后续元素有负margin-left等于自身宽度

则这些元素应该垂直堆叠，而不是水平排列
```

---

## 第二章：元素映射规则

### 2.1 基本元素映射

| Web元素/用途 | Qt控件 | 说明 |
|-------------|--------|------|
| `<div>` 容器 | QWidget | 通用容器 |
| `<div>` 带标题 | QGroupBox | 有边框和标题的分组 |
| `<span>` 文本 | QLabel | 显示文本 |
| `<button>` | QPushButton | 按钮 |
| `<input type="text">` | QLineEdit | 单行输入框 |
| `<input type="radio">` | QRadioButton | 单选按钮 |
| `<input type="checkbox">` | QCheckBox | 复选框 |
| `<select>` | QComboBox | 下拉选择框 |
| `<img>` | QLabel | 使用QPixmap设置图片 |

### 2.2 功能判断规则

**规则8：根据功能判断控件类型**
```
文本内容（显示信息）→ QLabel
可点击执行动作 → QPushButton
需要用户选择 → QRadioButton / QCheckBox / QComboBox
需要用户输入 → QLineEdit / QTextEdit
图标+文字的按钮 → QPushButton（设置icon和text）
```

**规则9：根据样式判断控件类型**
```
有明显背景色+圆角+可点击 → QPushButton
纯文本显示 → QLabel
带边框的分组区域 → QGroupBox
```

### 2.3 特殊元素处理

**规则10：图标按钮**
```
如果元素包含图标图片+下方文字，应创建：
QPushButton {
    text: "文字"
    icon: 图标路径
    iconSize: 图标大小
}
或者使用垂直布局：
QWidget(垂直布局)
├── QPushButton(图标)
└── QLabel(文字)
```

---

## 第三章：位置关系分析规则

### 3.1 相对位置判断

**规则11：使用CSS位置信息判断相对位置**
```python
def 判断位置关系(元素A, 元素B):
    # 获取CSS中的位置信息
    A_left = 元素A的margin-left或left
    A_top = 元素A的margin-top或top
    B_left = 元素B的margin-left或left
    B_top = 元素B的margin-top或top

    水平距离 = abs(A_left - B_left)
    垂直距离 = abs(A_top - B_top)

    if 水平距离 > 垂直距离:
        return "水平关系"  # A和B是左右关系
    else:
        return "垂直关系"  # A和B是上下关系
```

**规则12：绝对位置转相对布局**
```
如果元素在父容器的右侧（left > 父容器宽度/2）:
    - 在水平布局中，该元素应放在右侧
    - 不应该使用垂直布局将其放在下方

如果元素在父容器的底部（top > 父容器高度/2）:
    - 在垂直布局中，该元素应放在底部
    - 不应该使用水平布局将其放在右侧
```

### 3.2 边缘对齐规则

**规则13：对齐方式转换**
```
左对齐元素 → 水平布局中靠左
右对齐元素 → 水平布局中靠右，或使用QSpacerItem推到右侧
居中元素 → 使用Qt::AlignCenter或左右添加QSpacerItem
底部对齐 → 垂直布局中靠下，或使用QSpacerItem推到底部
```

---

## 第四章：样式转换规则

### 4.1 颜色转换

**规则14：RGBA到RGB**
```
CSS: rgba(255, 117, 0, 1)
Qt:  rgb(255, 117, 0)

CSS: rgba(0, 150, 251, 0.2)  // 有透明度
Qt:  rgba(0, 150, 251, 51)   // 透明度转换为0-255
```

### 4.2 尺寸转换

**规则15：固定尺寸处理**
```
width: 100px   → minimumWidth: 100 或 fixedWidth: 100
height: 50px   → minimumHeight: 50 或 fixedHeight: 50
min-width      → minimumWidth
max-width      → maximumWidth
```

### 4.3 边框和圆角

**规则16：边框样式转换**
```css
/* CSS */
border: 1px solid rgba(151, 151, 151, 1);
border-radius: 6px;

/* Qt样式表 */
border: 1px solid rgb(151, 151, 151);
border-radius: 6px;
```

### 4.4 Qt样式表模板

```css
/* 按钮样式 */
QPushButton {
    background-color: rgb(0, 150, 251);
    color: white;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: rgb(0, 130, 220);
}

QPushButton:pressed {
    background-color: rgb(0, 110, 200);
}

/* 分组框样式 */
QGroupBox {
    border: 1px solid rgb(200, 200, 200);
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 10px;
}

/* 标签样式 */
QLabel {
    color: rgb(0, 0, 0);
    font-size: 14px;
}
```

### 4.5 文本颜色规则（v2.2新增）

**规则17：状态值颜色映射**
```
状态文本通常需要根据含义着色：

| 状态值 | 颜色 | 含义 |
|--------|------|------|
| 关闭/停止/错误/失败 | 红色 rgb(255, 0, 0) | 警告/异常 |
| 空闲/就绪/成功/完成 | 绿色 rgb(0, 206, 34) | 正常/成功 |
| 运行中/处理中 | 蓝色 rgb(0, 150, 251) | 进行中 |
| 暂停/等待 | 橙色 rgb(255, 165, 0) | 需要注意 |
```

**规则18：标签与值分离着色**
```
当一行包含"标签：值"格式时，应分离为两个QLabel：
- 标签部分：黑色或深灰 rgb(0, 0, 0)
- 值部分：根据状态值颜色规则着色

布局方式：
QHBoxLayout
├── QLabel("主轴：") [color: black]
└── QLabel("关闭") [color: red]
```

**规则19：辅助文本颜色**
```
辅助性文本（如提示、说明）使用灰色：
- 浅灰：rgb(154, 154, 154) - 未选中/禁用
- 中灰：rgb(128, 128, 128) - 辅助说明
```

---

## 第五章：常见问题处理

### 5.1 并排元素被放到上下

**问题描述**：设计中左右并排的元素，转换后变成了上下排列

**解决方案**：
1. 检查原设计中元素的CSS位置
2. 如果margin-top相近但margin-left不同，应使用QHBoxLayout
3. 确保并排元素在同一个水平布局容器中

### 5.2 右侧工具栏遗漏

**问题描述**：设计中右侧的工具栏在转换后消失或位置错误

**解决方案**：
1. 分析设计中的区域划分
2. 如果存在左侧内容区+右侧工具栏，应：
   ```
   QHBoxLayout
   ├── 左侧内容区（占主要空间）
   └── 右侧工具栏（固定宽度）
   ```
3. 右侧工具栏应使用QVBoxLayout垂直排列工具按钮

### 5.3 网格布局不正确

**问题描述**：本应是2x2网格的按钮变成了4个一行

**解决方案**：
1. 使用QGridLayout而不是QHBoxLayout
2. 明确指定每个元素的row和column
3. 对于跨列元素使用columnSpan属性

### 5.4 大按钮与小按钮布局

**问题描述**：设计中大的操作按钮和小按钮组的布局关系不正确

**解决方案**：
```
正确的布局结构：
QHBoxLayout
├── QWidget(小按钮网格)
│   └── QGridLayout
│       ├── 按钮1 (row=0, col=0)
│       ├── 按钮2 (row=0, col=1)
│       └── 按钮3 (row=1, col=0, colspan=2)
└── QPushButton(大按钮)
```

### 5.5 不同高度按钮的布局（v2.2新增）

**问题描述**：设计中一个高按钮与多个矮按钮并排，但生成时全部水平排列

**示例**：
```
设计意图：           错误转换：
+--------+ +----+    +--------+ +----+ +----+
|        | |识别|    |  急停  | |识别| |对焦|
|  急停  | +----+    +--------+ +----+ +----+
|        | +----+
|        | |对焦|
+--------+ +----+
```

**CSS特征**：
```css
.button_A { height: 104px; width: 102px; }  /* 高按钮 */
.button_B { height: 45px; margin-left: 10px; }  /* 矮按钮1 */
.button_C { height: 45px; margin: 58px 0 0 -102px; }  /* 矮按钮2，负margin表示堆叠 */
```

**正确布局**：
```
QHBoxLayout
├── QPushButton("急停") [min-height: 104px]
└── QVBoxLayout
    ├── QPushButton("识别") [min-height: 45px]
    └── QPushButton("对焦") [min-height: 45px]
```

### 5.6 状态文本颜色不正确（v2.2新增）

**问题描述**：状态值（如"关闭"、"空闲"）应该有不同颜色，但全部显示为黑色

**解决方案**：
1. 将"标签：值"拆分为两个QLabel
2. 使用水平布局放置标签和值
3. 根据规则17为值设置颜色
```
QHBoxLayout
├── QLabel("主轴：") { color: black; }
└── QLabel("关闭") { color: red; }
```

---

## 第六章：页面类型检测（v2.3新增）

### 6.1 自动检测规则

系统会自动检测页面类型（主界面 vs 弹窗/对话框）：

**规则20：遮罩层检测弹窗**
```css
/* 弹窗的关键特征：group_2 有半透明背景色（遮罩层）*/
.group_2 {
    background-color: rgba(0, 0, 0, 0.38);  /* alpha < 1 表示弹窗 */
}
```

**规则21：弹窗尺寸获取**
```css
/* 弹窗的实际区域通常在 section_1 中定义 */
.section_1 {
    width: 496px;     /* 弹窗宽度 */
    height: 420px;    /* 弹窗高度 */
    border-radius: 10px;
    margin: 90px 0 0 264px;  /* 居中定位 */
}
```

### 6.2 生成文件规则

| 页面类型 | 输出文件 | 根控件 | 尺寸 |
|---------|---------|-------|------|
| 主界面 | index.ui | QWidget | 1024x600（屏幕尺寸）|
| 弹窗 | dialog.ui | QDialog | 根据CSS定义（如496x420）|

**规则22：弹窗结构模板**
```
QDialog
├── titleBar (QWidget, 蓝色背景)
│   └── titleLabel (QLabel, 白色标题)
└── contentArea (QWidget, 水平布局)
    ├── leftMenu (QWidget, 固定宽度80px)
    │   ├── menuBtn_xxx (QPushButton)
    │   └── separator (QFrame)
    └── formArea (QWidget, 表单内容)
        ├── sectionTitle (QLabel, 标题)
        ├── buttonRow (QWidget, 按钮组)
        ├── inputRow (QWidget, 输入行)
        └── checkbox (QCheckBox)
```

### 6.3 弹窗样式规范

**规则23：弹窗样式表**
```css
/* 弹窗整体 */
QDialog {
    background-color: rgb(255, 255, 255);
    border-radius: 10px;
}

/* 标题栏 */
titleBar {
    background-color: rgb(0, 150, 251);
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    min-height: 50px;
}

/* 左侧菜单 */
leftMenu {
    background-color: rgb(245, 245, 245);
    min-width: 80px;
    max-width: 80px;
}

/* 激活的菜单项 */
QPushButton.active {
    background-color: rgb(0, 150, 251);
    color: white;
}

/* 非激活的菜单项 */
QPushButton.inactive {
    background-color: transparent;
    color: rgb(0, 150, 251);
}
```

---

## 第七章：动态调整指南

### 7.1 AI分析步骤

1. **读取CSS文件**，提取所有元素的位置和尺寸信息
2. **分析元素层级关系**，确定容器和子元素
3. **计算元素的相对位置关系**
4. **确定布局类型**（水平/垂直/网格）
5. **生成Qt UI代码**
6. **验证布局正确性**

### 7.2 调整优先级

1. 保持原设计的视觉层次（最高优先级）
2. 保持元素的相对位置关系
3. 保持功能分组
4. 美化和优化（最低优先级）

### 7.3 特殊情况处理

**复杂嵌套布局**：
- 从最外层开始分析
- 逐层确定布局方向
- 对每个子容器递归应用相同的分析

**混合布局**：
- 如果同一容器内既有水平排列又有垂直排列的元素
- 应将其拆分为多个子容器
- 每个子容器使用单一布局方向

---

## 附录：Qt布局速查表

### QHBoxLayout（水平布局）
```xml
<layout class="QHBoxLayout" name="horizontalLayout">
    <item><widget class="QPushButton" name="btn1"/></item>
    <item><widget class="QPushButton" name="btn2"/></item>
</layout>
```

### QVBoxLayout（垂直布局）
```xml
<layout class="QVBoxLayout" name="verticalLayout">
    <item><widget class="QLabel" name="label1"/></item>
    <item><widget class="QLabel" name="label2"/></item>
</layout>
```

### QGridLayout（网格布局）
```xml
<layout class="QGridLayout" name="gridLayout">
    <item row="0" column="0">
        <widget class="QPushButton" name="btn1"/>
    </item>
    <item row="0" column="1">
        <widget class="QPushButton" name="btn2"/>
    </item>
    <item row="1" column="0" colspan="2">
        <widget class="QPushButton" name="btn3"/>
    </item>
</layout>
```

### QSpacerItem（弹簧/间隔）
```xml
<item>
    <spacer name="horizontalSpacer">
        <property name="orientation">
            <enum>Qt::Horizontal</enum>
        </property>
        <property name="sizeHint" stdset="0">
            <size>
                <width>40</width>
                <height>20</height>
            </size>
        </property>
    </spacer>
</item>
```
