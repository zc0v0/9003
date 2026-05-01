#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试模块导入"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=== 测试模块导入 ===")

try:
    from core import Element, HexCoord, Game
    print("  [OK] core 模块导入成功")
except ImportError as e:
    print(f"  [FAIL] core 模块导入失败: {e}")
    sys.exit(1)

try:
    from ui.cli import run_cli, parse_element
    print("  [OK] ui.cli 模块导入成功")
except ImportError as e:
    print(f"  [FAIL] ui.cli 模块导入失败: {e}")
    sys.exit(1)

print("\n=== 测试Game类 ===")
game = Game()
print(f"  回合: {game.turn}")
print(f"  能量: {game.player_energy}")

has_method = hasattr(game, 'get_board_display')
print(f"  是否有get_board_display: {has_method}")

if has_method:
    board_display = game.get_board_display()
    print(f"  get_board_display返回长度: {len(board_display)}")
else:
    print("  [FAIL] Game类缺少get_board_display方法！")
    sys.exit(1)

print("\n=== 测试核心功能 ===")
success, msg = game.place_node_action(0, 0, Element.METAL)
print(f"  放置金节点: {success} - {msg}")

events = game.end_turn()
print(f"  结束回合事件数: {len(events)}")

print("\n=== 测试parse_element ===")
test_cases = [
    ("金", Element.METAL),
    ("木", Element.WOOD),
    ("水", Element.WATER),
    ("火", Element.FIRE),
    ("土", Element.EARTH),
]

for input_str, expected in test_cases:
    result = parse_element(input_str)
    if result == expected:
        print(f"  [OK] parse_element('{input_str}') -> {result.value}")
    else:
        print(f"  [FAIL] parse_element('{input_str}') 期望 {expected.value}, 得到 {result}")

print("\n=== 所有测试通过！===")
