#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命运推演 - 概率操控策略游戏
核心机制：玩家通过放置属性节点来操控概率场，
诱导敌人触发"霉运"事件，实现间接攻击。
"""

import random
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Set
from collections import defaultdict


class Element(Enum):
    """五行属性 - 相生相克的核心"""
    METAL = "金"
    WOOD = "木"
    WATER = "水"
    FIRE = "火"
    EARTH = "土"


MUTUALLY_GENERATING = {
    Element.METAL: Element.WATER,
    Element.WATER: Element.WOOD,
    Element.WOOD: Element.FIRE,
    Element.FIRE: Element.EARTH,
    Element.EARTH: Element.METAL,
}

MUTUALLY_RESTRICTING = {
    Element.METAL: Element.WOOD,
    Element.WOOD: Element.EARTH,
    Element.EARTH: Element.WATER,
    Element.WATER: Element.FIRE,
    Element.FIRE: Element.METAL,
}


@dataclass
class HexCoord:
    """六角坐标 - 使用轴向坐标系统"""
    q: int
    r: int
    
    @property
    def s(self) -> int:
        return -self.q - self.r
    
    def distance_to(self, other: 'HexCoord') -> int:
        return max(
            abs(self.q - other.q),
            abs(self.r - other.r),
            abs(self.s - other.s)
        )
    
    def get_neighbors(self) -> List['HexCoord']:
        directions = [
            HexCoord(1, 0), HexCoord(1, -1), HexCoord(0, -1),
            HexCoord(-1, 0), HexCoord(-1, 1), HexCoord(0, 1)
        ]
        return [HexCoord(self.q + d.q, self.r + d.r) for d in directions]
    
    def __hash__(self):
        return hash((self.q, self.r))
    
    def __eq__(self, other):
        return isinstance(other, HexCoord) and (self.q, self.r) == (other.q, other.r)
    
    def __repr__(self):
        return f"({self.q},{self.r})"


@dataclass
class Node:
    """属性节点 - 玩家放置的核心单位"""
    element: Element
    power: float = 1.0
    energy: float = 100.0
    max_energy: float = 100.0
    is_active: bool = True
    chain_bonus: float = 1.0
    
    def get_element_color(self) -> str:
        colors = {
            Element.METAL: "[W]",
            Element.WOOD: "[G]",
            Element.WATER: "[B]",
            Element.FIRE: "[R]",
            Element.EARTH: "[Y]",
        }
        return colors[self.element]
    
    def consume_energy(self, amount: float) -> bool:
        if self.energy >= amount:
            self.energy -= amount
            return True
        self.is_active = False
        return False
    
    def regenerate(self, amount: float = 5.0):
        self.energy = min(self.max_energy, self.energy + amount)
        if self.energy > 0:
            self.is_active = True


@dataclass
class Trap:
    """陷阱 - 玩家通过概率场诱导触发"""
    element: Element
    damage: float = 20.0
    activation_chance: float = 0.1
    triggered: bool = False
    
    def get_trap_name(self) -> str:
        names = {
            Element.METAL: "剑芒陷阱",
            Element.WOOD: "荆棘陷阱",
            Element.WATER: "冰冻陷阱",
            Element.FIRE: "烈焰陷阱",
            Element.EARTH: "落石陷阱",
        }
        return names[self.element]


@dataclass
class Enemy:
    """敌人单位"""
    name: str
    element: Element
    hp: float
    max_hp: float
    attack: float
    position: HexCoord
    luck: float = 0.0
    action_probabilities: Dict[str, float] = field(default_factory=lambda: {
        "move": 0.6,
        "attack": 0.3,
        "idle": 0.1
    })
    is_alive: bool = True
    confused: int = 0
    
    def take_damage(self, amount: float) -> bool:
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.is_alive = False
            return True
        return False
    
    def modify_luck(self, delta: float):
        self.luck = max(-100.0, min(100.0, self.luck + delta))
    
    def get_action(self) -> str:
        luck_factor = self.luck / 100.0
        
        probs = self.action_probabilities.copy()
        
        if self.confused > 0:
            probs = {
                "attack_ally": 0.5,
                "move": 0.3,
                "idle": 0.2
            }
        elif luck_factor < -0.3:
            probs["move"] += luck_factor * 0.2
            probs["idle"] += abs(luck_factor) * 0.3
            
        total = sum(probs.values())
        normalized = {k: v / total for k, v in probs.items()}
        
        r = random.random()
        cumulative = 0.0
        for action, prob in normalized.items():
            cumulative += prob
            if r <= cumulative:
                return action
        return "idle"


@dataclass
class Hazard:
    """场地灾害"""
    name: str
    element: Element
    base_probability: float = 0.05
    damage: float = 15.0
    radius: int = 2


class ProbabilityField:
    """概率场系统 - 核心机制"""
    
    def __init__(self, board_radius: int = 4):
        self.board_radius = board_radius
        self.field: Dict[HexCoord, Dict[Element, float]] = defaultdict(lambda: defaultdict(float))
        self.chain_history: List[List[Tuple[Element, str]]] = []
        
    def update_field(self, nodes: Dict[HexCoord, Node], enemies: List[Enemy]):
        self.field.clear()
        
        for pos, node in nodes.items():
            if not node.is_active:
                continue
                
            element = node.element
            power = node.power * node.chain_bonus
            
            for i in range(-self.board_radius, self.board_radius + 1):
                for j in range(-self.board_radius, self.board_radius + 1):
                    target = HexCoord(i, j)
                    if abs(target.s) > self.board_radius:
                        continue
                        
                    dist = pos.distance_to(target)
                    if dist > 3:
                        continue
                        
                    attenuation = 1.0 - (dist * 0.2)
                    if attenuation <= 0:
                        continue
                    
                    self.field[target][element] += power * attenuation
                    
                    if element in MUTUALLY_GENERATING:
                        generated = MUTUALLY_GENERATING[element]
                        self.field[target][generated] += power * attenuation * 0.3
                    
                    if element in MUTUALLY_RESTRICTING:
                        restricted = MUTUALLY_RESTRICTING[element]
                        self.field[target][restricted] -= power * attenuation * 0.2
    
    def get_position_probability(self, pos: HexCoord, element: Element) -> float:
        return self.field[pos][element]
    
    def calculate_luck_modifier(self, enemy: Enemy, nodes: Dict[HexCoord, Node]) -> float:
        total_mod = 0.0
        
        for pos, node in nodes.items():
            if not node.is_active:
                continue
                
            dist = pos.distance_to(enemy.position)
            if dist > 3:
                continue
            
            if MUTUALLY_RESTRICTING.get(node.element) == enemy.element:
                total_mod -= (3 - dist) * 10
            
            if MUTUALLY_GENERATING.get(node.element) == enemy.element:
                total_mod += (3 - dist) * 5
        
        return total_mod
    
    def trigger_chain_reaction(self, nodes: Dict[HexCoord, Node], enemies: List[Enemy], traps: Dict[HexCoord, Trap]) -> List[str]:
        reactions = []
        chain_log = []
        
        for enemy in enemies:
            if not enemy.is_alive:
                continue
                
            for pos, trap in traps.items():
                if trap.triggered:
                    continue
                    
                dist = enemy.position.distance_to(pos)
                if dist != 0:
                    continue
                
                luck_factor = enemy.luck / 100.0
                activation_chance = trap.activation_chance
                
                if MUTUALLY_RESTRICTING.get(trap.element) == enemy.element:
                    activation_chance *= 2.0
                    
                if luck_factor < -0.5:
                    activation_chance *= (1.0 + abs(luck_factor) * 2)
                
                if random.random() < activation_chance:
                    trap.triggered = True
                    damage = trap.damage
                    
                    chain_bonus = 1.0
                    for node_pos, node in nodes.items():
                        if MUTUALLY_GENERATING.get(node.element) == trap.element:
                            if node_pos.distance_to(pos) <= 2:
                                chain_bonus += 0.3
                                chain_log.append((node.element, "相生加成"))
                    
                    final_damage = damage * chain_bonus
                    enemy.take_damage(final_damage)
                    
                    if not enemy.is_alive:
                        reactions.append(
                            f"[LUCK] 霉运爆发！{enemy.name}触发了{trap.get_trap_name()}，"
                            f"受到{final_damage:.1f}点伤害，当场毙命！"
                        )
                    else:
                        reactions.append(
                            f"[TRAP] {enemy.name}触发了{trap.get_trap_name()}，"
                            f"受到{final_damage:.1f}点伤害！剩余HP: {enemy.hp:.1f}"
                        )
                        
                        if random.random() < abs(luck_factor) * 0.3:
                            enemy.confused = 2
                            reactions.append(f"   [CONFUSE] {enemy.name}陷入混乱，可能会攻击队友！")
        
        for i, enemy1 in enumerate(enemies):
            if not enemy1.is_alive or enemy1.confused <= 0:
                continue
                
            for j, enemy2 in enumerate(enemies):
                if i == j or not enemy2.is_alive:
                    continue
                    
                dist = enemy1.position.distance_to(enemy2.position)
                if dist > 1:
                    continue
                
                if enemy1.get_action() == "attack_ally":
                    damage = enemy1.attack * 0.8
                    enemy2.take_damage(damage)
                    enemy1.confused -= 1
                    
                    if not enemy2.is_alive:
                        reactions.append(
                            f"[FFA] 混乱中的{enemy1.name}攻击了{enemy2.name}，"
                            f"造成{damage:.1f}点伤害，{enemy2.name}倒在了同伴手中！"
                        )
                    else:
                        reactions.append(
                            f"[FFA] 混乱中的{enemy1.name}攻击了{enemy2.name}，"
                            f"造成{damage:.1f}点伤害！{enemy2.name}剩余HP: {enemy2.hp:.1f}"
                        )
        
        if chain_log:
            self.chain_history.append(chain_log)
            
        return reactions


class HexBoard:
    """六角棋盘系统"""
    
    def __init__(self, radius: int = 4):
        self.radius = radius
        self.nodes: Dict[HexCoord, Node] = {}
        self.traps: Dict[HexCoord, Trap] = {}
        self.enemies: List[Enemy] = []
        self.prob_field = ProbabilityField(radius)
        
    def is_valid_position(self, pos: HexCoord) -> bool:
        return abs(pos.q) <= self.radius and abs(pos.r) <= self.radius and abs(pos.s) <= self.radius
    
    def place_node(self, pos: HexCoord, element: Element) -> bool:
        if not self.is_valid_position(pos):
            return False
        if pos in self.nodes:
            return False
            
        self.nodes[pos] = Node(element=element)
        self._update_traps()
        return True
    
    def _update_traps(self):
        for pos, node in self.nodes.items():
            if pos not in self.traps:
                self.traps[pos] = Trap(element=node.element)
                
        active_positions = set(self.nodes.keys())
        self.traps = {k: v for k, v in self.traps.items() if k in active_positions}
    
    def spawn_enemy(self) -> Optional[Enemy]:
        edge_positions = []
        center = HexCoord(0, 0)
        for i in range(-self.radius, self.radius + 1):
            for j in range(-self.radius, self.radius + 1):
                pos = HexCoord(i, j)
                if self.is_valid_position(pos) and pos.distance_to(center) >= self.radius - 1:
                    if pos not in self.nodes:
                        edge_positions.append(pos)
        
        if not edge_positions:
            return None
            
        pos = random.choice(edge_positions)
        elements = list(Element)
        element = random.choice(elements)
        
        names = {
            Element.METAL: "铁卫",
            Element.WOOD: "树精",
            Element.WATER: "水灵",
            Element.FIRE: "火妖",
            Element.EARTH: "石魔",
        }
        
        enemy = Enemy(
            name=f"{names[element]}",
            element=element,
            hp=80.0,
            max_hp=80.0,
            attack=15.0,
            position=pos
        )
        self.enemies.append(enemy)
        return enemy
    
    def update_probability_field(self):
        self.prob_field.update_field(self.nodes, self.enemies)
        
        for enemy in self.enemies:
            if not enemy.is_alive:
                continue
            modifier = self.prob_field.calculate_luck_modifier(enemy, self.nodes)
            enemy.modify_luck(modifier * 0.1)
    
    def get_board_display(self) -> str:
        lines = []
        lines.append("\n" + "=" * 60)
        lines.append("          [命运推演棋盘]")
        lines.append("=" * 60)
        
        for r in range(-self.radius, self.radius + 1):
            offset = " " * (abs(r) * 2)
            row_chars = [offset]
            
            for q in range(-self.radius, self.radius + 1):
                pos = HexCoord(q, r)
                if not self.is_valid_position(pos):
                    row_chars.append("    ")
                    continue
                
                display = "."
                
                if pos in self.nodes:
                    node = self.nodes[pos]
                    display = node.element.value
                
                for enemy in self.enemies:
                    if enemy.is_alive and enemy.position == pos:
                        display = "@"
                        break
                
                row_chars.append(f"{display}  ")
            
            lines.append("".join(row_chars))
        
        lines.append("=" * 60)
        lines.append("  图例: 金木水火土=节点 | @=敌人 | .=空地")
        lines.append("=" * 60)
        
        return "\n".join(lines)


class Game:
    """游戏主类"""
    
    def __init__(self):
        self.board = HexBoard(radius=4)
        self.turn = 1
        self.player_energy = 100
        self.max_energy = 100
        self.game_over = False
        self.victory = False
        self.enemies_defeated = 0
        self.target_defeats = 10
        
    def get_status_display(self) -> str:
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"  回合: {self.turn} | 能量: {self.player_energy}/{self.max_energy}")
        lines.append(f"  击败敌人: {self.enemies_defeated}/{self.target_defeats}")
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
        cost = 15
        
        if self.player_energy < cost:
            return False, f"能量不足！需要{cost}点能量，当前只有{self.player_energy}点。"
        
        pos = HexCoord(q, r)
        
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
        
        for enemy in alive_enemies:
            if not enemy.is_alive:
                continue
            
            if enemy.position.distance_to(center) == 0:
                damage = enemy.attack * 2
                self.player_energy -= damage
                events.append(
                    f"[BREAK] {enemy.name}突破防线，发动猛攻！受到{damage}点伤害！"
                )
                if self.player_energy <= 0:
                    self.player_energy = 0
                    self.game_over = True
                    self.victory = False
        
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


def main():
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
    main()
