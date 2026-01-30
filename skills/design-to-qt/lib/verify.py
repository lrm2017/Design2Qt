#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UI验证模块
编译运行Qt程序并截图，与原设计对比
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class UIVerifier:
    """UI验证器"""

    def __init__(self, project_dir: str):
        self.project_dir = Path(project_dir)
        self.ui_file = self.project_dir / 'index.ui'
        self.build_dir = self.project_dir / 'build'
        self.screenshot_path = self.project_dir / 'qt_output' / 'screenshot.png'

    def generate_cpp_files(self):
        """生成C++源文件"""
        # 读取UI文件获取根widget名称
        root_class = 'MainWindow'
        ui_class = 'Ui_MainWindow'

        # 生成main.cpp
        main_cpp = f'''#include <QApplication>
#include "mainwindow.h"

int main(int argc, char *argv[])
{{
    QApplication app(argc, argv);

    MainWindow window;
    window.setWindowTitle("视觉打磨机系统");
    window.resize(1024, 600);
    window.show();

    return app.exec();
}}
'''
        (self.project_dir / 'main.cpp').write_text(main_cpp, encoding='utf-8')

        # 生成mainwindow.h
        mainwindow_h = f'''#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QWidget>

namespace Ui {{
    class {root_class};
}}

class MainWindow : public QWidget
{{
    Q_OBJECT

public:
    MainWindow(QWidget *parent = nullptr);
    ~MainWindow();

private:
    Ui::{root_class} *ui;
}};

#endif // MAINWINDOW_H
'''
        (self.project_dir / 'mainwindow.h').write_text(mainwindow_h, encoding='utf-8')

        # 生成mainwindow.cpp
        mainwindow_cpp = f'''#include "mainwindow.h"
#include "ui_index.h"

MainWindow::MainWindow(QWidget *parent)
    : QWidget(parent)
    , ui(new Ui::{root_class})
{{
    ui->setupUi(this);
}}

MainWindow::~MainWindow()
{{
    delete ui;
}}
'''
        (self.project_dir / 'mainwindow.cpp').write_text(mainwindow_cpp, encoding='utf-8')

        print(f"已生成C++源文件")

    def build(self) -> bool:
        """编译项目"""
        print(f"开始编译项目...")

        # 创建build目录
        self.build_dir.mkdir(exist_ok=True)

        # 运行cmake
        cmake_result = subprocess.run(
            ['cmake', '..'],
            cwd=self.build_dir,
            capture_output=True,
            text=True
        )

        if cmake_result.returncode != 0:
            print(f"CMake失败: {cmake_result.stderr}")
            return False

        # 运行make
        make_result = subprocess.run(
            ['make', '-j4'],
            cwd=self.build_dir,
            capture_output=True,
            text=True
        )

        if make_result.returncode != 0:
            print(f"编译失败: {make_result.stderr}")
            return False

        print("编译成功!")
        return True

    def run_and_screenshot(self, timeout: int = 5) -> Optional[str]:
        """运行程序并截图"""
        executable = self.build_dir / 'VisualGrindingSystem'

        if not executable.exists():
            print(f"可执行文件不存在: {executable}")
            return None

        print(f"启动程序...")

        # 确保输出目录存在
        (self.project_dir / 'qt_output').mkdir(exist_ok=True)

        # 启动程序
        process = subprocess.Popen(
            [str(executable)],
            env={**os.environ, 'QT_QPA_PLATFORM': 'xcb'},
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        # 等待窗口显示
        time.sleep(2)

        # 使用scrot或import截图
        screenshot_file = str(self.screenshot_path)

        try:
            # 尝试使用scrot截图
            result = subprocess.run(
                ['scrot', '-u', screenshot_file],
                capture_output=True,
                timeout=5
            )
            if result.returncode != 0:
                # 尝试使用import
                result = subprocess.run(
                    ['import', '-window', 'root', screenshot_file],
                    capture_output=True,
                    timeout=5
                )
        except Exception as e:
            print(f"截图失败: {e}")

        # 等待一下再关闭
        time.sleep(1)

        # 关闭程序
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()

        if self.screenshot_path.exists():
            print(f"截图已保存: {screenshot_file}")
            return screenshot_file
        else:
            print("截图失败")
            return None

    def analyze_ui_file(self) -> Dict:
        """分析生成的UI文件"""
        if not self.ui_file.exists():
            return {}

        content = self.ui_file.read_text(encoding='utf-8')

        analysis = {
            'widgets': [],
            'layouts': [],
            'colors': [],
            'buttons': [],
            'labels': []
        }

        import re

        # 提取widget
        widgets = re.findall(r'<widget class="(\w+)" name="(\w+)"', content)
        analysis['widgets'] = widgets

        # 提取按钮
        for cls, name in widgets:
            if cls == 'QPushButton':
                analysis['buttons'].append(name)
            elif cls == 'QLabel':
                analysis['labels'].append(name)

        # 提取颜色
        colors = re.findall(r'background-color:\s*(rgb\([^)]+\))', content)
        analysis['colors'] = list(set(colors))

        # 提取布局
        layouts = re.findall(r'<layout class="(\w+)" name="(\w+)"', content)
        analysis['layouts'] = layouts

        return analysis

    def compare_with_design(self, vue_file: str, css_file: str) -> Dict:
        """与原设计对比"""
        from vue_parser import parse_vue_file
        from css_parser import parse_css_file

        vue_parser = parse_vue_file(vue_file)
        css_parser = parse_css_file(css_file)

        # 分析生成的UI
        ui_analysis = self.analyze_ui_file()

        # 分析原设计
        design_buttons = []
        design_buttons.extend([b['text'] for b in vue_parser.extract_left_panel_buttons()])
        design_buttons.extend([b['text'] for b in vue_parser.extract_toolbar_buttons()])
        design_buttons.extend([b['text'] for b in vue_parser.extract_bottom_buttons()])

        # 对比结果
        comparison = {
            'ui_buttons': ui_analysis.get('buttons', []),
            'design_buttons': design_buttons,
            'ui_colors': ui_analysis.get('colors', []),
            'match_status': {},
        }

        # 检查按钮是否匹配
        ui_button_count = len(ui_analysis.get('buttons', []))
        design_button_count = len(design_buttons)

        comparison['match_status']['button_count'] = {
            'ui': ui_button_count,
            'design': design_button_count,
            'match': ui_button_count >= design_button_count
        }

        return comparison

    def generate_report(self, comparison: Dict) -> str:
        """生成验证报告"""
        report = []
        report.append("=" * 50)
        report.append("UI验证报告")
        report.append("=" * 50)

        # 按钮数量对比
        btn_status = comparison.get('match_status', {}).get('button_count', {})
        report.append(f"\n## 按钮数量")
        report.append(f"  - UI文件: {btn_status.get('ui', 0)} 个")
        report.append(f"  - 设计稿: {btn_status.get('design', 0)} 个")
        report.append(f"  - 匹配: {'✓' if btn_status.get('match') else '✗'}")

        # 颜色列表
        report.append(f"\n## UI文件中的颜色")
        for color in comparison.get('ui_colors', []):
            report.append(f"  - {color}")

        # 设计稿按钮
        report.append(f"\n## 设计稿按钮")
        for btn in comparison.get('design_buttons', []):
            report.append(f"  - {btn}")

        report.append("\n" + "=" * 50)

        return '\n'.join(report)


def verify_ui(project_dir: str, vue_file: str = None, css_file: str = None,
              build: bool = True, screenshot: bool = True) -> Dict:
    """
    验证UI文件

    Args:
        project_dir: 项目目录
        vue_file: Vue文件路径
        css_file: CSS文件路径
        build: 是否编译
        screenshot: 是否截图

    Returns:
        验证结果
    """
    verifier = UIVerifier(project_dir)
    result = {'success': True, 'messages': []}

    # 生成C++文件
    verifier.generate_cpp_files()
    result['messages'].append("已生成C++源文件")

    # 分析UI文件
    ui_analysis = verifier.analyze_ui_file()
    result['ui_analysis'] = ui_analysis
    result['messages'].append(f"UI文件包含 {len(ui_analysis.get('buttons', []))} 个按钮")

    # 与设计对比
    if vue_file and css_file:
        comparison = verifier.compare_with_design(vue_file, css_file)
        result['comparison'] = comparison
        report = verifier.generate_report(comparison)
        result['report'] = report
        print(report)

    # 编译
    if build:
        if verifier.build():
            result['messages'].append("编译成功")

            # 截图
            if screenshot:
                screenshot_path = verifier.run_and_screenshot()
                if screenshot_path:
                    result['screenshot'] = screenshot_path
                    result['messages'].append(f"截图已保存: {screenshot_path}")
        else:
            result['success'] = False
            result['messages'].append("编译失败")

    return result


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='验证生成的Qt UI')
    parser.add_argument('project_dir', help='项目目录')
    parser.add_argument('--vue', help='Vue文件路径')
    parser.add_argument('--css', help='CSS文件路径')
    parser.add_argument('--no-build', action='store_true', help='不编译')
    parser.add_argument('--no-screenshot', action='store_true', help='不截图')

    args = parser.parse_args()

    result = verify_ui(
        args.project_dir,
        args.vue,
        args.css,
        build=not args.no_build,
        screenshot=not args.no_screenshot
    )

    print("\n验证完成!")
    for msg in result['messages']:
        print(f"  - {msg}")
