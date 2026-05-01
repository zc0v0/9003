#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
常量定义模块 - 包含游戏中使用的所有常量和枚举
"""

from enum import Enum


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

ELEMENT_COLORS = {
    Element.METAL: "#FFFFFF",
    Element.WOOD: "#00FF00",
    Element.WATER: "#00BFFF",
    Element.FIRE: "#FF4500",
    Element.EARTH: "#DAA520",
}

ELEMENT_NAMES = {
    Element.METAL: "金",
    Element.WOOD: "木",
    Element.WATER: "水",
    Element.FIRE: "火",
    Element.EARTH: "土",
}

ENEMY_NAMES = {
    Element.METAL: "铁卫",
    Element.WOOD: "树精",
    Element.WATER: "水灵",
    Element.FIRE: "火妖",
    Element.EARTH: "石魔",
}

TRAP_NAMES = {
    Element.METAL: "剑芒陷阱",
    Element.WOOD: "荆棘陷阱",
    Element.WATER: "冰冻陷阱",
    Element.FIRE: "烈焰陷阱",
    Element.EARTH: "落石陷阱",
}

BOARD_RADIUS = 6
NODE_COST = 15
TARGET_DEFEATS = 10
ENEMY_BASE_HP = 80
ENEMY_BASE_ATTACK = 15
TRAP_BASE_DAMAGE = 20
TRAP_BASE_CHANCE = 0.1
BASE_MAX_HITS = 10
