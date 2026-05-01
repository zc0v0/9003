#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
概率场模块 - 核心的概率操控系统
"""

import random
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

from .constants import Element, MUTUALLY_GENERATING, MUTUALLY_RESTRICTING
from .models import HexCoord, Node, Trap, Enemy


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
