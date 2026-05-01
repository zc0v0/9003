#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命运推演 - 概率操控策略游戏
主入口文件
"""

import sys
import argparse


def main():
    parser = argparse.ArgumentParser(
        description='命运推演 - 概率操控策略游戏',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  python main.py          启动GUI界面
  python main.py --cli    启动命令行界面
        '''
    )
    parser.add_argument('--cli', action='store_true', help='使用命令行界面')
    parser.add_argument('--gui', action='store_true', help='使用图形界面（默认）')
    
    args = parser.parse_args()
    
    if args.cli:
        from ui.cli import run_cli
        run_cli()
    else:
        try:
            from ui.gui import run_gui
            run_gui()
        except ImportError as e:
            print(f"警告: 无法启动GUI界面: {e}")
            print("尝试使用命令行界面...")
            from ui.cli import run_cli
            run_cli()


if __name__ == "__main__":
    main()
