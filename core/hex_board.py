#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六角棋盘模块 - 棋盘管理和渲染
"""

import random
from typing import Dict, List, Optional

from .constants import (
    Element, ENEMY_NAMES, ENEMY_BASE_HP, 
    ENEMY_BASE_ATTACK, BOARD_RADIUS
)
from .models import HexCoord, Node, Trap, Enemy
from .probability_field import ProbabilityField


class HexBoard:
    """六角棋盘系统"""
    
    def __init__(self, radius: int = BOARD_RADIUS):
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
        
        enemy = Enemy(
            name=ENEMY_NAMES[element],
            element=element,
            hp=ENEMY_BASE_HP,
            max_hp=ENEMY_BASE_HP,
            attack=ENEMY_BASE_ATTACK,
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
