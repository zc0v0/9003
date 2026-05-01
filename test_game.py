#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命运推演游戏 - 单元测试"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fate_divergence import (
    Element, HexCoord, Node, Trap, Enemy, 
    ProbabilityField, HexBoard, Game, 
    MUTUALLY_GENERATING, MUTUALLY_RESTRICTING,
    parse_element
)


def test_elements():
    print("=== 测试五行系统 ===")
    assert len(list(Element)) == 5, "应该有5个五行属性"
    
    for e in Element:
        print(f"  - {e.value}: {e.name}")
    
    print("\n相生关系验证:")
    for k, v in MUTUALLY_GENERATING.items():
        print(f"    {k.value} -> {v.value}")
    
    print("\n相克关系验证:")
    for k, v in MUTUALLY_RESTRICTING.items():
        print(f"    {k.value} -> {v.value}")
    
    assert MUTUALLY_RESTRICTING[Element.METAL] == Element.WOOD, "金应克木"
    assert MUTUALLY_RESTRICTING[Element.WOOD] == Element.EARTH, "木应克土"
    assert MUTUALLY_GENERATING[Element.METAL] == Element.WATER, "金应生水"
    
    print("  [OK] 五行系统测试通过")


def test_hex_coord():
    print("\n=== 测试六角坐标 ===")
    
    h1 = HexCoord(0, 0)
    h2 = HexCoord(1, 0)
    h3 = HexCoord(2, -1)
    
    assert h1.s == 0, "HexCoord(0,0)的s坐标应该是0"
    assert h2.s == -1, "HexCoord(1,0)的s坐标应该是-1"
    assert h3.s == -1, "HexCoord(2,-1)的s坐标应该是-1"
    
    print(f"  HexCoord(0,0) 邻居: {h1.get_neighbors()}")
    assert len(h1.get_neighbors()) == 6, "六边形应该有6个邻居"
    
    dist = h1.distance_to(h2)
    print(f"  距离(0,0)到(1,0): {dist}")
    assert dist == 1, "相邻六边形距离应该是1"
    
    board_radius = 4
    center = HexCoord(0, 0)
    valid_count = 0
    edge_count = 0
    
    for i in range(-board_radius, board_radius + 1):
        for j in range(-board_radius, board_radius + 1):
            pos = HexCoord(i, j)
            if abs(pos.s) <= board_radius:
                valid_count += 1
                if pos.distance_to(center) >= board_radius - 1:
                    edge_count += 1
    
    print(f"  有效位置数: {valid_count}")
    print(f"  边缘位置数: {edge_count}")
    
    h4 = HexCoord(0, 0)
    h5 = HexCoord(0, 0)
    assert h4 == h5, "相同坐标应该相等"
    assert hash(h4) == hash(h5), "相同坐标哈希值应该相等"
    
    print("  [OK] 六角坐标测试通过")


def test_node():
    print("\n=== 测试节点系统 ===")
    
    node = Node(Element.FIRE, power=1.5)
    
    assert node.element == Element.FIRE, "节点元素应该是火"
    assert node.power == 1.5, "节点力量应该是1.5"
    assert node.energy == 100.0, "节点初始能量应该是100"
    assert node.is_active == True, "节点初始应该是活跃状态"
    
    print(f"  节点元素: {node.element.value}")
    print(f"  节点能量: {node.energy}/{node.max_energy}")
    
    result = node.consume_energy(30)
    assert result == True, "消耗30能量应该成功"
    assert node.energy == 70.0, "消耗30后能量应该是70"
    print(f"  消耗30后: {node.energy}")
    
    node.regenerate(10)
    assert node.energy == 80.0, "恢复10后能量应该是80"
    print(f"  恢复10后: {node.energy}")
    
    result2 = node.consume_energy(100)
    assert result2 == False, "消耗100能量应该失败"
    assert node.is_active == False, "能量不足时应该休眠"
    print(f"  能量耗尽后活跃状态: {node.is_active}")
    
    node.regenerate(50)
    assert node.is_active == True, "恢复能量后应该重新活跃"
    print(f"  恢复后活跃状态: {node.is_active}")
    
    print("  [OK] 节点系统测试通过")


def test_enemy():
    print("\n=== 测试敌人系统 ===")
    
    enemy = Enemy("测试怪", Element.WOOD, 100, 100, 20, HexCoord(0, 1))
    
    assert enemy.name == "测试怪", "敌人名称应该正确"
    assert enemy.element == Element.WOOD, "敌人元素应该是木"
    assert enemy.hp == 100.0, "敌人初始HP应该是100"
    assert enemy.luck == 0.0, "敌人初始运气应该是0"
    assert enemy.is_alive == True, "敌人初始应该存活"
    assert enemy.confused == 0, "敌人初始不应该混乱"
    
    print(f"  敌人: {enemy.name} ({enemy.element.value})")
    print(f"  HP: {enemy.hp}/{enemy.max_hp}")
    print(f"  运气: {enemy.luck}")
    
    enemy.modify_luck(-20)
    assert enemy.luck == -20.0, "降低20运气后应该是-20"
    print(f"  降低20运气后: {enemy.luck}")
    
    enemy.modify_luck(30)
    assert enemy.luck == 10.0, "增加30运气后应该是10"
    print(f"  增加30运气后: {enemy.luck}")
    
    enemy.modify_luck(200)
    assert enemy.luck == 100.0, "运气上限应该是100"
    print(f"  运气上限: {enemy.luck}")
    
    enemy.modify_luck(-300)
    assert enemy.luck == -100.0, "运气下限应该是-100"
    print(f"  运气下限: {enemy.luck}")
    
    died = enemy.take_damage(30)
    assert died == False, "受到30伤害不应该死亡"
    assert enemy.hp == 70.0, "HP应该是70"
    print(f"  受到30伤害后: {enemy.hp}")
    
    died2 = enemy.take_damage(80)
    assert died2 == True, "受到80伤害应该死亡"
    assert enemy.hp == 0.0, "HP应该是0"
    assert enemy.is_alive == False, "应该标记为死亡"
    print(f"  死亡后HP: {enemy.hp}, 存活状态: {enemy.is_alive}")
    
    enemy2 = Enemy("测试怪2", Element.WOOD, 80, 80, 15, HexCoord(0, 0))
    action = enemy2.get_action()
    print(f"  行动选择: {action}")
    assert action in ["move", "attack", "idle"], "行动应该是有效类型"
    
    enemy2.confused = 2
    action2 = enemy2.get_action()
    print(f"  混乱时行动选择: {action2}")
    
    print("  [OK] 敌人系统测试通过")


def test_trap():
    print("\n=== 测试陷阱系统 ===")
    
    trap = Trap(Element.FIRE, damage=25, activation_chance=0.3)
    
    assert trap.element == Element.FIRE, "陷阱元素应该是火"
    assert trap.damage == 25.0, "陷阱伤害应该是25"
    assert trap.activation_chance == 0.3, "触发概率应该是0.3"
    assert trap.triggered == False, "初始应该未触发"
    
    trap_name = trap.get_trap_name()
    print(f"  陷阱名称: {trap_name}")
    assert trap_name == "烈焰陷阱", "火属性陷阱应该叫烈焰陷阱"
    
    traps = {
        Element.METAL: "剑芒陷阱",
        Element.WOOD: "荆棘陷阱",
        Element.WATER: "冰冻陷阱",
        Element.FIRE: "烈焰陷阱",
        Element.EARTH: "落石陷阱",
    }
    
    for elem, expected_name in traps.items():
        t = Trap(element=elem)
        assert t.get_trap_name() == expected_name, f"{elem.value}陷阱名称应该是{expected_name}"
        print(f"  {elem.value} -> {t.get_trap_name()}")
    
    print("  [OK] 陷阱系统测试通过")


def test_board():
    print("\n=== 测试六角棋盘 ===")
    
    board = HexBoard(radius=2)
    
    assert board.radius == 2, "棋盘半径应该是2"
    assert len(board.nodes) == 0, "初始应该没有节点"
    assert len(board.traps) == 0, "初始应该没有陷阱"
    assert len(board.enemies) == 0, "初始应该没有敌人"
    
    pos1 = HexCoord(0, 0)
    pos2 = HexCoord(1, 0)
    pos3 = HexCoord(10, 10)
    
    assert board.is_valid_position(pos1) == True, "(0,0)应该是有效位置"
    assert board.is_valid_position(pos2) == True, "(1,0)应该是有效位置"
    assert board.is_valid_position(pos3) == False, "(10,10)应该是无效位置"
    
    print(f"  位置(0,0)是否有效: {board.is_valid_position(pos1)}")
    print(f"  位置(10,10)是否有效: {board.is_valid_position(pos3)}")
    
    result = board.place_node(pos1, Element.METAL)
    assert result == True, "放置节点应该成功"
    assert len(board.nodes) == 1, "应该有1个节点"
    assert len(board.traps) == 1, "应该有1个陷阱"
    print(f"  放置金节点到(0,0): 成功")
    
    result2 = board.place_node(pos1, Element.WOOD)
    assert result2 == False, "同一位置不能重复放置"
    print(f"  再次放置金节点到(0,0): 失败（已存在）")
    
    result3 = board.place_node(pos2, Element.WATER)
    assert result3 == True, "放置第二个节点应该成功"
    assert len(board.nodes) == 2, "应该有2个节点"
    assert len(board.traps) == 2, "应该有2个陷阱"
    print(f"  放置水节点到(1,0): 成功")
    
    print(f"  当前节点数: {len(board.nodes)}")
    print(f"  陷阱数: {len(board.traps)}")
    
    board2 = HexBoard(radius=4)
    enemy = board2.spawn_enemy()
    if enemy:
        print(f"  生成敌人: {enemy.name} ({enemy.element.value}) 在 {enemy.position}")
        assert len(board2.enemies) == 1, "应该有1个敌人"
    else:
        print(f"  无法生成敌人（可能边缘位置已被占满）")
    
    print("  [OK] 六角棋盘测试通过")


def test_probability_field():
    print("\n=== 测试概率场系统 ===")
    
    board = HexBoard(radius=3)
    
    pos_gold = HexCoord(0, 0)
    pos_wood = HexCoord(1, 0)
    board.place_node(pos_gold, Element.METAL)
    board.place_node(pos_wood, Element.WATER)
    
    enemy = Enemy("树精", Element.WOOD, 80, 80, 15, HexCoord(0, 1))
    board.enemies.append(enemy)
    
    board.update_probability_field()
    
    modifier = board.prob_field.calculate_luck_modifier(enemy, board.nodes)
    print(f"  金节点对木属性敌人的运气修正: {modifier}")
    print(f"  金节点位置: {pos_gold}")
    print(f"  敌人位置: {enemy.position}")
    print(f"  距离: {pos_gold.distance_to(enemy.position)}")
    print(f"  敌人当前运气: {enemy.luck}")
    
    assert MUTUALLY_RESTRICTING[Element.METAL] == Element.WOOD, "金克木"
    assert modifier <= 0, "金节点应该降低木属性敌人的运气"
    
    enemy2 = Enemy("水灵", Element.WATER, 80, 80, 15, HexCoord(-1, 0))
    board.enemies.append(enemy2)
    board.update_probability_field()
    
    modifier2 = board.prob_field.calculate_luck_modifier(enemy2, board.nodes)
    print(f"\n  金节点对水属性敌人的运气修正: {modifier2}")
    assert MUTUALLY_GENERATING[Element.METAL] == Element.WATER, "金生水"
    assert modifier2 >= 0, "金节点应该增加水属性敌人的运气（相生）"
    
    print("  [OK] 概率场系统测试通过")


def test_game():
    print("\n=== 测试游戏主类 ===")
    
    game = Game()
    
    assert game.turn == 1, "初始回合应该是1"
    assert game.player_energy == 100, "初始能量应该是100"
    assert game.enemies_defeated == 0, "初始击败数应该是0"
    assert game.target_defeats == 10, "目标击败数应该是10"
    assert game.game_over == False, "游戏初始未结束"
    assert game.victory == False, "初始未胜利"
    
    print(f"  游戏回合: {game.turn}")
    print(f"  玩家能量: {game.player_energy}")
    print(f"  击败敌人: {game.enemies_defeated}/{game.target_defeats}")
    
    success, msg = game.place_node_action(0, 0, Element.METAL)
    assert success == True, "放置节点应该成功"
    assert game.player_energy == 85, "消耗15能量后应该是85"
    print(f"  放置节点结果: {success} - {msg}")
    
    success2, msg2 = game.place_node_action(100, 100, Element.WATER)
    assert success2 == False, "无效位置放置应该失败"
    print(f"  放置到无效位置: {success2} - {msg2}")
    
    success3, msg3 = game.place_node_action(0, 0, Element.WOOD)
    assert success3 == False, "重复位置放置应该失败"
    print(f"  重复位置放置: {success3} - {msg3}")
    
    energy_before = game.player_energy
    success4, _ = game.place_node_action(0, 1, Element.WATER)
    assert success4 == True, "放置到(0,1)应该成功"
    assert game.player_energy == energy_before - 15, "应该消耗15能量"
    
    success5, _ = game.place_node_action(0, 1, Element.FIRE)
    assert success5 == False, "重复放置到(0,1)应该失败"
    assert game.player_energy == energy_before - 15, "能量不应该变化"
    
    board_display = game.board.get_board_display()
    print(f"  棋盘显示长度: {len(board_display)} 字符")
    
    status_display = game.get_status_display()
    print(f"  状态显示长度: {len(status_display)} 字符")
    
    help_text = game.get_help()
    print(f"  帮助文本长度: {len(help_text)} 字符")
    assert "核心玩法" in help_text, "帮助应该包含核心玩法"
    assert "五行系统" in help_text, "帮助应该包含五行系统"
    
    print("  [OK] 游戏主类测试通过")


def test_chain_reaction():
    print("\n=== 测试连锁反应 ===")
    
    board = HexBoard(radius=3)
    
    pos1 = HexCoord(0, 0)
    board.place_node(pos1, Element.METAL)
    
    enemy = Enemy("树精", Element.WOOD, 30, 80, 15, pos1)
    enemy.luck = -80
    
    board.enemies.append(enemy)
    board.update_probability_field()
    
    print(f"  敌人: {enemy.name}")
    print(f"  元素: {enemy.element.value}")
    print(f"  HP: {enemy.hp}")
    print(f"  运气: {enemy.luck}")
    print(f"  位置: {enemy.position}")
    print(f"  金节点位置: {pos1}")
    print(f"  金克木: {MUTUALLY_RESTRICTING[Element.METAL] == Element.WOOD}")
    
    reactions = board.prob_field.trigger_chain_reaction(
        board.nodes, board.enemies, board.traps
    )
    
    print(f"  敌人HP: {enemy.hp}")
    print(f"  敌人是否存活: {enemy.is_alive}")
    print(f"  触发的事件数: {len(reactions)}")
    
    for r in reactions:
        print(f"    - {r}")
    
    print("  [OK] 连锁反应测试通过")


def test_parse_element():
    print("\n=== 测试元素解析 ===")
    
    test_cases = [
        ("金", Element.METAL),
        ("木", Element.WOOD),
        ("水", Element.WATER),
        ("火", Element.FIRE),
        ("土", Element.EARTH),
        ("Metal", Element.METAL),
        ("WATER", Element.WATER),
        ("fire", Element.FIRE),
        ("无效", None),
        ("", None),
    ]
    
    for input_str, expected in test_cases:
        result = parse_element(input_str)
        if expected:
            assert result == expected, f"'{input_str}'应该解析为{expected.value}"
            print(f"  '{input_str}' -> {result.value}")
        else:
            assert result is None, f"'{input_str}'应该解析为None"
            print(f"  '{input_str}' -> None（无效）")
    
    print("  [OK] 元素解析测试通过")


def test_end_to_end():
    print("\n=== 端到端测试 ===")
    
    game = Game()
    
    print("  放置防御节点...")
    game.place_node_action(0, 1, Element.METAL)
    game.place_node_action(1, 0, Element.WATER)
    game.place_node_action(-1, 0, Element.WOOD)
    game.place_node_action(0, -1, Element.FIRE)
    
    print(f"  当前节点数: {len(game.board.nodes)}")
    print(f"  剩余能量: {game.player_energy}")
    
    print("\n  模拟几个回合...")
    for i in range(3):
        events = game.end_turn()
        print(f"  回合 {game.turn - 1}: {len(events)} 个事件")
        for e in events:
            if "击败" in e or "死亡" in e or "毙命" in e:
                print(f"    - {e}")
    
    print(f"\n  最终状态:")
    print(f"    回合: {game.turn}")
    print(f"    击败敌人: {game.enemies_defeated}")
    print(f"    玩家能量: {game.player_energy}")
    print(f"    游戏结束: {game.game_over}")
    
    print("  [OK] 端到端测试通过")


def run_all_tests():
    print("=" * 60)
    print("    命运推演游戏 - 单元测试")
    print("=" * 60)
    
    tests = [
        test_elements,
        test_hex_coord,
        test_node,
        test_enemy,
        test_trap,
        test_board,
        test_probability_field,
        test_game,
        test_chain_reaction,
        test_parse_element,
        test_end_to_end,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n  [ERROR] {test_func.__name__} 测试失败: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"    测试结果: {passed} 通过, {failed} 失败")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
