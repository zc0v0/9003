#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行界面模块
"""

from typing import Optional

from core.constants import Element
from core.game import Game


def parse_element(s: str) -> Optional[Element]:
    mapping = {
        "金": Element.METAL,
        "木": Element.WOOD,
        "水": Element.WATER,
        "火": Element.FIRE,
        "土": Element.EARTH,
        "metal": Element.METAL,
        "wood": Element.WOOD,
        "water": Element.WATER,
        "fire": Element.FIRE,
        "earth": Element.EARTH,
    }
    return mapping.get(s.lower())


def run_cli():
    print("\n" + "=" * 60)
    print("        [命运推演 - 概率操控策略游戏]")
    print("=" * 60)
    print("\n提示：输入 'h' 查看游戏说明，输入 'q' 退出游戏")
    
    game = Game()
    
    while not game.game_over:
        print(game.get_board_display())
        print(game.get_status_display())
        
        try:
            user_input = input("\n[操作] 请输入指令: ").strip().split()
        except EOFError:
            print("\n游戏结束。")
            break
        
        if not user_input:
            continue
            
        cmd = user_input[0].lower()
        
        if cmd == "q" or cmd == "quit":
            print("\n感谢游玩，再见！")
            break
            
        elif cmd == "h" or cmd == "help":
            print(game.get_help())
            try:
                input("\n按回车键继续...")
            except EOFError:
                pass
            
        elif cmd == "p" or cmd == "place":
            if len(user_input) < 4:
                print("[错误] 格式错误！用法: p q r 元素 (例: p 0 1 金)")
                continue
                
            try:
                q = int(user_input[1])
                r = int(user_input[2])
                element_str = user_input[3]
            except ValueError:
                print("[错误] 坐标必须是整数！")
                continue
            
            element = parse_element(element_str)
            if element is None:
                print(f"[错误] 无效的属性: {element_str}。请使用: 金、木、水、火、土")
                continue
            
            success, message = game.place_node_action(q, r, element)
            if success:
                print(f"[成功] {message}")
            else:
                print(f"[失败] {message}")
            
        elif cmd == "e" or cmd == "end":
            print("\n[回合结束] 命运之轮开始转动...")
            events = game.end_turn()
            
            if events:
                print("\n" + "-" * 50)
                for event in events:
                    print(event)
                print("-" * 50)
            
        else:
            print(f"[错误] 未知指令: {cmd}。输入 'h' 查看帮助。")
    
    if game.game_over:
        if game.victory:
            print("\n" + "=" * 60)
            print("        [恭喜通关！]")
            print("=" * 60)
            print(f"\n  总回合数: {game.turn - 1}")
            print(f"  击败敌人: {game.enemies_defeated}")
            print(f"  剩余能量: {game.player_energy}")
            print("\n  你成功掌握了命运的力量！")
        else:
            print("\n" + "=" * 60)
            print("        [游戏结束]")
            print("=" * 60)
            print(f"\n  坚持了 {game.turn - 1} 回合")
            print(f"  击败敌人: {game.enemies_defeated}/{game.target_defeats}")
            print("\n  命运无常，下次再战！")


if __name__ == "__main__":
    run_cli()
