#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设计图转Qt Widget主脚本
将Vue/CSS设计转换为Qt的.ui文件
"""

import sys
import os
import json
import argparse
from pathlib import Path
from typing import Dict, List, Optional

# 添加lib目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from css_parser import CSSParser, LayoutInfo, parse_css_file
from qt_ui_generator import QtUIGenerator, WidgetInfo, build_widget_tree_from_css
from vue_parser import VueParser, parse_vue_file


class DesignToQtTransformer:
    """设计图到Qt转换器"""

    # 页面类型常量
    PAGE_TYPE_MAIN = 'main'      # 主界面
    PAGE_TYPE_DIALOG = 'dialog'  # 弹窗/对话框

    def __init__(self, screen_width: int = 1024, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.parser = None
        self.generator = None
        self.vue_parser = None  # Vue解析器
        self.page_type = None   # 页面类型
        self.dialog_info = None # 弹窗信息

    def _detect_page_type(self) -> str:
        """
        自动检测页面类型（主界面 or 弹窗）

        检测规则：
        1. 如果CSS中有半透明遮罩层（rgba背景带透明度）→ 弹窗
        2. 否则 → 主界面

        弹窗特征：有遮罩层（group_2的background-color带透明度）
        """
        # 检查group_2是否有半透明背景（遮罩层特征 - 弹窗的关键特征）
        group2_layout = self.parser.get_layout_info('.group_2')
        if group2_layout and group2_layout.background_color:
            bg = group2_layout.background_color
            # 检查是否有透明度（rgba中的alpha值小于1）
            if 'rgba' in bg:
                import re
                match = re.search(r'rgba\([^)]+,\s*(0\.\d+)\s*\)', bg)
                if match:
                    alpha = float(match.group(1))
                    if alpha < 1:
                        print(f"检测到遮罩层: {bg}")
                        # 继续查找弹窗区域信息
                        section1_layout = self.parser.get_layout_info('.section_1')
                        if section1_layout:
                            self.dialog_info = {
                                'width': section1_layout.width or 496,
                                'height': section1_layout.height or 420,
                                'border_radius': section1_layout.border_radius or 10
                            }
                            print(f"弹窗尺寸: {self.dialog_info['width']}x{self.dialog_info['height']}")
                        else:
                            # 使用默认弹窗尺寸
                            self.dialog_info = {'width': 496, 'height': 420, 'border_radius': 10}
                        return self.PAGE_TYPE_DIALOG

        return self.PAGE_TYPE_MAIN

    def transform(self, vue_file_path: str, output_path: str = None,
                 use_cmake: bool = True, use_qmake: bool = False):
        """
        转换Vue文件到Qt UI文件

        Args:
            vue_file_path: Vue文件路径
            output_path: 输出UI文件路径
            use_cmake: 是否生成CMakeLists.txt
            use_qmake: 是否生成.pro文件
        """
        print(f"开始转换: {vue_file_path}")

        # 解析Vue文件
        vue_dir = os.path.dirname(vue_file_path)
        css_file = os.path.join(vue_dir, 'assets', 'index.css')

        if not os.path.exists(css_file):
            print(f"错误: 找不到CSS文件: {css_file}")
            return False

        # 解析Vue文件（提取HTML结构）
        print(f"解析Vue文件: {vue_file_path}")
        self.vue_parser = parse_vue_file(vue_file_path)

        # 解析CSS
        print(f"解析CSS文件: {css_file}")
        self.parser = parse_css_file(css_file)

        # 自动检测页面类型
        self.page_type = self._detect_page_type()
        print(f"页面类型: {self.page_type}")

        # 根据页面类型构建控件树
        print("构建控件树...")
        if self.page_type == self.PAGE_TYPE_DIALOG:
            widget_tree = self._build_dialog_widget_tree()
            # 弹窗使用dialog.ui作为输出文件名
            if not output_path:
                output_path = os.path.join(os.path.dirname(vue_file_path), 'dialog.ui')
        else:
            widget_tree = self._build_smart_widget_tree()
            if not output_path:
                output_path = os.path.join(os.path.dirname(vue_file_path),
                                         f"{os.path.splitext(os.path.basename(vue_file_path))[0]}.ui")

        print(f"生成UI文件: {output_path}")

        # 根据页面类型设置生成器参数
        if self.page_type == self.PAGE_TYPE_DIALOG and self.dialog_info:
            self.generator = QtUIGenerator(
                self.dialog_info['width'],
                self.dialog_info['height']
            )
        else:
            self.generator = QtUIGenerator(self.screen_width, self.screen_height)

        self.generator.generate_ui_file(widget_tree, output_path)

        # 生成CMakeLists.txt（仅主界面）
        if use_cmake and self.page_type == self.PAGE_TYPE_MAIN:
            cmake_path = os.path.join(os.path.dirname(output_path), 'CMakeLists.txt')
            print(f"生成CMakeLists.txt: {cmake_path}")
            self._generate_cmake(cmake_path, output_path)

        # 生成.pro文件（仅主界面）
        if use_qmake and self.page_type == self.PAGE_TYPE_MAIN:
            pro_path = os.path.join(os.path.dirname(output_path),
                                   f"{os.path.splitext(os.path.basename(output_path))[0]}.pro")
            print(f"生成.pro文件: {pro_path}")
            self._generate_qmake(pro_path, output_path)

        # 生成资源文件（包含图片）
        qrc_path = os.path.join(os.path.dirname(output_path), 'resources.qrc')
        print(f"生成资源文件: {qrc_path}")
        self._generate_qrc(qrc_path, vue_dir)

        print("转换完成!")
        return True

    def _generate_qrc(self, qrc_path: str, vue_dir: str):
        """
        生成Qt资源文件(.qrc)

        Args:
            qrc_path: 资源文件路径
            vue_dir: Vue文件目录（包含assets/img）
        """
        import os

        # 查找所有图片
        img_dir = os.path.join(vue_dir, 'assets', 'img')
        if not os.path.exists(img_dir):
            return

        images = []
        for filename in os.listdir(img_dir):
            if filename.endswith(('.png', '.jpg', '.jpeg', '.svg', '.gif')):
                images.append(filename)

        if not images:
            return

        # 生成.qrc文件内容
        content = '<!DOCTYPE RCC>\n<RCC version="1.0">\n'
        content += '  <qresource prefix="/images">\n'

        for img in sorted(images):
            content += f'    <file alias="{img}">assets/img/{img}</file>\n'

        content += '  </qresource>\n</RCC>\n'

        with open(qrc_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def _build_smart_widget_tree(self) -> WidgetInfo:
        """
        智能构建控件树，符合Qt布局规范

        Returns:
            根控件信息
        """
        # 获取页面布局信息
        page_layout = self.parser.get_layout_info('.page')
        page_layout.spacing = 6

        # 获取box_17的margin值，作为主布局的边距
        box17_layout = self.parser.get_layout_info('.box_17')
        page_layout.margin_left = 10
        page_layout.margin_top = 10
        page_layout.margin_right = 10
        page_layout.margin_bottom = 10

        # 创建根控件
        root_widget = WidgetInfo(
            name='MainWindow',
            class_name='QWidget',
            layout='horizontal',
            layout_info=page_layout,
            text='视觉打磨机系统'
        )

        # 添加左侧面板（状态信息）- 固定宽度243px
        left_panel = self._create_left_panel()
        left_panel.layout_info.width = 243
        root_widget.children.append(left_panel)

        # 添加中央工作区（图像显示）- 可伸缩
        center_panel = self._create_center_panel()
        root_widget.children.append(center_panel)

        # 添加右侧面板（图纸管理）- 固定宽度320px
        right_panel = self._create_right_panel()
        right_panel.layout_info.width = 320
        root_widget.children.append(right_panel)

        return root_widget

    def _build_dialog_widget_tree(self) -> WidgetInfo:
        """
        构建弹窗/对话框的控件树

        Returns:
            根控件信息（QDialog）
        """
        # 获取弹窗信息
        width = self.dialog_info.get('width', 496) if self.dialog_info else 496
        height = self.dialog_info.get('height', 420) if self.dialog_info else 420
        border_radius = self.dialog_info.get('border_radius', 10) if self.dialog_info else 10

        # 提取弹窗标题
        title = self._extract_dialog_title()

        # 创建根控件（QDialog）
        dialog_layout = LayoutInfo()
        dialog_layout.width = width
        dialog_layout.height = height
        dialog_layout.spacing = 0
        dialog_layout.margin_left = 0
        dialog_layout.margin_top = 0
        dialog_layout.margin_right = 0
        dialog_layout.margin_bottom = 0
        dialog_layout.stylesheet = f'''
            QDialog {{
                background-color: rgb(255, 255, 255);
                border-radius: {border_radius}px;
            }}
        '''

        root_widget = WidgetInfo(
            name='ProcessSettingsDialog',
            class_name='QDialog',
            layout='vertical',
            layout_info=dialog_layout,
            text=title
        )

        # 创建标题栏
        title_bar = self._create_dialog_title_bar(title, border_radius)
        root_widget.children.append(title_bar)

        # 创建内容区（水平布局：左侧菜单 + 右侧表单）
        content_area = self._create_dialog_content()
        root_widget.children.append(content_area)

        return root_widget

    def _extract_dialog_title(self) -> str:
        """从Vue文件提取弹窗标题"""
        # 查找text-wrapper_1中的文本
        if self.vue_parser:
            wrapper1 = self.vue_parser.get_elements_by_class('text-wrapper_1')
            if wrapper1:
                for el in wrapper1:
                    text = self._get_element_text(el)
                    if text:
                        return text
        return '设置'

    def _get_element_text(self, element) -> str:
        """递归获取元素文本"""
        if hasattr(element, 'text') and element.text:
            return element.text.strip()
        if hasattr(element, 'children'):
            for child in element.children:
                text = self._get_element_text(child)
                if text:
                    return text
        return ''

    def _create_dialog_title_bar(self, title: str, border_radius: int) -> WidgetInfo:
        """创建弹窗标题栏"""
        layout = LayoutInfo()
        layout.stylesheet = f'''
            background-color: rgb(0, 150, 251);
            border-top-left-radius: {border_radius}px;
            border-top-right-radius: {border_radius}px;
        '''
        layout.height = 50

        title_bar = WidgetInfo(
            name='titleBar',
            class_name='QWidget',
            layout='horizontal',
            layout_info=layout
        )

        # 标题文本
        title_label_layout = LayoutInfo()
        title_label_layout.stylesheet = 'color: white; font-size: 20px; font-weight: bold; padding-left: 15px;'
        title_label = WidgetInfo(
            name='titleLabel',
            class_name='QLabel',
            layout='vertical',
            layout_info=title_label_layout,
            text=title
        )
        title_bar.children.append(title_label)

        return title_bar

    def _create_dialog_content(self) -> WidgetInfo:
        """创建弹窗内容区"""
        layout = LayoutInfo()
        layout.spacing = 0

        content = WidgetInfo(
            name='contentArea',
            class_name='QWidget',
            layout='horizontal',
            layout_info=layout
        )

        # 左侧菜单
        left_menu = self._create_dialog_menu()
        content.children.append(left_menu)

        # 右侧表单
        form_area = self._create_dialog_form()
        content.children.append(form_area)

        return content

    def _create_dialog_menu(self) -> WidgetInfo:
        """创建弹窗左侧菜单"""
        layout = LayoutInfo()
        layout.width = 112  # 与CSS中section_2的宽度匹配
        layout.spacing = 0
        layout.stylesheet = 'background-color: rgb(245, 245, 245);'

        menu = WidgetInfo(
            name='leftMenu',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout
        )

        # 从Vue提取带图标的菜单项
        menu_items_with_icons = []
        if self.vue_parser:
            menu_items_with_icons = self.vue_parser.extract_menu_items_with_icons()

        # 如果没有提取到带图标的菜单项，使用默认菜单
        if not menu_items_with_icons:
            menu_items = self._extract_dialog_menu_items()
            menu_items_with_icons = [{'text': item, 'icon': None} for item in menu_items]

        for i, item_info in enumerate(menu_items_with_icons):
            item_text = item_info['text']
            item_icon = item_info.get('icon', '')

            # 创建菜单项容器（水平布局：图标 + 文字）
            item_layout = LayoutInfo()
            item_layout.spacing = 8
            is_active = (item_text == '工艺')  # 工艺菜单默认激活

            if is_active:
                item_layout.stylesheet = '''
                    QWidget {
                        background-color: transparent;
                    }
                '''
            else:
                item_layout.stylesheet = '''
                    QWidget {
                        background-color: transparent;
                    }
                    QWidget:hover {
                        background-color: rgb(230, 230, 230);
                    }
                '''

            item_widget = WidgetInfo(
                name=f'menuItem_{item_text}',
                class_name='QWidget',
                layout='horizontal',
                layout_info=item_layout
            )

            # 添加图标（如果有）
            if item_icon:
                # 提取图标文件名
                icon_filename = os.path.basename(item_icon)
                icon_layout = LayoutInfo()
                icon_layout.width = 29
                icon_layout.height = 28
                icon_layout.stylesheet = f'border-image: url(:/images/{icon_filename});'

                icon_widget = WidgetInfo(
                    name=f'menuIcon_{item_text}',
                    class_name='QLabel',
                    layout='vertical',
                    layout_info=icon_layout
                )
                # 设置图标属性
                icon_widget.properties['pixmap'] = f':/images/{icon_filename}'
                icon_widget.properties['scaledContents'] = 'true'
                item_widget.children.append(icon_widget)

            # 添加文字
            text_layout = LayoutInfo()
            if is_active:
                text_layout.stylesheet = 'color: rgb(0, 150, 251); font-size: 20px; font-weight: 500;'
            else:
                text_layout.stylesheet = 'color: rgb(109, 109, 109); font-size: 20px;'

            text_widget = WidgetInfo(
                name=f'menuText_{item_text}',
                class_name='QLabel',
                layout='vertical',
                layout_info=text_layout,
                text=item_text
            )
            item_widget.children.append(text_widget)

            menu.children.append(item_widget)

            # 分隔线
            sep_layout = LayoutInfo()
            sep_layout.stylesheet = 'background-color: rgb(200, 200, 200); max-height: 1px;'
            sep = WidgetInfo(
                name=f'separator_{i}',
                class_name='QFrame',
                layout='vertical',
                layout_info=sep_layout
            )
            menu.children.append(sep)

        # 添加底部弹簧
        spacer_layout = LayoutInfo()
        spacer = WidgetInfo(
            name='menuSpacer',
            class_name='QSpacerItem',
            layout='vertical',
            layout_info=spacer_layout
        )
        menu.children.append(spacer)

        return menu

    def _extract_dialog_menu_items(self) -> List[str]:
        """从Vue提取弹窗菜单项"""
        items = []
        if self.vue_parser:
            # 查找section_2中的菜单项
            section2 = self.vue_parser.get_elements_by_class('section_2')
            if section2:
                for el in section2[0].children if section2 else []:
                    text = self._get_element_text(el)
                    if text and text not in items:
                        items.append(text)

        # 如果没有找到，使用默认菜单
        if not items:
            items = ['相机', '工艺', '操作', '系统']

        return items

    def _create_dialog_form(self) -> WidgetInfo:
        """创建弹窗右侧表单"""
        layout = LayoutInfo()
        layout.spacing = 10
        layout.margin_left = 20
        layout.margin_top = 15
        layout.margin_right = 20
        layout.margin_bottom = 15

        form = WidgetInfo(
            name='formArea',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout
        )

        # 从Vue提取表单内容
        form_sections = self._extract_dialog_form_sections()

        for section in form_sections:
            section_type = section.get('type', 'label')

            if section_type == 'title':
                # 标题
                title_layout = LayoutInfo()
                title_layout.stylesheet = 'font-size: 16px; font-weight: bold; color: rgb(0, 0, 0);'
                title_widget = WidgetInfo(
                    name=f'section_{section["text"]}',
                    class_name='QLabel',
                    layout='vertical',
                    layout_info=title_layout,
                    text=section['text']
                )
                form.children.append(title_widget)

            elif section_type == 'buttons':
                # 按钮组
                btn_row = self._create_button_row(section.get('buttons', []))
                form.children.append(btn_row)

            elif section_type == 'input':
                # 输入行
                input_row = self._create_input_row(section['label'], section.get('value', '0.00'))
                form.children.append(input_row)

            elif section_type == 'checkbox':
                # 复选框
                check_layout = LayoutInfo()
                check_layout.stylesheet = 'font-size: 14px;'
                check_widget = WidgetInfo(
                    name=f'check_{section["text"]}',
                    class_name='QCheckBox',
                    layout='vertical',
                    layout_info=check_layout,
                    text=section['text']
                )
                form.children.append(check_widget)

        return form

    def _extract_dialog_form_sections(self) -> List[Dict]:
        """从Vue提取表单内容结构"""
        sections = []

        if self.vue_parser:
            # 尝试从Vue文件动态提取表单结构
            # box_8 是表单主容器
            form_content = self.vue_parser.get_elements_by_class('box_8')
            if form_content:
                # 提取已有的文本内容
                pass  # TODO: 实现动态提取

        # 检查哪个按钮是激活状态（通过CSS背景色判断）
        # text-wrapper_3 有 background-color: rgba(0, 150, 251, 1) 表示激活
        btn_states = {}
        for i, wrapper in enumerate(['text-wrapper_2', 'text-wrapper_3', 'text-wrapper_4']):
            layout = self.parser.get_layout_info(f'.{wrapper}')
            if layout and layout.background_color:
                bg = layout.background_color
                # 有背景色且不是透明的，表示激活
                if '0, 150, 251' in bg or '#0096fb' in bg.lower():
                    btn_states[i] = True
                else:
                    btn_states[i] = False
            else:
                btn_states[i] = False

        # 默认表单结构（工艺设置）
        return [
            {'type': 'title', 'text': '加工模式'},
            {'type': 'buttons', 'buttons': [
                {'text': '环形内', 'active': btn_states.get(0, False)},
                {'text': '环形外', 'active': btn_states.get(1, True)},  # 默认环形外激活
                {'text': '平行', 'active': btn_states.get(2, False)}
            ]},
            {'type': 'title', 'text': '基本参数'},
            {'type': 'input', 'label': 'IC厚度（mm）', 'value': '0.00'},
            {'type': 'input', 'label': '刀具直径（mm）', 'value': '1.00'},
            {'type': 'input', 'label': '加工深度（mm）', 'value': '0.73'},
            {'type': 'title', 'text': '粗加工参数'},
            {'type': 'checkbox', 'text': '启用粗加工'},
            {'type': 'input', 'label': '单层深度（mm）', 'value': '0.34'},
        ]

    def _create_button_row(self, buttons: List[Dict]) -> WidgetInfo:
        """创建按钮行"""
        layout = LayoutInfo()
        layout.spacing = 10

        row = WidgetInfo(
            name='buttonRow',
            class_name='QWidget',
            layout='horizontal',
            layout_info=layout
        )

        for btn_info in buttons:
            btn_layout = LayoutInfo()
            if btn_info.get('active', False):
                btn_layout.stylesheet = '''
                    QPushButton {
                        background-color: rgb(0, 150, 251);
                        color: white;
                        border-radius: 4px;
                        padding: 8px 20px;
                        font-size: 14px;
                    }
                '''
            else:
                btn_layout.stylesheet = '''
                    QPushButton {
                        background-color: rgb(230, 230, 230);
                        color: rgb(100, 100, 100);
                        border-radius: 4px;
                        padding: 8px 20px;
                        font-size: 14px;
                    }
                '''

            btn = WidgetInfo(
                name=f'btn_{btn_info["text"]}',
                class_name='QPushButton',
                layout='vertical',
                layout_info=btn_layout,
                text=btn_info['text']
            )
            row.children.append(btn)

        return row

    def _create_input_row(self, label: str, value: str) -> WidgetInfo:
        """创建输入行"""
        layout = LayoutInfo()
        layout.spacing = 10

        row = WidgetInfo(
            name=f'row_{label}',
            class_name='QWidget',
            layout='horizontal',
            layout_info=layout
        )

        # 标签
        label_layout = LayoutInfo()
        label_layout.stylesheet = 'font-size: 14px; min-width: 120px;'
        label_widget = WidgetInfo(
            name=f'label_{label}',
            class_name='QLabel',
            layout='vertical',
            layout_info=label_layout,
            text=label
        )
        row.children.append(label_widget)

        # 输入框（使用QLineEdit代替QDoubleSpinBox以简化）
        input_layout = LayoutInfo()
        input_layout.stylesheet = 'font-size: 14px; padding: 5px; min-width: 100px;'
        input_widget = WidgetInfo(
            name=f'input_{label}',
            class_name='QLineEdit',
            layout='vertical',
            layout_info=input_layout,
            text=value
        )
        row.children.append(input_widget)

        return row

    def _create_left_panel(self) -> WidgetInfo:
        """创建左侧面板"""
        layout = LayoutInfo()
        layout.spacing = 6
        layout.margin_top = 10
        layout.margin_bottom = 10
        layout.margin_left = 0
        layout.margin_right = 0

        panel = WidgetInfo(
            name='leftPanel',
            class_name='QGroupBox',
            layout='vertical',
            layout_info=layout,
            text=''  # 不显示标题
        )

        # 添加退出按钮
        exit_btn = WidgetInfo(
            name='exitButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='退出程序'
        )
        exit_btn.layout_info.stylesheet = 'background-color: rgb(255, 117, 0); color: white; border-radius: 6px; font-size: 16px; font-weight: bold; min-height: 50px;'
        panel.children.append(exit_btn)

        # 添加状态信息组
        status_group = self._create_status_group()
        panel.children.append(status_group)

        # 添加按钮网格
        button_grid = self._create_button_grid()
        panel.children.append(button_grid)

        return panel

    def _create_status_group(self) -> WidgetInfo:
        """
        创建状态信息组 (对应Vue的box_1)
        结构：
        box_1 (flex-col, 带边框)
        ├── group_3 (时间显示)
        ├── text-wrapper_2 (当前任务)
        ├── image_1 (分隔线)
        ├── text-wrapper_3~10 (状态项)
        └── text-wrapper_11 (坐标)
        """
        # box_1 容器样式
        layout = LayoutInfo()
        layout.width = 214
        layout.spacing = 0
        layout.stylesheet = '''
            QWidget#statusBox {
                border: 1px solid rgb(151, 151, 151);
                border-radius: 8px;
                background-color: rgb(244, 250, 255);
            }
        '''

        group = WidgetInfo(
            name='statusBox',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout,
            text=''
        )

        # group_3: 时间显示（蓝色大字体，居中）
        time_layout = LayoutInfo()
        time_layout.stylesheet = 'color: rgb(0, 120, 251); font-size: 36px; font-weight: bold; qproperty-alignment: AlignCenter;'
        time_layout.margin_top = 3
        time_layout.margin_left = 44
        time_label = WidgetInfo(
            name='timeLabel',
            class_name='QLabel',
            layout='vertical',
            layout_info=time_layout,
            text='15  23  36'
        )
        group.children.append(time_label)

        # text-wrapper_2: 当前任务（灰色文本，水平布局）
        task_row_layout = LayoutInfo()
        task_row_layout.spacing = 0
        task_row_layout.margin_left = 11
        task_row_layout.margin_top = 4
        task_row = WidgetInfo(
            name='taskRow',
            class_name='QWidget',
            layout='horizontal',
            layout_info=task_row_layout
        )

        task_label_layout = LayoutInfo()
        task_label_layout.stylesheet = 'color: rgb(128, 128, 128); font-size: 19px;'
        task_label = WidgetInfo(
            name='taskLabel',
            class_name='QLabel',
            layout='vertical',
            layout_info=task_label_layout,
            text='当前任务：'
        )
        task_row.children.append(task_label)

        task_value_layout = LayoutInfo()
        task_value_layout.stylesheet = 'color: rgb(128, 128, 128); font-size: 19px;'
        task_value = WidgetInfo(
            name='taskValue',
            class_name='QLabel',
            layout='vertical',
            layout_info=task_value_layout,
            text='无'
        )
        task_row.children.append(task_value)
        group.children.append(task_row)

        # image_1: 分隔线
        separator_layout = LayoutInfo()
        separator_layout.stylesheet = 'background-color: rgb(151, 151, 151); min-height: 1px; max-height: 1px;'
        separator_layout.margin_left = 11
        separator_layout.margin_right = 9
        separator_layout.margin_top = 3
        separator = WidgetInfo(
            name='separator',
            class_name='QWidget',
            layout='vertical',
            layout_info=separator_layout
        )
        group.children.append(separator)

        # 状态列表 (text-wrapper_3 ~ text-wrapper_10)
        status_list = self._create_status_list()
        group.children.append(status_list)

        # text-wrapper_11: 坐标显示（X红 Y绿 Z蓝）
        coord_row_layout = LayoutInfo()
        coord_row_layout.spacing = 0
        coord_row_layout.margin_left = 12
        coord_row_layout.margin_top = 12
        coord_row_layout.margin_bottom = 11
        coord_row = WidgetInfo(
            name='coordRow',
            class_name='QWidget',
            layout='horizontal',
            layout_info=coord_row_layout
        )

        # X坐标
        x_label_layout = LayoutInfo()
        x_label_layout.stylesheet = 'color: rgb(0, 0, 0); font-size: 18px;'
        x_label = WidgetInfo(name='xLabel', class_name='QLabel', layout='vertical',
                            layout_info=x_label_layout, text='X:')
        coord_row.children.append(x_label)

        x_value_layout = LayoutInfo()
        x_value_layout.stylesheet = 'color: rgb(255, 33, 33); font-size: 18px; margin-right: 15px;'
        x_value = WidgetInfo(name='xValue', class_name='QLabel', layout='vertical',
                            layout_info=x_value_layout, text='0.0')
        coord_row.children.append(x_value)

        # Y坐标
        y_label_layout = LayoutInfo()
        y_label_layout.stylesheet = 'color: rgb(0, 0, 0); font-size: 18px;'
        y_label = WidgetInfo(name='yLabel', class_name='QLabel', layout='vertical',
                            layout_info=y_label_layout, text='Y:')
        coord_row.children.append(y_label)

        y_value_layout = LayoutInfo()
        y_value_layout.stylesheet = 'color: rgb(18, 231, 0); font-size: 18px; margin-right: 15px;'
        y_value = WidgetInfo(name='yValue', class_name='QLabel', layout='vertical',
                            layout_info=y_value_layout, text='0.0')
        coord_row.children.append(y_value)

        # Z坐标
        z_label_layout = LayoutInfo()
        z_label_layout.stylesheet = 'color: rgb(0, 0, 0); font-size: 18px;'
        z_label = WidgetInfo(name='zLabel', class_name='QLabel', layout='vertical',
                            layout_info=z_label_layout, text='Z:')
        coord_row.children.append(z_label)

        z_value_layout = LayoutInfo()
        z_value_layout.stylesheet = 'color: rgb(0, 64, 255); font-size: 18px;'
        z_value = WidgetInfo(name='zValue', class_name='QLabel', layout='vertical',
                            layout_info=z_value_layout, text='0.0')
        coord_row.children.append(z_value)

        group.children.append(coord_row)

        return group

    def _create_status_list(self) -> WidgetInfo:
        """
        创建状态列表
        设计规范：
        - 每行 width: 187px, 使用 flex-row justify-between
        - 标签 width: 99px, 黑色, 左对齐
        - 值在右侧, 根据状态着色
        """
        layout = LayoutInfo()
        layout.spacing = 7  # 行间距 margin: 7px
        layout.margin_left = 12

        list_widget = WidgetInfo(
            name='statusList',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout
        )

        # 状态值颜色映射
        value_colors = {
            '关闭': 'rgb(255, 0, 0)',      # 红色
            '停止': 'rgb(255, 0, 0)',      # 红色
            '空闲': 'rgb(0, 206, 34)',     # 绿色
        }

        # 添加各个状态项（每项是一个水平布局：标签 + 值）
        status_items = [
            ('主轴', '关闭'),
            ('程序', '停止'),
            ('设备', '空闲'),
            ('对刀', '57.94mm'),
            ('压力', '2.4g'),
            ('IC厚度', '0.00mm'),
            ('刀具直径', '0.00mm'),
            ('加工深度', '0.38mm'),
        ]

        for label, value in status_items:
            # 创建行容器 (模拟 flex-row justify-between)
            row_layout = LayoutInfo()
            row_layout.spacing = 0
            row_layout.width = 187
            row = WidgetInfo(
                name=f'status_{label}_row',
                class_name='QWidget',
                layout='horizontal',
                layout_info=row_layout
            )

            # 标签（黑色, 固定宽度99px）
            label_layout = LayoutInfo()
            label_layout.stylesheet = 'color: rgb(0, 0, 0); font-size: 18px; min-width: 99px; max-width: 99px;'
            label_widget = WidgetInfo(
                name=f'status_{label}_label',
                class_name='QLabel',
                layout='vertical',
                layout_info=label_layout,
                text=f'{label}：'
            )
            row.children.append(label_widget)

            # 值（根据状态着色, 靠右）
            value_color = value_colors.get(value, 'rgb(0, 0, 0)')
            value_layout = LayoutInfo()
            value_layout.stylesheet = f'color: {value_color}; font-size: 18px;'
            value_widget = WidgetInfo(
                name=f'status_{label}_value',
                class_name='QLabel',
                layout='vertical',
                layout_info=value_layout,
                text=value
            )
            row.children.append(value_widget)

            list_widget.children.append(row)

        return list_widget

    def _create_button_grid(self) -> WidgetInfo:
        """
        创建按钮网格（从Vue文件动态提取）
        布局：急停(左侧大按钮) | 识别/对焦(右侧垂直堆叠)
        """
        layout = LayoutInfo()
        layout.spacing = 10
        layout.margin_top = 12
        layout.margin_bottom = 12

        # 创建水平布局容器
        grid = WidgetInfo(
            name='buttonGrid',
            class_name='QWidget',
            layout='horizontal',
            layout_info=layout
        )

        # 从Vue文件动态提取按钮列表
        extracted_buttons = []
        if self.vue_parser:
            extracted_buttons = self.vue_parser.extract_left_panel_buttons()

        # 查找各按钮信息
        emergency_info = None
        other_buttons = []

        for btn_info in extracted_buttons:
            text = btn_info['text']
            if text == '急停':
                emergency_info = btn_info
            else:
                other_buttons.append(btn_info)

        # 如果没有提取到，使用默认值
        if not emergency_info:
            emergency_info = {'text': '急停', 'color': 'rgb(255, 0, 0)'}
        if not other_buttons:
            other_buttons = [
                {'text': '识别', 'color': 'rgb(118, 93, 255)'},
                {'text': '对焦', 'color': 'rgb(0, 150, 251)'},
            ]

        # 创建急停按钮（左侧大按钮，高度104px）
        emergency_btn = WidgetInfo(
            name='emergencyButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text=emergency_info['text']
        )
        emergency_color = emergency_info.get('color', 'rgb(255, 0, 0)')
        emergency_btn.layout_info.stylesheet = f'background-color: {emergency_color}; color: white; border-radius: 6px; font-weight: bold; font-size: 24px; min-width: 102px; min-height: 104px;'
        grid.children.append(emergency_btn)

        # 创建右侧垂直布局容器（识别/对焦）
        right_layout = LayoutInfo()
        right_layout.spacing = 6

        right_container = WidgetInfo(
            name='rightButtons',
            class_name='QWidget',
            layout='vertical',
            layout_info=right_layout
        )

        # 添加其他按钮到右侧容器（垂直堆叠）
        for btn_info in other_buttons:
            text = btn_info['text']
            color = btn_info.get('color', 'rgb(0, 150, 251)')
            name = self._generate_button_name(text)
            btn = WidgetInfo(
                name=name,
                class_name='QPushButton',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=text
            )
            btn.layout_info.stylesheet = f'background-color: {color}; color: white; border-radius: 6px; font-weight: bold; min-width: 102px; min-height: 45px;'
            right_container.children.append(btn)

        grid.children.append(right_container)

        return grid

    def _generate_button_name(self, text: str) -> str:
        """根据按钮文本生成按钮名称"""
        name_map = {
            '急停': 'emergencyButton',
            '识别': 'identifyButton',
            '对焦': 'focusButton',
            '全局': 'globalButton',
            '绘制': 'drawButton',
            '绘图': 'drawButton',
            '模板': 'templateButton',
            '控制': 'controlButton',
            '图形': 'graphicsButton',
            '运行': 'runButton',
            '设置': 'settingsButton',
            '参数设置': 'paramButton',
            '定位中心': 'centerButton',
            '另存为用户数据': 'saveButton',
        }
        return name_map.get(text, f'button_{text}')

    def _create_center_panel(self) -> WidgetInfo:
        """创建中间图像区域"""
        layout = self.parser.get_layout_info('.image_3')

        panel = WidgetInfo(
            name='centerPanel',
            class_name='QGroupBox',
            layout='vertical',
            layout_info=layout,
            text='工作区'
        )

        # 添加图像显示区域
        image_label = WidgetInfo(
            name='imageLabel',
            class_name='QLabel',
            layout='vertical',
            layout_info=layout,
            text='图像显示区域'
        )
        panel.children.append(image_label)

        return panel

    def _create_right_panel(self) -> WidgetInfo:
        """创建右侧面板（包含图纸管理区和工具栏）"""
        layout = LayoutInfo()
        layout.margin_top = 10
        layout.margin_bottom = 10
        layout.margin_left = 6
        layout.margin_right = 6

        panel = WidgetInfo(
            name='rightPanel',
            class_name='QGroupBox',
            layout='vertical',
            layout_info=layout,
            text=''
        )

        # ========== 上部区域：图纸信息 + 右侧工具栏（水平布局）==========
        upper_section = WidgetInfo(
            name='upperSection',
            class_name='QWidget',
            layout='horizontal',
            layout_info=LayoutInfo()
        )
        upper_section.layout_info.spacing = 8

        # ----- 左侧：图纸信息区域 -----
        drawing_area = self._create_drawing_info_area()
        upper_section.children.append(drawing_area)

        # ----- 右侧：垂直工具栏（绘制/模板/图形/运行/设置）-----
        tools_bar = self._create_vertical_toolbar()
        upper_section.children.append(tools_bar)

        panel.children.append(upper_section)

        # ========== 下部区域：底部按钮区（左侧网格 + 右侧打磨按钮）==========
        bottom_section = self._create_bottom_section()
        panel.children.append(bottom_section)

        return panel

    def _create_drawing_info_area(self) -> WidgetInfo:
        """创建图纸信息区域（左侧主内容）"""
        layout = LayoutInfo()
        layout.margin_top = 5
        layout.margin_bottom = 5

        area = WidgetInfo(
            name='drawingArea',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout
        )

        # 1. 图纸类型选择
        type_selector = WidgetInfo(
            name='typeSelector',
            class_name='QWidget',
            layout='horizontal',
            layout_info=LayoutInfo(),
        )
        type_selector.layout_info.spacing = 8

        type_buttons = [
            ('系统图纸', 'sysDrawing', True),   # 选中状态
            ('用户图纸', 'userDrawing', False),
            ('绘制图纸', 'newDrawing', False),
        ]

        for text, name, active in type_buttons:
            btn = WidgetInfo(
                name=name,
                class_name='QPushButton',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=text
            )
            if active:
                btn.layout_info.stylesheet = 'background-color: rgb(0, 150, 251); color: white; border-radius: 6px; padding: 8px; font-weight: bold;'
            else:
                btn.layout_info.stylesheet = 'background-color: rgb(178, 224, 255); color: rgb(154, 154, 154); border-radius: 6px; padding: 8px;'
            type_selector.children.append(btn)

        area.children.append(type_selector)

        # 2. 嵌套组信息（蓝色高亮框）
        nested_info = WidgetInfo(
            name='nestedInfo',
            class_name='QLabel',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='嵌套组1（外框+1内框）'
        )
        nested_info.layout_info.stylesheet = 'background-color: rgba(0, 150, 251, 0.1); border: 1px solid rgb(0, 150, 251); padding: 8px; border-radius: 4px; margin-top: 8px;'
        area.children.append(nested_info)

        # 3. 嵌套多边形组标题
        polygon_title = WidgetInfo(
            name='polygonTitle',
            class_name='QLabel',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='嵌套多边形组'
        )
        polygon_title.layout_info.stylesheet = 'font-weight: bold; margin-top: 6px; text-align: center;'
        area.children.append(polygon_title)

        # 4. 外框信息标题
        frame_title = WidgetInfo(
            name='frameInfoTitle',
            class_name='QLabel',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='外框信息'
        )
        frame_title.layout_info.stylesheet = 'background-color: rgba(0, 150, 251, 0.2); padding: 4px 12px; font-weight: bold; margin-top: 4px;'
        area.children.append(frame_title)

        # 5. 外框信息参数（不包含右侧按钮，按钮在垂直工具栏）
        info_area = WidgetInfo(
            name='infoArea',
            class_name='QWidget',
            layout='vertical',
            layout_info=LayoutInfo(),
        )

        params = [
            ('类型', '外框', 'typeLabel'),
            ('顶点数', '4', 'vertexLabel'),
            ('外框X范围', '91.22 ~ 106.12mm', 'xRangeLabel'),
            ('外框Y范围', '3.72 ~ 21.03mm', 'yRangeLabel'),
            ('外框尺寸', '14.90 ~ 17.31mm', 'sizeLabel'),
            ('外框深度', '1.71mm', 'depthLabel'),
            ('总加工深度', '1.71mm', 'totalDepthLabel'),
            ('打磨策略', '分层深度', 'strategyLabel'),
        ]

        for label_text, value_text, value_name in params:
            row_widget = WidgetInfo(
                name=f'{value_name}_row',
                class_name='QWidget',
                layout='horizontal',
                layout_info=LayoutInfo()
            )
            row_widget.layout_info.spacing = 8

            label = WidgetInfo(
                name=f'{value_name}_label',
                class_name='QLabel',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=f'{label_text}：'
            )
            label.layout_info.stylesheet = 'min-width: 80px;'
            row_widget.children.append(label)

            value = WidgetInfo(
                name=value_name,
                class_name='QLabel',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=value_text
            )
            row_widget.children.append(value)

            info_area.children.append(row_widget)

        area.children.append(info_area)

        # 6. 外框工艺标题
        process_title = WidgetInfo(
            name='processTitle',
            class_name='QLabel',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='外框工艺'
        )
        process_title.layout_info.stylesheet = 'background-color: rgba(0, 150, 251, 0.2); padding: 4px 12px; font-weight: bold; margin-top: 6px;'
        area.children.append(process_title)

        # 7. 工艺参数
        process_params = [
            ('刀具直径', '1.00mm', 'toolDiameter'),
            ('粗加工深度', '0.60mm', 'roughDepth'),
            ('精加工深度', '0.40mm', 'fineDepth'),
        ]

        for label_text, value_text, value_name in process_params:
            row_widget = WidgetInfo(
                name=f'{value_name}_row',
                class_name='QWidget',
                layout='horizontal',
                layout_info=LayoutInfo()
            )
            row_widget.layout_info.spacing = 8

            label = WidgetInfo(
                name=f'{value_name}_label',
                class_name='QLabel',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=f'{label_text}：'
            )
            label.layout_info.stylesheet = 'min-width: 80px;'
            row_widget.children.append(label)

            value = WidgetInfo(
                name=value_name,
                class_name='QLabel',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=value_text
            )
            row_widget.children.append(value)

            area.children.append(row_widget)

        return area

    def _create_vertical_toolbar(self) -> WidgetInfo:
        """创建右侧垂直工具栏（从Vue文件动态提取）"""
        layout = LayoutInfo()
        layout.width = 60
        layout.spacing = 6

        toolbar = WidgetInfo(
            name='verticalToolbar',
            class_name='QWidget',
            layout='vertical',
            layout_info=layout
        )

        # 从Vue文件动态提取工具栏按钮
        if self.vue_parser:
            extracted_tools = self.vue_parser.extract_toolbar_buttons()
            if extracted_tools:
                for tool_info in extracted_tools:
                    text = tool_info['text']
                    color = tool_info.get('color', 'rgb(0, 150, 251)')
                    name = self._generate_button_name(text)
                    btn = WidgetInfo(
                        name=name,
                        class_name='QPushButton',
                        layout='vertical',
                        layout_info=LayoutInfo(),
                        text=text
                    )
                    btn.layout_info.stylesheet = f'background-color: {color}; color: white; border-radius: 8px; min-width: 60px; min-height: 60px; font-weight: bold;'
                    toolbar.children.append(btn)
                return toolbar

        # 默认工具按钮（如果Vue解析失败）
        tools = [
            ('绘制', 'drawButton', 'rgb(164, 134, 246)'),      # 紫色
            ('模板', 'templateButton', 'rgb(55, 210, 80)'),    # 绿色
            ('图形', 'graphicsButton', 'rgb(254, 92, 88)'),    # 红色
            ('运行', 'runButton', 'rgb(0, 150, 251)'),         # 蓝色
            ('设置', 'settingsButton', 'rgb(246, 134, 245)'),  # 粉色
        ]

        for text, name, color in tools:
            btn = WidgetInfo(
                name=name,
                class_name='QPushButton',
                layout='vertical',
                layout_info=LayoutInfo(),
                text=text
            )
            btn.layout_info.stylesheet = f'background-color: {color}; color: white; border-radius: 8px; min-width: 60px; min-height: 60px; font-weight: bold;'
            toolbar.children.append(btn)

        return toolbar

    def _create_bottom_section(self) -> WidgetInfo:
        """创建底部按钮区域（左侧网格 + 右侧打磨按钮）"""
        layout = LayoutInfo()
        layout.spacing = 10
        layout.margin_top = 6

        section = WidgetInfo(
            name='bottomSection',
            class_name='QWidget',
            layout='horizontal',  # 左右布局
            layout_info=layout
        )

        # ----- 左侧：2x2网格按钮 -----
        grid = WidgetInfo(
            name='buttonGrid',
            class_name='QWidget',
            layout='grid',  # 使用网格布局
            layout_info=LayoutInfo()
        )
        grid.layout_info.spacing = 10

        # 第一行：参数设置 | 定位中心
        param_btn = WidgetInfo(
            name='paramButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='参数设置'
        )
        param_btn.layout_info.stylesheet = 'background-color: rgb(0, 150, 251); color: white; border-radius: 6px; min-height: 45px; font-weight: bold;'
        param_btn.layout_info.grid_row = 0
        param_btn.layout_info.grid_col = 0
        grid.children.append(param_btn)

        center_btn = WidgetInfo(
            name='centerButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='定位中心'
        )
        center_btn.layout_info.stylesheet = 'background-color: rgb(0, 150, 251); color: white; border-radius: 6px; min-height: 45px; font-weight: bold;'
        center_btn.layout_info.grid_row = 0
        center_btn.layout_info.grid_col = 1
        grid.children.append(center_btn)

        # 第二行：另存为用户数据（跨两列）
        save_btn = WidgetInfo(
            name='saveButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='另存为用户数据'
        )
        save_btn.layout_info.stylesheet = 'background-color: rgb(0, 150, 251); color: white; border-radius: 6px; min-height: 45px; font-weight: bold;'
        save_btn.layout_info.grid_row = 1
        save_btn.layout_info.grid_col = 0
        save_btn.layout_info.grid_colspan = 2
        grid.children.append(save_btn)

        section.children.append(grid)

        # ----- 右侧：打磨大按钮 -----
        grind_btn = WidgetInfo(
            name='mainActionButton',
            class_name='QPushButton',
            layout='vertical',
            layout_info=LayoutInfo(),
            text='打\n磨'  # 垂直文字
        )
        grind_btn.layout_info.stylesheet = 'background-color: rgb(0, 207, 8); color: white; font-size: 24px; font-weight: bold; border-radius: 8px; min-width: 84px; min-height: 100px;'
        section.children.append(grind_btn)

        return section

    def _generate_cmake(self, cmake_path: str, ui_file: str):
        """
        生成CMakeLists.txt

        Args:
            cmake_path: CMakeLists.txt路径
            ui_file: UI文件路径
        """
        content = f"""cmake_minimum_required(VERSION 3.16)
project(VisualGrindingSystem)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_AUTOUIC ON)

find_package(Qt5 REQUIRED COMPONENTS Widgets)

add_executable(${{PROJECT_NAME}}
    main.cpp
    mainwindow.cpp
    mainwindow.h
    {os.path.basename(ui_file)}
    resources.qrc
)

target_link_libraries(${{PROJECT_NAME}} Qt5::Widgets)
"""
        with open(cmake_path, 'w', encoding='utf-8') as f:
            f.write(content)

    def _generate_qmake(self, pro_path: str, ui_file: str):
        """
        生成.pro文件

        Args:
            pro_path: .pro文件路径
            ui_file: UI文件路径
        """
        content = f"""QT += widgets

TARGET = VisualGrindingSystem
TEMPLATE = app

SOURCES += \\
    main.cpp \\
    mainwindow.cpp

HEADERS += \\
    mainwindow.h

FORMS += \\
    {os.path.basename(ui_file)}

RESOURCES += \\
    resources.qrc

CONFIG += c++17
"""
        with open(pro_path, 'w', encoding='utf-8') as f:
            f.write(content)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='将Vue/CSS设计转换为Qt的.ui文件')
    parser.add_argument('input', help='输入的Vue组件路径')
    parser.add_argument('-o', '--output', help='输出的.ui文件路径')
    parser.add_argument('--width', type=int, default=1024, help='屏幕宽度')
    parser.add_argument('--height', type=int, default=600, help='屏幕高度')
    parser.add_argument('--cmake', action='store_true', default=True, help='生成CMakeLists.txt')
    parser.add_argument('--qmake', action='store_true', help='生成.pro文件')
    parser.add_argument('--no-cmake', action='store_true', help='不生成CMakeLists.txt')

    args = parser.parse_args()

    # 创建转换器
    transformer = DesignToQtTransformer(args.width, args.height)

    # 执行转换
    use_cmake = args.cmake and not args.no_cmake
    success = transformer.transform(
        args.input,
        args.output,
        use_cmake=use_cmake,
        use_qmake=args.qmake
    )

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()