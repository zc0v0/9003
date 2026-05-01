#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据模型模块 - 包含游戏中使用的所有数据类
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import random

from .constants import (
    Element, ENEMY_NAMES, TRAP_NAMES,
    ENEMY_BASE_HP, ENEMY_BASE_ATTACK,
    TRAP_BASE_DAMAGE, TRAP_BASE_CHANCE
)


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
    damage: float = TRAP_BASE_DAMAGE
    activation_chance: float = TRAP_BASE_CHANCE
    triggered: bool = False
    
    def get_trap_name(self) -> str:
        return TRAP_NAMES.get(self.element, "未知陷阱")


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
