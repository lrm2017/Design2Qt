#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Qt UI生成模块
根据CSS布局信息生成Qt的.ui文件
"""

import xml.etree.ElementTree as ET
from typing import Dict, List, Optional
from dataclasses import dataclass
from css_parser import CSSParser, LayoutInfo


@dataclass
class WidgetInfo:
    """控件信息"""
    name: str
    class_name: str
    layout: str
    layout_info: LayoutInfo
    children: List['WidgetInfo'] = None
    text: str = ""
    properties: Dict[str, str] = None

    def __post_init__(self):
        if self.children is None:
            self.children = []
        if self.properties is None:
            self.properties = {}


class QtUIGenerator:
    """Qt UI生成器"""

    def __init__(self, screen_width: int = 1024, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.widget_id_counter = 0

    def generate_ui_file(self, widget_tree: WidgetInfo, output_path: str):
        """
        生成.ui文件

        Args:
            widget_tree: 控件树
            output_path: 输出文件路径
        """
        # 创建根元素
        ui = ET.Element('ui')
        ui.set('version', '4.0')

        # 创建主窗口
        self._create_main_window(ui, widget_tree)

        # 生成XML
        tree = ET.ElementTree(ui)
        ET.indent(tree, space="  ")

        # 写入文件
        tree.write(output_path, encoding='utf-8', xml_declaration=True)

    def _create_main_window(self, parent: ET.Element, widget_info: WidgetInfo):
        """
        创建主窗口

        Args:
            parent: 父元素
            widget_info: 控件信息
        """
        # 添加class元素（Qt UI文件必需）
        class_elem = ET.SubElement(parent, 'class')
        class_elem.text = widget_info.name

        # 创建widget元素，使用widget_info中的class_name（可能是QWidget或QDialog）
        widget = ET.SubElement(parent, 'widget')
        widget.set('class', widget_info.class_name)
        widget.set('name', widget_info.name)

        # 设置属性 - 使用layout_info中的尺寸或默认的screen尺寸
        width = widget_info.layout_info.width or self.screen_width
        height = widget_info.layout_info.height or self.screen_height
        self._add_geometry(widget, 0, 0, width, height)

        # 添加窗口标题（优先使用text作为标题）
        title = widget_info.text or widget_info.name
        self._add_property(widget, 'windowTitle', 'string', title)

        # 添加样式表（优先使用自定义的stylesheet）
        if widget_info.layout_info.stylesheet:
            self._add_property(widget, 'styleSheet', 'string', widget_info.layout_info.stylesheet)
        else:
            style = self._generate_stylesheet(widget_info.layout_info)
            if style:
                self._add_property(widget, 'styleSheet', 'string', style)

        # 添加布局
        self._add_layout(widget, widget_info)

    def _add_layout(self, parent: ET.Element, widget_info: WidgetInfo):
        """
        添加布局

        Args:
            parent: 父元素
            widget_info: 控件信息
        """
        layout_type = widget_info.layout
        layout_info = widget_info.layout_info

        # 获取spacing值（优先使用layout_info中的，否则使用默认值6）
        spacing = layout_info.spacing if layout_info.spacing is not None else 6

        if layout_type == 'horizontal':
            layout = ET.SubElement(parent, 'layout')
            layout.set('class', 'QHBoxLayout')
            layout.set('name', f'{widget_info.name}_layout')
            self._add_spacing(layout, spacing)
            self._add_margins(layout,
                           layout_info.margin_left or 0,
                           layout_info.margin_top or 0,
                           layout_info.margin_right or 0,
                           layout_info.margin_bottom or 0)

        elif layout_type == 'vertical':
            layout = ET.SubElement(parent, 'layout')
            layout.set('class', 'QVBoxLayout')
            layout.set('name', f'{widget_info.name}_layout')
            self._add_spacing(layout, spacing)
            self._add_margins(layout,
                           layout_info.margin_left or 0,
                           layout_info.margin_top or 0,
                           layout_info.margin_right or 0,
                           layout_info.margin_bottom or 0)

        elif layout_type == 'grid':
            layout = ET.SubElement(parent, 'layout')
            layout.set('class', 'QGridLayout')
            layout.set('name', f'{widget_info.name}_layout')
            self._add_spacing(layout, spacing)
            self._add_margins(layout,
                           layout_info.margin_left or 0,
                           layout_info.margin_top or 0,
                           layout_info.margin_right or 0,
                           layout_info.margin_bottom or 0)

        # 添加子控件
        for child in widget_info.children:
            self._add_child_widget(layout, child, layout_type)

    def _add_child_widget(self, parent: ET.Element, widget_info: WidgetInfo,
                         parent_layout: str, row: int = 0, col: int = 0):
        """
        添加子控件

        Args:
            parent: 父元素
            widget_info: 控件信息
            parent_layout: 父布局类型
            row: 行号
            col: 列号
        """
        # 处理QSpacerItem特殊情况
        if widget_info.class_name == 'QSpacerItem':
            self._add_spacer_item(parent, widget_info, parent_layout)
            return

        # 在Qt UI文件中，layout下的widget需要用item包裹
        if parent.tag == 'layout':
            item = ET.SubElement(parent, 'item')

            # 处理网格布局的行列位置
            if parent_layout == 'grid':
                grid_row = widget_info.layout_info.grid_row
                grid_col = widget_info.layout_info.grid_col
                rowspan = widget_info.layout_info.grid_rowspan or 1
                colspan = widget_info.layout_info.grid_colspan or 1

                if grid_row is not None:
                    item.set('row', str(grid_row))
                if grid_col is not None:
                    item.set('column', str(grid_col))
                if rowspan > 1:
                    item.set('rowspan', str(rowspan))
                if colspan > 1:
                    item.set('colspan', str(colspan))

            widget = ET.SubElement(item, 'widget')
        else:
            widget = ET.SubElement(parent, 'widget')

        widget.set('class', widget_info.class_name)
        widget.set('name', widget_info.name)

        # 不要在布局中设置geometry属性，会被忽略
        # 只在顶级widget或固定大小的widget上设置geometry
        if parent.tag != 'layout' and widget_info.layout_info.width and widget_info.layout_info.height:
            self._add_geometry(widget, 0, 0,
                             widget_info.layout_info.width,
                             widget_info.layout_info.height)

        # 添加尺寸约束（用于布局中的固定宽度/高度控件）
        if widget_info.layout_info.width:
            self._add_property(widget, 'minimumWidth', 'number', str(widget_info.layout_info.width))
            self._add_property(widget, 'maximumWidth', 'number', str(widget_info.layout_info.width))
        if widget_info.layout_info.height:
            self._add_property(widget, 'minimumHeight', 'number', str(widget_info.layout_info.height))

        # 添加样式表（优先使用自定义的stylesheet，否则从layout_info生成）
        if widget_info.layout_info.stylesheet:
            self._add_property(widget, 'styleSheet', 'string', widget_info.layout_info.stylesheet)
        else:
            style = self._generate_stylesheet(widget_info.layout_info)
            if style:
                self._add_property(widget, 'styleSheet', 'string', style)

        # 添加文本
        if widget_info.text:
            if widget_info.class_name == 'QGroupBox':
                self._add_property(widget, 'title', 'string', widget_info.text)
            else:
                self._add_property(widget, 'text', 'string', widget_info.text)

        # 添加自定义属性
        for prop_name, prop_value in widget_info.properties.items():
            # 特殊处理iconSize属性，使用size类型
            if prop_name == 'iconSize':
                width, height = prop_value.split(',')
                self._add_icon_size_property(widget, int(width), int(height))
            # 特殊处理font属性
            elif prop_name == 'font':
                self._add_font_property(widget, prop_value)
            # 特殊处理pixmap属性（图片资源）
            elif prop_name == 'pixmap':
                self._add_pixmap_property(widget, prop_value)
            # 特殊处理scaledContents属性（bool类型）
            elif prop_name == 'scaledContents':
                self._add_property(widget, prop_name, 'bool', prop_value)
            # 特殊处理icon属性
            elif prop_name == 'icon':
                self._add_icon_property(widget, prop_value)
            else:
                self._add_property(widget, prop_name, 'string', prop_value)

        # 如果有子控件，添加布局
        if widget_info.children:
            self._add_layout(widget, widget_info)

    def _add_geometry(self, parent: ET.Element, x: int, y: int, width: int, height: int):
        """
        添加几何属性

        Args:
            parent: 父元素
            x: X坐标
            y: Y坐标
            width: 宽度
            height: 高度
        """
        rect = ET.SubElement(parent, 'property')
        rect.set('name', 'geometry')

        rect_value = ET.SubElement(rect, 'rect')
        self._add_coordinate(rect_value, 'x', x)
        self._add_coordinate(rect_value, 'y', y)
        self._add_coordinate(rect_value, 'width', width)
        self._add_coordinate(rect_value, 'height', height)

    def _add_coordinate(self, parent: ET.Element, name: str, value: int):
        """
        添加坐标值

        Args:
            parent: 父元素
            name: 坐标名称
            value: 坐标值
        """
        elem = ET.SubElement(parent, name)
        elem.text = str(value)

    def _add_icon_size_property(self, parent: ET.Element, width: int, height: int):
        """
        添加图标大小属性

        Args:
            parent: 父元素
            width: 宽度
            height: 高度
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'iconSize')

        size = ET.SubElement(prop, 'size')
        self._add_coordinate(size, 'width', width)
        self._add_coordinate(size, 'height', height)

    def _add_font_property(self, parent: ET.Element, font_str: str):
        """
        添加字体属性

        Args:
            parent: 父元素
            font_str: 字体字符串，如 "Arial-Black, 30, bold"
        """
        # 解析字体字符串
        parts = [p.strip() for p in font_str.split(',')]

        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'font')

        font = ET.SubElement(prop, 'font')

        # 解析字体族
        family = parts[0] if parts else 'Arial'
        family_elem = ET.SubElement(font, 'family')
        family_elem.text = family

        # 解析字体大小
        if len(parts) > 1:
            point_size_elem = ET.SubElement(font, 'pointsize')
            try:
                point_size_elem.text = str(int(parts[1]))
            except ValueError:
                point_size_elem.text = parts[1]

        # 解析字体粗细
        if len(parts) > 2:
            weight_elem = ET.SubElement(font, 'weight')
            weight_map = {
                'bold': '75',
                'bolder': '75',
                'normal': '50',
                'lighter': '25'
            }
            weight_val = weight_map.get(parts[2].lower(), '50')
            weight_elem.text = weight_val

            # 如果是粗体，添加bold属性
            if parts[2].lower() in ['bold', 'bolder']:
                bold_elem = ET.SubElement(font, 'bold')
                bold_elem.text = 'true'

    def _add_property(self, parent: ET.Element, name: str, prop_type: str, value: str):
        """
        添加属性

        Args:
            parent: 父元素
            name: 属性名
            prop_type: 属性类型
            value: 属性值
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', name)

        prop_value = ET.SubElement(prop, prop_type)
        prop_value.text = value

    def _add_spacing(self, parent: ET.Element, spacing: int):
        """
        添加间距

        Args:
            parent: 父元素
            spacing: 间距值
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'spacing')

        number = ET.SubElement(prop, 'number')
        number.text = str(spacing)

    def _add_margins(self, parent: ET.Element, left: int, top: int, right: int, bottom: int):
        """
        添加边距

        Args:
            parent: 父元素
            left: 左边距
            top: 上边距
            right: 右边距
            bottom: 下边距
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'leftMargin')

        number = ET.SubElement(prop, 'number')
        number.text = str(left)

        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'topMargin')

        number = ET.SubElement(prop, 'number')
        number.text = str(top)

        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'rightMargin')

        number = ET.SubElement(prop, 'number')
        number.text = str(right)

        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'bottomMargin')

        number = ET.SubElement(prop, 'number')
        number.text = str(bottom)

    def _add_spacer_item(self, parent: ET.Element, widget_info: WidgetInfo, parent_layout: str):
        """
        添加弹簧/间隔项

        Args:
            parent: 父元素
            widget_info: 控件信息
            parent_layout: 父布局类型
        """
        if parent.tag != 'layout':
            return

        item = ET.SubElement(parent, 'item')
        spacer = ET.SubElement(item, 'spacer')
        spacer.set('name', widget_info.name)

        # 设置方向
        orientation = 'Qt::Vertical' if parent_layout == 'vertical' else 'Qt::Horizontal'
        prop = ET.SubElement(spacer, 'property')
        prop.set('name', 'orientation')
        enum = ET.SubElement(prop, 'enum')
        enum.text = orientation

        # 设置大小提示
        prop = ET.SubElement(spacer, 'property')
        prop.set('name', 'sizeHint')
        prop.set('stdset', '0')
        size = ET.SubElement(prop, 'size')
        width = ET.SubElement(size, 'width')
        width.text = '20' if parent_layout == 'vertical' else '40'
        height = ET.SubElement(size, 'height')
        height.text = '40' if parent_layout == 'vertical' else '20'

    def _add_pixmap_property(self, parent: ET.Element, resource_path: str):
        """
        添加图片资源属性

        Args:
            parent: 父元素
            resource_path: 资源路径，如 :/images/icon.png
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'pixmap')
        pixmap = ET.SubElement(prop, 'pixmap')
        pixmap.set('resource', 'resources.qrc')
        pixmap.text = resource_path

    def _add_icon_property(self, parent: ET.Element, resource_path: str):
        """
        添加图标属性

        Args:
            parent: 父元素
            resource_path: 资源路径，如 :/images/icon.png
        """
        prop = ET.SubElement(parent, 'property')
        prop.set('name', 'icon')
        iconset = ET.SubElement(prop, 'iconset')
        iconset.set('resource', 'resources.qrc')
        normal_off = ET.SubElement(iconset, 'normaloff')
        normal_off.text = resource_path

    def _generate_stylesheet(self, layout_info: LayoutInfo) -> str:
        """
        生成Qt样式表

        Args:
            layout_info: 布局信息

        Returns:
            样式表字符串
        """
        styles = []

        # 背景色
        if layout_info.background_color:
            bg_color = self._convert_color(layout_info.background_color)
            styles.append(f"background-color: {bg_color};")

        # 边框
        if layout_info.border_width and layout_info.border_color:
            border_color = self._convert_color(layout_info.border_color)
            styles.append(f"border: {layout_info.border_width}px solid {border_color};")

        # 圆角
        if layout_info.border_radius:
            styles.append(f"border-radius: {layout_info.border_radius}px;")

        # 文本颜色
        if layout_info.color:
            text_color = self._convert_color(layout_info.color)
            styles.append(f"color: {text_color};")

        # 字体大小
        if layout_info.font_size:
            styles.append(f"font-size: {layout_info.font_size}px;")

        # 字体粗细
        if layout_info.font_weight:
            weight_map = {
                '400': 'normal',
                '500': 'medium',
                '600': 'semibold',
                '700': 'bold'
            }
            qt_weight = weight_map.get(layout_info.font_weight, 'normal')
            styles.append(f"font-weight: {qt_weight};")

        # 文本对齐
        if layout_info.text_align:
            styles.append(f"text-align: {layout_info.text_align};")

        return ' '.join(styles)

    def _convert_color(self, rgba_color: str) -> str:
        """
        转换颜色格式

        Args:
            rgba_color: RGBA格式颜色，如 rgba(244, 250, 255, 1)

        Returns:
            Qt格式颜色
        """
        # 解析rgba颜色
        import re
        match = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*[\d.]+)?\)', rgba_color)
        if match:
            r, g, b = match.groups()
            return f'rgb({r}, {g}, {b})'

        return rgba_color

    def _generate_widget_name(self, prefix: str = 'widget') -> str:
        """
        生成控件名称

        Args:
            prefix: 名称前缀

        Returns:
            控件名称
        """
        name = f'{prefix}_{self.widget_id_counter}'
        self.widget_id_counter += 1
        return name


def build_widget_tree_from_css(parser: CSSParser, selector_name: str) -> WidgetInfo:
    """
    根据CSS解析器构建控件树

    Args:
        parser: CSS解析器
        selector_name: 选择器名称

    Returns:
        控件信息
    """
    layout_info = parser.get_layout_info(selector_name)

    # 确定布局类型
    layout = 'vertical'  # 默认垂直布局
    if layout_info.flex_direction == 'row':
        layout = 'horizontal'

    # 确定控件类型
    class_name = 'QWidget'  # 默认QWidget

    # 创建控件信息
    widget_info = WidgetInfo(
        name=selector_name.replace('.', '').replace('#', ''),
        class_name=class_name,
        layout=layout,
        layout_info=layout_info
    )

    # 获取子选择器
    children_selectors = parser.get_children_selectors(selector_name)

    for child_selector in children_selectors:
        child_widget = build_widget_tree_from_css(parser, child_selector)
        widget_info.children.append(child_widget)

    return widget_info


if __name__ == '__main__':
    # 测试代码
    parser = CSSParser()
    parser.parse(open('/home/lrm/workspace/designToQt/em03_design/src/views/lanhu_shijuedamojixitong/assets/index.css').read())

    # 构建控件树
    widget_tree = build_widget_tree_from_css(parser, '.page')

    # 生成UI文件
    generator = QtUIGenerator(screen_width=1024, screen_height=600)
    generator.generate_ui_file(widget_tree, '/tmp/test_output.ui')

    print("UI文件已生成: /tmp/test_output.ui")