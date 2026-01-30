#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vue文件解析模块
解析Vue文件的HTML结构，提取元素信息
"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass
class VueElement:
    """Vue元素信息"""
    tag: str
    classes: List[str] = field(default_factory=list)
    text: str = ""
    children: List['VueElement'] = field(default_factory=list)
    attrs: Dict[str, str] = field(default_factory=dict)


class VueHTMLParser(HTMLParser):
    """Vue HTML解析器"""

    def __init__(self):
        super().__init__()
        self.root = None
        self.stack = []
        self.current_text = ""

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        classes = attrs_dict.get('class', '').split()

        element = VueElement(
            tag=tag,
            classes=classes,
            attrs=attrs_dict
        )

        if self.stack:
            self.stack[-1].children.append(element)
        else:
            self.root = element

        self.stack.append(element)

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_data(self, data):
        data = data.strip()
        if data and self.stack:
            # 清理 &nbsp; 等HTML实体
            data = data.replace('&nbsp;', ' ')
            if self.stack[-1].text:
                self.stack[-1].text += " " + data
            else:
                self.stack[-1].text = data


class VueParser:
    """Vue文件解析器"""

    def __init__(self):
        self.template = ""
        self.root_element = None
        self.elements_by_class = {}

    def parse_file(self, vue_file_path: str) -> VueElement:
        """
        解析Vue文件

        Args:
            vue_file_path: Vue文件路径

        Returns:
            根元素
        """
        with open(vue_file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 提取template部分
        match = re.search(r'<template>(.*?)</template>', content, re.DOTALL)
        if match:
            self.template = match.group(1)

        # 解析HTML
        parser = VueHTMLParser()
        parser.feed(self.template)
        self.root_element = parser.root

        # 建立类名索引
        self._build_class_index(self.root_element)

        return self.root_element

    def _build_class_index(self, element: VueElement, parent_path: str = ""):
        """建立类名到元素的索引"""
        if element is None:
            return

        for cls in element.classes:
            if cls not in self.elements_by_class:
                self.elements_by_class[cls] = []
            self.elements_by_class[cls].append(element)

        for child in element.children:
            self._build_class_index(child, parent_path)

    def get_element_by_class(self, class_name: str) -> Optional[VueElement]:
        """根据类名获取元素"""
        elements = self.elements_by_class.get(class_name, [])
        return elements[0] if elements else None

    def get_elements_by_class(self, class_name: str) -> List[VueElement]:
        """根据类名获取所有元素"""
        return self.elements_by_class.get(class_name, [])

    def find_buttons_in_element(self, element: VueElement) -> List[Tuple[str, str]]:
        """
        在元素中查找所有按钮（带文本的div）

        Returns:
            [(文本, 类名), ...]
        """
        buttons = []

        def find_buttons(el):
            # 如果是带有text-wrapper类且有文本的div，认为是按钮
            has_text_wrapper = any('text-wrapper' in cls for cls in el.classes)
            has_button_style = any(cls in ['text-wrapper_12', 'text-wrapper_13', 'text-wrapper_14',
                                           'text-wrapper_15', 'text-wrapper_25', 'text-wrapper_26',
                                           'text-wrapper_27', 'text-wrapper_28'] for cls in el.classes)

            if el.tag == 'div' and (has_text_wrapper or has_button_style):
                # 查找子元素中的文本
                text = self._get_all_text(el)
                if text:
                    buttons.append((text, el.classes[0] if el.classes else ''))

            for child in el.children:
                find_buttons(child)

        find_buttons(element)
        return buttons

    def find_toolbar_items(self, element: VueElement) -> List[Tuple[str, str]]:
        """
        在元素中查找工具栏项（图标+文字）

        Returns:
            [(文本, 颜色类名), ...]
        """
        items = []

        def find_items(el):
            # 查找image-wrapper或image-text类
            is_toolbar_item = any('image-wrapper' in cls or 'image-text' in cls for cls in el.classes)

            if is_toolbar_item:
                # 获取文本（在当前元素或相邻的span中）
                text = self._get_all_text(el)
                if text:
                    items.append((text, el.classes[0] if el.classes else ''))

            # 也检查独立的文本（如 text_65, text_66）
            is_toolbar_text = any(cls.startswith('text_') and cls not in ['text_1', 'text_2'] for cls in el.classes)
            if el.tag == 'span' and is_toolbar_text and el.text:
                # 检查是否是工具栏文本（通常在section_2或类似的工具栏区域）
                items.append((el.text, el.classes[0] if el.classes else ''))

            for child in el.children:
                find_items(child)

        find_items(element)
        return items

    def _get_all_text(self, element: VueElement) -> str:
        """递归获取元素中的所有文本"""
        texts = []
        if element.text:
            texts.append(element.text)
        for child in element.children:
            child_text = self._get_all_text(child)
            if child_text:
                texts.append(child_text)
        return ' '.join(texts).strip()

    def extract_left_panel_buttons(self) -> List[Dict]:
        """提取左侧面板的按钮信息"""
        buttons = []

        # 查找box_2（左侧底部按钮区域）
        box2_elements = self.get_elements_by_class('box_2')
        if box2_elements:
            box2 = box2_elements[0]
            for child in box2.children:
                if child.tag == 'div' and child.classes:
                    text = self._get_all_text(child)
                    if text:
                        # 从CSS类名推断颜色
                        color = self._get_button_color(child.classes[0])
                        buttons.append({
                            'text': text,
                            'class': child.classes[0],
                            'color': color
                        })

        # 也检查grid_5（如果存在）
        grid5_elements = self.get_elements_by_class('grid_5')
        if grid5_elements:
            grid5 = grid5_elements[0]
            for child in grid5.children:
                if child.tag == 'div' and child.classes:
                    text = self._get_all_text(child)
                    if text:
                        color = self._get_button_color(child.classes[0])
                        buttons.append({
                            'text': text,
                            'class': child.classes[0],
                            'color': color
                        })

        return buttons

    def extract_toolbar_buttons(self) -> List[Dict]:
        """提取右侧工具栏的按钮信息"""
        buttons = []

        # 查找section_2（右侧工具栏）或box_18
        toolbar_elements = self.get_elements_by_class('section_2')
        if not toolbar_elements:
            toolbar_elements = self.get_elements_by_class('box_18')

        if toolbar_elements:
            toolbar = toolbar_elements[0]
            seen_texts = set()

            def extract_from_toolbar(el):
                # 查找image-wrapper（图标容器）
                if any('image-wrapper' in cls for cls in el.classes):
                    # 图标容器，跳过，但查找后续文本
                    pass
                # 查找文本元素
                elif el.tag == 'span' and el.text and el.text not in seen_texts:
                    text = el.text.strip()
                    if text:
                        seen_texts.add(text)
                        # 查找父元素的颜色
                        parent_class = el.classes[0] if el.classes else ''
                        buttons.append({
                            'text': text,
                            'class': parent_class,
                            'color': self._guess_toolbar_color(text)
                        })

                for child in el.children:
                    extract_from_toolbar(child)

            extract_from_toolbar(toolbar)

        return buttons

    def extract_bottom_buttons(self) -> List[Dict]:
        """提取底部按钮区域的按钮信息"""
        buttons = []

        # 查找grid_1或grid_6（底部按钮网格）
        grid_elements = self.get_elements_by_class('grid_1')
        if not grid_elements:
            grid_elements = self.get_elements_by_class('grid_6')

        if grid_elements:
            grid = grid_elements[0]
            for child in grid.children:
                if child.tag == 'div' and child.classes:
                    text = self._get_all_text(child)
                    if text:
                        buttons.append({
                            'text': text,
                            'class': child.classes[0]
                        })

        return buttons

    def _get_button_color(self, class_name: str) -> str:
        """根据类名返回按钮颜色"""
        color_map = {
            'text-wrapper_12': 'rgb(255, 0, 0)',      # 急停 - 红色
            'text-wrapper_13': 'rgb(118, 93, 255)',   # 识别 - 紫色
            'text-wrapper_14': 'rgb(0, 150, 251)',    # 对焦 - 蓝色
            'text-wrapper_15': 'rgb(0, 207, 8)',      # 全局 - 绿色
        }
        return color_map.get(class_name, 'rgb(0, 150, 251)')

    def _guess_toolbar_color(self, text: str) -> str:
        """根据工具文本猜测颜色"""
        color_map = {
            '绘制': 'rgb(164, 134, 246)',
            '绘图': 'rgb(164, 134, 246)',
            '模板': 'rgb(55, 210, 80)',
            '控制': 'rgb(55, 210, 80)',
            '图形': 'rgb(254, 92, 88)',
            '运行': 'rgb(0, 150, 251)',
            '设置': 'rgb(246, 134, 245)',
        }
        return color_map.get(text, 'rgb(0, 150, 251)')

    def extract_images(self) -> List[Dict]:
        """
        提取所有图片信息

        Returns:
            [{'src': 图片路径, 'class': CSS类名, 'context': 上下文信息}, ...]
        """
        images = []

        def find_images(el, parent_text=''):
            if el.tag == 'img':
                src = el.attrs.get('src', '')
                if src:
                    # 获取相邻的文本（用于判断图片用途）
                    context_text = parent_text
                    images.append({
                        'src': src,
                        'class': el.classes[0] if el.classes else '',
                        'context': context_text
                    })

            # 获取当前元素的文本作为子元素的上下文
            current_text = el.text or parent_text
            for child in el.children:
                find_images(child, current_text)

        if self.root_element:
            find_images(self.root_element)

        return images

    def extract_menu_items_with_icons(self) -> List[Dict]:
        """
        提取带图标的菜单项（用于对话框左侧菜单）

        Returns:
            [{'text': 菜单文本, 'icon': 图标路径}, ...]
        """
        menu_items = []

        # 查找section_2（菜单区域）
        section2 = self.get_elements_by_class('section_2')
        if not section2:
            return menu_items

        def extract_menu_item(el):
            """提取单个菜单项"""
            # 查找 image-text_* 或 group_* 类的元素（图标+文字容器）
            is_menu_item = any('image-text' in cls or 'group_' in cls for cls in el.classes)

            if is_menu_item:
                icon_src = None
                text = None

                # 查找图标和文本
                for child in el.children:
                    if child.tag == 'img':
                        icon_src = child.attrs.get('src', '')
                    elif child.tag == 'span' and child.text:
                        text = child.text.strip()
                    # 递归查找嵌套的图标和文本
                    for subchild in child.children:
                        if subchild.tag == 'img':
                            icon_src = subchild.attrs.get('src', '')
                        elif subchild.tag == 'span' and subchild.text:
                            text = subchild.text.strip()

                if text:
                    menu_items.append({
                        'text': text,
                        'icon': icon_src,
                        'class': el.classes[0] if el.classes else ''
                    })

            for child in el.children:
                extract_menu_item(child)

        for el in section2:
            extract_menu_item(el)

        return menu_items

    def get_image_purpose(self, img_class: str) -> str:
        """
        根据图片类名判断图片用途

        Returns:
            'icon' | 'separator' | 'button' | 'background' | 'unknown'
        """
        # 分隔线图片通常是 image_1, image_2 等，且尺寸为 width:111px height:1px
        if img_class.startswith('image_'):
            return 'separator'
        # 标签图片通常是 label_1, label_2 等
        elif img_class.startswith('label_'):
            return 'icon'
        # 缩略图
        elif img_class.startswith('thumbnail_'):
            return 'icon'
        else:
            return 'unknown'


def parse_vue_file(vue_file_path: str) -> VueParser:
    """
    解析Vue文件

    Args:
        vue_file_path: Vue文件路径

    Returns:
        Vue解析器对象
    """
    parser = VueParser()
    parser.parse_file(vue_file_path)
    return parser


if __name__ == '__main__':
    # 测试代码
    import sys

    if len(sys.argv) > 1:
        vue_file = sys.argv[1]
    else:
        vue_file = '/home/lrm/workspace/designToQt/em03_design/src/views/lanhu_shijuedamojixitongbeifen/index.vue'

    parser = parse_vue_file(vue_file)

    print("左侧面板按钮:")
    for btn in parser.extract_left_panel_buttons():
        print(f"  - {btn['text']} ({btn['class']})")

    print("\n工具栏按钮:")
    for btn in parser.extract_toolbar_buttons():
        print(f"  - {btn['text']} ({btn.get('color', '')})")

    print("\n底部按钮:")
    for btn in parser.extract_bottom_buttons():
        print(f"  - {btn['text']} ({btn['class']})")
