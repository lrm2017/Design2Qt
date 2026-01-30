#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UI预览模块
使用PyQt5直接加载.ui文件并截图
"""

import os
import sys
import time
from pathlib import Path
from typing import Optional

try:
    from PyQt5 import QtWidgets, uic
    from PyQt5.QtCore import Qt, QTimer
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtGui import QPixmap
except ImportError:
    print("需要安装 PyQt5: pip install PyQt5")
    sys.exit(1)


class UIPreview:
    """UI预览器"""

    def __init__(self, ui_file: str):
        self.ui_file = Path(ui_file)
        self.output_dir = self.ui_file.parent / 'qt_output'
        self.screenshot_path = self.output_dir / 'screenshot.png'

    def preview_and_screenshot(self, show_window: bool = True, delay_ms: int = 500) -> Optional[str]:
        """
        加载UI文件，显示窗口并截图

        Args:
            show_window: 是否显示窗口（无头模式下设为False）
            delay_ms: 截图前的延迟时间（毫秒）

        Returns:
            截图路径
        """
        if not self.ui_file.exists():
            print(f"UI文件不存在: {self.ui_file}")
            return None

        # 创建输出目录
        self.output_dir.mkdir(exist_ok=True)

        # 创建应用
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)

        # 加载UI文件
        try:
            window = uic.loadUi(str(self.ui_file))
        except Exception as e:
            print(f"加载UI文件失败: {e}")
            return None

        # 设置窗口属性
        window.setWindowTitle("视觉打磨机系统 - 预览")
        window.resize(1024, 600)

        if show_window:
            window.show()

        # 使用定时器延迟截图
        def take_screenshot():
            try:
                # 截取窗口
                pixmap = window.grab()
                pixmap.save(str(self.screenshot_path))
                print(f"截图已保存: {self.screenshot_path}")
            except Exception as e:
                print(f"截图失败: {e}")
            finally:
                # 关闭窗口
                window.close()
                app.quit()

        QTimer.singleShot(delay_ms, take_screenshot)

        # 运行事件循环
        app.exec_()

        if self.screenshot_path.exists():
            return str(self.screenshot_path)
        return None


def preview_ui(ui_file: str, show: bool = True, delay: int = 500) -> dict:
    """
    预览UI文件并截图

    Args:
        ui_file: UI文件路径
        show: 是否显示窗口
        delay: 截图延迟（毫秒）

    Returns:
        结果字典
    """
    previewer = UIPreview(ui_file)
    result = {'success': False, 'messages': []}

    screenshot = previewer.preview_and_screenshot(show_window=show, delay_ms=delay)
    if screenshot:
        result['success'] = True
        result['screenshot'] = screenshot
        result['messages'].append(f"预览成功，截图已保存: {screenshot}")
    else:
        result['messages'].append("预览失败")

    return result


def analyze_and_compare(ui_file: str, vue_file: str = None, css_file: str = None) -> dict:
    """
    分析UI文件并与设计对比

    Args:
        ui_file: 生成的UI文件
        vue_file: 原始Vue文件
        css_file: 原始CSS文件

    Returns:
        分析结果
    """
    import re

    ui_path = Path(ui_file)
    if not ui_path.exists():
        return {'error': 'UI文件不存在'}

    content = ui_path.read_text(encoding='utf-8')

    analysis = {
        'ui_file': str(ui_path),
        'widgets': [],
        'buttons': [],
        'labels': [],
        'colors': [],
        'layouts': [],
    }

    # 提取widget
    widgets = re.findall(r'<widget class="(\w+)" name="(\w+)"', content)
    analysis['widgets'] = widgets

    # 提取按钮和标签
    for cls, name in widgets:
        if cls == 'QPushButton':
            # 提取按钮文本 - 查找 <property name="text"> 下的 <string>
            pattern = f'name="{name}".*?<property name="text"[^>]*>\\s*<string>(.+?)</string>'
            text_match = re.search(pattern, content, re.DOTALL)
            text = text_match.group(1) if text_match else ''
            # 提取按钮样式
            style_pattern = f'name="{name}".*?<property name="styleSheet"[^>]*>\\s*<string>(.+?)</string>'
            style_match = re.search(style_pattern, content, re.DOTALL)
            style = style_match.group(1) if style_match else ''
            # 提取背景颜色
            bg_color = ''
            if style:
                bg_match = re.search(r'background-color:\s*(rgb\([^)]+\))', style)
                bg_color = bg_match.group(1) if bg_match else ''
            analysis['buttons'].append({
                'name': name,
                'text': text.strip().replace('\n', ' '),
                'bg_color': bg_color
            })
        elif cls == 'QLabel':
            pattern = f'name="{name}".*?<property name="text"[^>]*>\\s*<string>(.+?)</string>'
            text_match = re.search(pattern, content, re.DOTALL)
            text = text_match.group(1) if text_match else ''
            analysis['labels'].append({'name': name, 'text': text.strip()})

    # 提取颜色
    colors = re.findall(r'background-color:\s*(rgb\([^)]+\))', content)
    analysis['colors'] = list(set(colors))

    # 提取布局
    layouts = re.findall(r'<layout class="(\w+)" name="(\w+)"', content)
    analysis['layouts'] = layouts

    # 如果有Vue文件，进行对比
    if vue_file:
        vue_path = Path(vue_file)
        if vue_path.exists():
            vue_content = vue_path.read_text(encoding='utf-8')
            # 从Vue文件提取按钮文本
            vue_buttons = re.findall(r'<span[^>]*>([^<]+)</span>', vue_content)
            # 过滤掉纯数字和坐标等
            vue_buttons = [b.strip() for b in vue_buttons if b.strip() and not re.match(r'^[\d\.\s~]+$', b.strip())]
            analysis['vue_buttons'] = vue_buttons

    return analysis


def generate_comparison_report(analysis: dict) -> str:
    """生成对比报告"""
    report = []
    report.append("=" * 60)
    report.append("UI文件分析报告")
    report.append("=" * 60)

    # 按钮统计
    report.append(f"\n## 按钮 ({len(analysis.get('buttons', []))} 个)")
    for btn in analysis.get('buttons', []):
        color_info = f" [{btn.get('bg_color', '')}]" if btn.get('bg_color') else ''
        report.append(f"  - {btn['name']}: \"{btn['text']}\"{color_info}")

    # 颜色统计
    report.append(f"\n## 颜色 ({len(analysis.get('colors', []))} 种)")
    for color in analysis.get('colors', []):
        report.append(f"  - {color}")

    # 布局统计
    report.append(f"\n## 布局 ({len(analysis.get('layouts', []))} 个)")
    layout_count = {}
    for layout_cls, layout_name in analysis.get('layouts', []):
        layout_count[layout_cls] = layout_count.get(layout_cls, 0) + 1
    for cls, count in layout_count.items():
        report.append(f"  - {cls}: {count} 个")

    # 与Vue对比
    if 'vue_buttons' in analysis:
        report.append(f"\n## Vue设计稿按钮文本")
        for btn in analysis['vue_buttons'][:20]:  # 只显示前20个
            report.append(f"  - \"{btn}\"")

    report.append("\n" + "=" * 60)
    return '\n'.join(report)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='预览Qt UI文件并截图')
    parser.add_argument('ui_file', help='UI文件路径')
    parser.add_argument('--no-show', action='store_true', help='不显示窗口（用于无头环境）')
    parser.add_argument('--delay', type=int, default=1000, help='截图延迟（毫秒）')
    parser.add_argument('--vue', help='Vue文件路径（用于对比）')
    parser.add_argument('--css', help='CSS文件路径（用于对比）')
    parser.add_argument('--analyze-only', action='store_true', help='仅分析，不截图')

    args = parser.parse_args()

    # 分析UI文件
    analysis = analyze_and_compare(args.ui_file, args.vue, args.css)
    report = generate_comparison_report(analysis)
    print(report)

    # 截图
    if not args.analyze_only:
        print("\n正在预览UI文件...")
        result = preview_ui(args.ui_file, show=not args.no_show, delay=args.delay)
        for msg in result.get('messages', []):
            print(f"  - {msg}")
