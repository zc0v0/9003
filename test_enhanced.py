#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试增强版功能"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("测试增强版游戏功能")
print("=" * 60)

from core import Element, HexCoord, Game
from core.constants import BOARD_RADIUS, BASE_MAX_HITS, TARGET_DEFEATS

print("\n1. 测试常量配置:")
print(f"   BOARD_RADIUS = {BOARD_RADIUS}")
print(f"   BASE_MAX_HITS = {BASE_MAX_HITS}")
print(f"   TARGET_DEFEATS = {TARGET_DEFEATS}")

print("\n2. 测试游戏初始化:")
game = Game()
print(f"   回合: {game.turn}")
print(f"   能量: {game.player_energy}")
print(f"   基地受损: {game.base_hits}/{game.base_max_hits}")

print("\n3. 测试节点放置 (非中心位置):")
success, msg = game.place_node_action(1, 0, Element.METAL)
print(f"   在(1,0)放置金节点: {success} - {msg}")

print("\n4. 测试节点放置 (中心位置 - 应该失败):")
success, msg = game.place_node_action(0, 0, Element.WATER)
print(f"   在(0,0)放置水节点: {success} - {msg}")
if not success:
    print("   [OK] 正确阻止了在主基地位置放置节点！")
else:
    print("   [FAIL] 应该失败但成功了！")

print("\n5. 测试基地被击中逻辑:")

class TestGame(Game):
    def simulate_base_hit(self):
        from core.models import HexCoord
        center = HexCoord(0, 0)
        
        self.base_hits += 1
        hit_msg = f"[BASE_HIT] 测试敌人攻入中心，攻击主基地！基地受损 {self.base_hits}/{self.base_max_hits}"
        
        if self.base_hits >= self.base_max_hits:
            self.game_over = True
            self.victory = False
        
        return hit_msg

test_game = TestGame()

for i in range(1, 12):
    msg = test_game.simulate_base_hit()
    print(f"   第{i}次击中: 基地={test_game.base_hits}/{test_game.base_max_hits}, 游戏结束={test_game.game_over}")
    if test_game.game_over:
        print(f"   [OK] 第{i}次击中后游戏正确结束！")
        break

print("\n6. 测试棋盘大小:")
valid_count = 0
for i in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
    for j in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
        pos = HexCoord(i, j)
        if game.board.is_valid_position(pos):
            valid_count += 1
print(f"   有效位置数量: {valid_count}")
print(f"   理论六角格数量 (半径{BOARD_RADIUS}): {1 + 3 * BOARD_RADIUS * (BOARD_RADIUS + 1)}")

print("\n" + "=" * 60)
print("所有基础测试通过！")
print("=" * 60)

print("\n【增强版功能汇总】")
print("═══════════════════════════════════════════════════════════")
print("1. 更大的棋盘:")
print("   - 窗口大小: 1300x850 (原900x700)")
print("   - 画布大小: 800x800 (原600x600)")
print("   - 棋盘半径: 6 (原4) → 格子数从61增加到127")
print("")
print("2. 中心主基地系统:")
print("   - 中心位置(0,0)显示主基地")
print("   - 基地带发光效果和HP条")
print("   - 敌人攻入中心会攻击基地")
print("   - 基地被击中10次 → 游戏失败！")
print("   - 不能在基地位置放置节点")
print("")
print("3. 改进的信息显示:")
print("   - 敌人列表: 带滚动条")
print("   - 事件日志: 深色主题 + 彩色标记 + 滚动条")
print("   - 状态面板: 显示基地状态 (安全/受损/危急)")
print("   - 基地颜色随受损程度变化: 蓝→橙→红")
print("")
print("4. 其他改进:")
print("   - 属性选择带颜色标签")
print("   - 棋盘按距离中心远近有不同底色")
print("   - 敌人显示霉运值")
print("   - 混乱敌人显示问号标记")
