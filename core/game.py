#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
游戏主逻辑模块 - 游戏核心玩法和状态管理
"""

import random
from typing import Dict, List, Optional, Tuple

from .constants import (
    Element, NODE_COST, TARGET_DEFEATS, BOARD_RADIUS, BASE_MAX_HITS
)
from .models import HexCoord, Node, Enemy
from .hex_board import HexBoard


class Game:
    """游戏主类"""
    
    def __init__(self):
        self.board = HexBoard(radius=BOARD_RADIUS)
        self.turn = 1
        self.player_energy = 100
        self.max_energy = 100
        self.game_over = False
        self.victory = False
        self.enemies_defeated = 0
        self.target_defeats = TARGET_DEFEATS
        self.base_hits = 0
        self.base_max_hits = BASE_MAX_HITS
        
    def get_board_display(self) -> str:
        return self.board.get_board_display()
    
    def get_status_display(self) -> str:
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"  回合: {self.turn} | 能量: {self.player_energy}/{self.max_energy}")
        lines.append(f"  击败敌人: {self.enemies_defeated}/{self.target_defeats}")
        lines.append(f"  基地受损: {self.base_hits}/{self.base_max_hits} {' [危险!]' if self.base_hits >= 7 else ''}")
        lines.append(f"{'='*60}")
        
        if self.board.enemies:
            lines.append("\n  [敌人状态]")
            for enemy in self.board.enemies:
                if enemy.is_alive:
                    luck_status = "好运" if enemy.luck >= 0 else "霉运"
                    status = "混乱" if enemy.confused > 0 else "正常"
                    lines.append(
                        f"    {enemy.name}({enemy.element.value}) | "
                        f"HP: {enemy.hp:.0f}/{enemy.max_hp:.0f} | "
                        f"运气: {enemy.luck:+.0f}({luck_status}) | "
                        f"状态: {status}"
                    )
        
        if self.board.nodes:
            lines.append("\n  [节点状态]")
            for pos, node in self.board.nodes.items():
                status = "活跃" if node.is_active else "休眠"
                lines.append(
                    f"    {pos} - {node.element.value} | "
                    f"能量: {node.energy:.0f}/{node.max_energy:.0f} | {status}"
                )
        
        return "\n".join(lines)
    
    def place_node_action(self, q: int, r: int, element: Element) -> Tuple[bool, str]:
        cost = NODE_COST
        
        if self.player_energy < cost:
            return False, f"能量不足！需要{cost}点能量，当前只有{self.player_energy}点。"
        
        pos = HexCoord(q, r)
        
        if pos == HexCoord(0, 0):
            return False, "不能在中心主基地位置放置节点！"
        
        if not self.board.is_valid_position(pos):
            return False, f"位置({q},{r})不在棋盘范围内！"
        
        if pos in self.board.nodes:
            return False, f"位置({q},{r})已有节点！"
        
        for enemy in self.board.enemies:
            if enemy.is_alive and enemy.position == pos:
                return False, f"位置({q},{r})有敌人，无法放置！"
        
        success = self.board.place_node(pos, element)
        if success:
            self.player_energy -= cost
            return True, f"成功在({q},{r})放置{element.value}属性节点！消耗{cost}能量。"
        
        return False, "放置失败！"
    
    def process_enemy_turn(self) -> List[str]:
        events = []
        
        alive_enemies = [e for e in self.board.enemies if e.is_alive]
        center = HexCoord(0, 0)
        
        for enemy in alive_enemies:
            if not enemy.is_alive:
                continue
            
            action = enemy.get_action()
            
            if action == "move":
                neighbors = enemy.position.get_neighbors()
                valid_moves = [n for n in neighbors if self.board.is_valid_position(n)]
                
                if valid_moves:
                    valid_moves.sort(key=lambda p: p.distance_to(center))
                    
                    occupied = set()
                    for e in self.board.enemies:
                        if e.is_alive and e != enemy:
                            occupied.add(e.position)
                    occupied.update(self.board.nodes.keys())
                    
                    valid_moves = [m for m in valid_moves if m not in occupied]
                    
                    if valid_moves:
                        luck_factor = enemy.luck / 100.0
                        
                        if luck_factor < -0.3:
                            random.shuffle(valid_moves)
                            events.append(f"[UNLUCKY] {enemy.name}因霉运而犹豫不决，随机移动...")
                        else:
                            valid_moves = valid_moves[:1]
                        
                        enemy.position = valid_moves[0]
                        events.append(f"[MOVE] {enemy.name}移动到了{enemy.position}")
                    
            elif action == "attack":
                if enemy.position.distance_to(center) <= 1:
                    damage = enemy.attack
                    if enemy.position.distance_to(center) == 0:
                        self.base_hits += 1
                        events.append(
                            f"[BASE_HIT] {enemy.name}攻入中心，攻击主基地！基地受损 {self.base_hits}/{self.base_max_hits}"
                        )
                        
                        if self.base_hits >= self.base_max_hits:
                            self.game_over = True
                            self.victory = False
                            events.append("[GAMEOVER] 主基地被摧毁，游戏结束！")
                    else:
                        self.player_energy -= damage
                        events.append(
                            f"[ATTACK] {enemy.name}发动攻击！玩家受到{damage}点伤害！"
                        )
                        
                        if self.player_energy <= 0:
                            self.player_energy = 0
                            self.game_over = True
                            self.victory = False
                            events.append("[GAMEOVER] 玩家能量耗尽，游戏结束！")
            
            elif action == "attack_ally":
                for other in alive_enemies:
                    if other != enemy and other.is_alive:
                        if enemy.position.distance_to(other.position) <= 1:
                            damage = enemy.attack * 0.7
                            other.take_damage(damage)
                            enemy.confused -= 1
                            
                            if not other.is_alive:
                                events.append(
                                    f"[FFA] 混乱的{enemy.name}击杀了同伴{other.name}！"
                                )
                                self.enemies_defeated += 1
                            else:
                                events.append(
                                    f"[FFA] 混乱的{enemy.name}攻击了{other.name}，造成{damage:.1f}点伤害！"
                                )
                            break
            
            elif action == "idle":
                if enemy.luck < -50:
                    self_damage = 5.0
                    enemy.take_damage(self_damage)
                    events.append(
                        f"[ACCIDENT] {enemy.name}霉运当头，自己绊倒了自己，受到{self_damage}点伤害！"
                    )
                    if not enemy.is_alive:
                        events.append(f"[DEATH] {enemy.name}竟然摔死了！")
                        self.enemies_defeated += 1
                else:
                    events.append(f"[IDLE] {enemy.name}原地休息...")
        
        return events
    
    def end_turn(self) -> List[str]:
        events = []
        
        self.board.update_probability_field()
        
        chain_events = self.board.prob_field.trigger_chain_reaction(
            self.board.nodes, self.board.enemies, self.board.traps
        )
        events.extend(chain_events)
        
        for enemy in self.board.enemies:
            if not enemy.is_alive:
                self.enemies_defeated += 1
        
        self.board.enemies = [e for e in self.board.enemies if e.is_alive]
        
        for pos, node in self.board.nodes.items():
            node.regenerate(10.0)
        
        for trap in self.board.traps.values():
            trap.triggered = False
        
        enemy_events = self.process_enemy_turn()
        events.extend(enemy_events)
        
        if self.enemies_defeated >= self.target_defeats:
            self.game_over = True
            self.victory = True
            events.append("\n[VICTORY] 恭喜！你成功击败了所有敌人！")
        
        if not self.game_over:
            if random.random() < 0.4 + (self.turn * 0.02):
                new_enemy = self.board.spawn_enemy()
                if new_enemy:
                    events.append(f"\n[SPAWN] 新敌人出现：{new_enemy.name}({new_enemy.element.value})在{new_enemy.position}！")
        
        self.player_energy = min(self.max_energy, self.player_energy + 10)
        self.turn += 1
        
        return events
    
    def get_help(self) -> str:
        return """
╔══════════════════════════════════════════════════════════════╗
║                    [命运推演 - 游戏说明]                        ║
╠══════════════════════════════════════════════════════════════╣
║                                                                 ║
║  【核心玩法】                                                    ║
║  - 玩家无法直接攻击敌人，需通过放置属性节点操控"概率场"          ║
║  - 降低敌人的"运气值"，让敌人因"霉运"触发陷阱或互相攻击          ║
║  - 目标：击败10个敌人                                           ║
║                                                                 ║
║  【五行系统】                                                    ║
║  相生关系：金->水->木->火->土->金（增强相邻属性）                ║
║  相克关系：金->木->土->水->火->金（克制对应属性敌人）            ║
║                                                                 ║
║  【节点效果】                                                    ║
║  - 金节点：克制木属性敌人，触发剑芒陷阱                          ║
║  - 木节点：克制土属性敌人，触发荆棘陷阱                          ║
║  - 水节点：克制火属性敌人，触发冰冻陷阱                          ║
║  - 火节点：克制金属性敌人，触发烈焰陷阱                          ║
║  - 土节点：克制水属性敌人，触发落石陷阱                          ║
║                                                                 ║
║  【操作说明】                                                    ║
║  - 放置节点：p q r 元素  例: p 0 1 金                          ║
║  - 结束回合：e                                                  ║
║  - 查看帮助：h                                                  ║
║  - 退出游戏：q                                                  ║
║                                                                 ║
║  【战术提示】                                                    ║
║  - 敌人走到节点位置时，可能触发陷阱（运气越低越容易触发）         ║
║  - 相克属性节点会大幅降低对应敌人的运气值                        ║
║  - 敌人运气极低时会混乱，可能攻击队友                           ║
║  - 合理利用相生关系可以形成连锁反应                              ║
║                                                                 ║
╚══════════════════════════════════════════════════════════════╝
"""
