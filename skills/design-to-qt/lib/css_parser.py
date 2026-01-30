#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CSS解析模块
解析CSS文件并提取布局信息，用于转换为Qt布局
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field


@dataclass
class CSSSelector:
    """CSS选择器"""
    name: str
    properties: Dict[str, str] = field(default_factory=dict)


@dataclass
class LayoutInfo:
    """布局信息"""
    width: Optional[int] = None
    height: Optional[int] = None
    margin_top: Optional[int] = None
    margin_left: Optional[int] = None
    margin_right: Optional[int] = None
    margin_bottom: Optional[int] = None
    padding_top: Optional[int] = None
    padding_left: Optional[int] = None
    padding_right: Optional[int] = None
    padding_bottom: Optional[int] = None
    background_color: Optional[str] = None
    border_radius: Optional[int] = None
    border_width: Optional[int] = None
    border_color: Optional[str] = None
    flex_direction: Optional[str] = None
    justify_content: Optional[str] = None
    align_items: Optional[str] = None
    text_align: Optional[str] = None
    font_size: Optional[int] = None
    font_weight: Optional[str] = None
    color: Optional[str] = None
    display: Optional[str] = None
    position: Optional[str] = None
    # 网格布局属性
    grid_row: Optional[int] = None
    grid_col: Optional[int] = None
    grid_rowspan: int = 1
    grid_colspan: int = 1
    # 额外布局属性
    spacing: Optional[int] = None
    stylesheet: Optional[str] = None  # 自定义样式表字符串


class CSSParser:
    """CSS解析器"""

    def __init__(self):
        self.selectors: Dict[str, CSSSelector] = {}
        self.css_content: str = ''  # 存储原始CSS内容，用于页面类型检测

    def parse(self, css_content: str) -> Dict[str, CSSSelector]:
        """
        解析CSS内容

        Args:
            css_content: CSS文件内容

        Returns:
            选择器字典
        """
        # 存储原始CSS内容（用于页面类型检测）
        self.css_content = css_content

        # 移除注释
        css_content = re.sub(r'/\*.*?\*/', '', css_content, flags=re.DOTALL)

        # 匹配选择器和规则
        pattern = r'([^{]+)\{([^}]+)\}'
        matches = re.findall(pattern, css_content)

        for selector_text, rules_text in matches:
            selector_name = selector_text.strip()
            properties = self._parse_properties(rules_text)

            if selector_name not in self.selectors:
                self.selectors[selector_name] = CSSSelector(name=selector_name)

            self.selectors[selector_name].properties.update(properties)

        return self.selectors

    def _parse_properties(self, rules_text: str) -> Dict[str, str]:
        """
        解析CSS属性

        Args:
            rules_text: 规则文本

        Returns:
            属性字典
        """
        properties = {}
        lines = rules_text.split(';')

        for line in lines:
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                properties[key.strip()] = value.strip()

        return properties

    def get_layout_info(self, selector_name: str) -> LayoutInfo:
        """
        获取选择器的布局信息

        Args:
            selector_name: 选择器名称

        Returns:
            布局信息对象
        """
        if selector_name not in self.selectors:
            return LayoutInfo()

        properties = self.selectors[selector_name].properties
        layout = LayoutInfo()

        # 解析尺寸
        layout.width = self._parse_size(properties.get('width'))
        layout.height = self._parse_size(properties.get('height'))

        # 解析margin属性（优先级高于单独的margin-*属性）
        margin = properties.get('margin')
        if margin:
            top, right, bottom, left = self.parse_margin(margin)
            layout.margin_top = top
            layout.margin_right = right
            layout.margin_bottom = bottom
            layout.margin_left = left
        else:
            # 解析单独的margin属性
            layout.margin_top = self._parse_size(properties.get('margin-top'))
            layout.margin_left = self._parse_size(properties.get('margin-left'))
            layout.margin_right = self._parse_size(properties.get('margin-right'))
            layout.margin_bottom = self._parse_size(properties.get('margin-bottom'))

        # 解析内边距
        layout.padding_top = self._parse_size(properties.get('padding-top'))
        layout.padding_left = self._parse_size(properties.get('padding-left'))
        layout.padding_right = self._parse_size(properties.get('padding-right'))
        layout.padding_bottom = self._parse_size(properties.get('padding-bottom'))

        # 解析背景色
        layout.background_color = properties.get('background-color')

        # 解析边框
        layout.border_radius = self._parse_size(properties.get('border-radius'))
        layout.border_width = self._parse_size(properties.get('border-width'))
        layout.border_color = properties.get('border-color')

        # 解析布局属性
        layout.flex_direction = properties.get('flex-direction')
        layout.justify_content = properties.get('justify-content')
        layout.align_items = properties.get('align-items')

        # 解析文本属性
        layout.text_align = properties.get('text-align')
        layout.font_size = self._parse_size(properties.get('font-size'))
        layout.font_weight = properties.get('font-weight')
        layout.color = properties.get('color')

        # 解析显示和定位
        layout.display = properties.get('display')
        layout.position = properties.get('position')

        return layout

    def _parse_size(self, size_str: Optional[str]) -> Optional[int]:
        """
        解析尺寸值，提取像素值

        Args:
            size_str: 尺寸字符串，如 "100px"

        Returns:
            像素值整数
        """
        if not size_str:
            return None

        # 提取数字部分
        match = re.search(r'(\d+(?:\.\d+)?)', size_str)
        if match:
            return int(float(match.group(1)))

        return None

    def parse_margin(self, margin_str: Optional[str]) -> Tuple[int, int, int, int]:
        """
        解析margin值

        Args:
            margin_str: margin字符串，如 "8px 0 0 15px" 或 "10px"

        Returns:
            (top, right, bottom, left) 四个方向的margin值
        """
        if not margin_str:
            return (0, 0, 0, 0)

        # 提取所有数字
        values = []
        for match in re.finditer(r'(\d+(?:\.\d+)?)', margin_str):
            values.append(int(float(match.group(1))))

        # 根据值的数量设置margin
        if len(values) == 1:
            # 一个值：所有方向
            return (values[0], values[0], values[0], values[0])
        elif len(values) == 2:
            # 两个值：上下 左右
            return (values[0], values[1], values[0], values[1])
        elif len(values) == 3:
            # 三个值：上 左右 下
            return (values[0], values[1], values[2], values[1])
        elif len(values) >= 4:
            # 四个值：上 右 下 左
            return (values[0], values[1], values[2], values[3])

        return (0, 0, 0, 0)

    def get_children_selectors(self, parent_selector: str) -> List[str]:
        """
        获取子选择器

        Args:
            parent_selector: 父选择器

        Returns:
            子选择器列表
        """
        children = []
        for selector in self.selectors:
            # 检查是否是子选择器（以父选择器开头）
            if selector.startswith(parent_selector + ' ') or \
               selector.startswith(parent_selector + '>'):
                children.append(selector)

        return children


def parse_css_file(css_file_path: str) -> CSSParser:
    """
    解析CSS文件

    Args:
        css_file_path: CSS文件路径

    Returns:
        CSS解析器对象
    """
    with open(css_file_path, 'r', encoding='utf-8') as f:
        css_content = f.read()

    parser = CSSParser()
    parser.parse(css_content)

    return parser


if __name__ == '__main__':
    # 测试代码
    parser = parse_css_file('/home/lrm/workspace/designToQt/em03_design/src/views/lanhu_shijuedamojixitong/assets/index.css')

    # 打印所有选择器
    print("所有选择器:")
    for selector_name in parser.selectors:
        print(f"  - {selector_name}")

    # 打印page的布局信息
    print("\nPage布局信息:")
    layout = parser.get_layout_info('.page')
    print(f"  Width: {layout.width}")
    print(f"  Height: {layout.height}")
    print(f"  Background: {layout.background_color}")