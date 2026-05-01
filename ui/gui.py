#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI界面模块 - 使用tkinter实现可视化界面
改进版：更大窗口、滚动条、中心主基地
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import math

from core.constants import (
    Element, MUTUALLY_GENERATING, MUTUALLY_RESTRICTING,
    ELEMENT_COLORS, ELEMENT_NAMES, TRAP_NAMES, BOARD_RADIUS, BASE_MAX_HITS
)
from core.models import HexCoord
from core.game import Game


HEX_SIZE = 35
CANVAS_SIZE = 800
CENTER_X = CANVAS_SIZE // 2
CENTER_Y = CANVAS_SIZE // 2


ELEMENT_DISPLAY_COLORS = {
    Element.METAL: "#D3D3D3",
    Element.WOOD: "#228B22",
    Element.WATER: "#1E90FF",
    Element.FIRE: "#FF4500",
    Element.EARTH: "#DAA520",
}


class HexBoardCanvas(tk.Canvas):
    """六角棋盘画布 - 增强版"""
    
    def __init__(self, parent, game: Game, **kwargs):
        super().__init__(parent, **kwargs)
        self.game = game
        self.selected_element = None
        self.hovered_hex = None
        self.callback_on_click = None
        
        self.bind("<Button-1>", self.on_click)
        self.bind("<Motion>", self.on_hover)
        
    def hex_to_pixel(self, q: int, r: int) -> tuple:
        x = HEX_SIZE * (3/2 * q)
        y = HEX_SIZE * (math.sqrt(3)/2 * q + math.sqrt(3) * r)
        return (CENTER_X + x, CENTER_Y + y)
    
    def pixel_to_hex(self, x: int, y: int) -> HexCoord:
        px = x - CENTER_X
        py = y - CENTER_Y
        
        q = (2/3 * px) / HEX_SIZE
        r = (-1/3 * px + math.sqrt(3)/3 * py) / HEX_SIZE
        
        rq = round(q)
        rr = round(r)
        rs = round(-q - r)
        
        q_diff = abs(rq - q)
        r_diff = abs(rr - r)
        s_diff = abs(rs - (-q - r))
        
        if q_diff > r_diff and q_diff > s_diff:
            rq = -rr - rs
        elif r_diff > s_diff:
            rr = -rq - rs
            
        return HexCoord(rq, rr)
    
    def draw_hexagon(self, x: int, y: int, fill: str = "white", 
                     outline: str = "black", width: int = 1):
        points = []
        for i in range(6):
            angle = math.pi / 3 * i
            hx = x + HEX_SIZE * 0.95 * math.cos(angle)
            hy = y + HEX_SIZE * 0.95 * math.sin(angle)
            points.extend([hx, hy])
        
        return self.create_polygon(points, fill=fill, outline=outline, width=width)
    
    def draw_base(self, x: int, y: int, base_hits: int, max_hits: int):
        base_size = HEX_SIZE * 1.3
        
        hit_ratio = base_hits / max_hits
        if hit_ratio >= 0.8:
            base_color = "#FF0000"
            glow_color = "#FF6666"
        elif hit_ratio >= 0.5:
            base_color = "#FF8C00"
            glow_color = "#FFB366"
        else:
            base_color = "#4169E1"
            glow_color = "#87CEEB"
        
        self.create_oval(
            x - base_size, y - base_size,
            x + base_size, y + base_size,
            fill=glow_color, outline="", tags="base_glow"
        )
        
        self.create_oval(
            x - base_size * 0.7, y - base_size * 0.7,
            x + base_size * 0.7, y + base_size * 0.7,
            fill=base_color, outline="#000080", width=3, tags="base"
        )
        
        self.create_text(x, y - 3, text="主基地", 
                        font=("Arial", 12, "bold"), fill="white", tags="base_text")
        
        hp_text = f"{max_hits - base_hits}/{max_hits}"
        self.create_text(x, y + 12, text=hp_text, 
                        font=("Arial", 10, "bold"), fill="white", tags="base_hp")
        
        bar_width = 50
        bar_height = 6
        hp_ratio = (max_hits - base_hits) / max_hits
        
        self.create_rectangle(
            x - bar_width/2, y + 22,
            x - bar_width/2 + bar_width * hp_ratio, y + 22 + bar_height,
            fill="#00FF00" if hp_ratio > 0.5 else "#FFFF00" if hp_ratio > 0.2 else "#FF0000",
            outline="", tags="base_hp_bar"
        )
        self.create_rectangle(
            x - bar_width/2, y + 22,
            x + bar_width/2, y + 22 + bar_height,
            fill="", outline="black", width=1, tags="base_hp_border"
        )
    
    def refresh(self):
        self.delete("all")
        
        for i in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
            for j in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
                pos = HexCoord(i, j)
                if not self.game.board.is_valid_position(pos):
                    continue
                    
                x, y = self.hex_to_pixel(i, j)
                
                dist_from_center = pos.distance_to(HexCoord(0, 0))
                if dist_from_center <= 2:
                    fill = "#FFF0F5"
                elif dist_from_center <= 4:
                    fill = "#F5F5DC"
                else:
                    fill = "#F0F8FF"
                
                if pos in self.game.board.nodes:
                    node = self.game.board.nodes[pos]
                    fill = ELEMENT_DISPLAY_COLORS[node.element]
                
                has_enemy = False
                enemy_here = None
                for enemy in self.game.board.enemies:
                    if enemy.is_alive and enemy.position == pos:
                        has_enemy = True
                        enemy_here = enemy
                        break
                
                if self.hovered_hex == pos:
                    outline = "#00FF00"
                    width = 3
                else:
                    outline = "#666666"
                    width = 1
                
                hex_id = self.draw_hexagon(x, y, fill=fill, outline=outline, width=width)
                
                if pos in self.game.board.nodes:
                    node = self.game.board.nodes[pos]
                    self.create_text(x, y - 6, text=node.element.value, 
                                    font=("Arial", 16, "bold"), fill="black")
                    energy_text = f"{int(node.energy)}"
                    self.create_text(x, y + 12, text=energy_text, 
                                    font=("Arial", 9), fill="#333333")
                
                if has_enemy and enemy_here:
                    self.create_oval(x - 18, y - 18, x + 18, y + 18, 
                                    fill="#FF69B4", outline="#8B008B", width=3)
                    
                    enemy_symbol = "妖"
                    if enemy_here.confused > 0:
                        enemy_symbol = "?"
                    
                    self.create_text(x, y, text=enemy_symbol, font=("Arial", 18, "bold"), fill="white")
                    
                    hp_ratio = enemy_here.hp / enemy_here.max_hp
                    bar_width = 36
                    bar_height = 5
                    fill_color = "#00FF00" if hp_ratio > 0.5 else "#FFFF00" if hp_ratio > 0.25 else "#FF0000"
                    self.create_rectangle(
                        x - bar_width/2, y - 28, 
                        x - bar_width/2 + bar_width * hp_ratio, y - 28 + bar_height,
                        fill=fill_color, outline=""
                    )
                    self.create_rectangle(
                        x - bar_width/2, y - 28, 
                        x + bar_width/2, y - 28 + bar_height,
                        fill="", outline="black"
                    )
                    
                    if enemy_here.luck < 0:
                        self.create_text(x, y + 25, text=f"霉运:{abs(enemy_here.luck):.0f}", 
                                        font=("Arial", 8), fill="#FF0000")
        
        center_x, center_y = self.hex_to_pixel(0, 0)
        self.draw_base(center_x, center_y, self.game.base_hits, self.game.base_max_hits)
        
        if self.selected_element and self.hovered_hex:
            x, y = self.hex_to_pixel(self.hovered_hex.q, self.hovered_hex.r)
            if self.game.board.is_valid_position(self.hovered_hex):
                if self.hovered_hex != HexCoord(0, 0):
                    self.create_text(x, y, text=self.selected_element.value, 
                                    font=("Arial", 24, "bold"), fill="#00AA00")
    
    def on_click(self, event):
        if self.callback_on_click:
            pos = self.pixel_to_hex(event.x, event.y)
            self.callback_on_click(pos)
    
    def on_hover(self, event):
        pos = self.pixel_to_hex(event.x, event.y)
        if pos != self.hovered_hex:
            self.hovered_hex = pos
            self.refresh()
    
    def set_selected_element(self, element: Element):
        self.selected_element = element
        self.refresh()
    
    def set_click_callback(self, callback):
        self.callback_on_click = callback


class GameGUI:
    """游戏主GUI窗口 - 增强版"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("命运推演 - 概率操控策略游戏 [增强版]")
        self.root.geometry("1300x850")
        self.root.resizable(True, True)
        
        self.game = Game()
        
        self.create_menu()
        self.create_main_layout()
        
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="游戏", menu=game_menu)
        game_menu.add_command(label="新游戏 (Ctrl+N)", command=self.new_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="游戏说明", command=self.show_help)
        help_menu.add_command(label="五行相生相克", command=self.show_elements_info)
        
        self.root.bind("<Control-n>", lambda e: self.new_game())
        
    def create_main_layout(self):
        left_frame = ttk.Frame(self.root, padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        right_frame = ttk.Frame(self.root, padding=10, width=320)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)
        right_frame.pack_propagate(False)
        
        self.create_board_canvas(left_frame)
        self.create_control_panel(right_frame)
        
        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.create_event_log(bottom_frame)
        
        self.refresh_all()
        
    def create_board_canvas(self, parent):
        canvas_frame = ttk.LabelFrame(parent, text="【游戏棋盘 - 六角战场】", padding=5)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = HexBoardCanvas(
            canvas_frame, 
            self.game,
            width=CANVAS_SIZE, 
            height=CANVAS_SIZE,
            bg="#2C3E50"
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.set_click_callback(self.on_hex_clicked)
        
    def create_control_panel(self, parent):
        status_frame = ttk.LabelFrame(parent, text="【游戏状态】", padding=10)
        status_frame.pack(fill=tk.X, pady=5)
        
        self.status_labels = {}
        
        self.status_labels['turn'] = ttk.Label(status_frame, text="回合: 1", 
                                                 font=("Arial", 12, "bold"))
        self.status_labels['turn'].pack(anchor=tk.W)
        
        self.status_labels['energy'] = ttk.Label(status_frame, text="能量: 100/100", 
                                                   font=("Arial", 12))
        self.status_labels['energy'].pack(anchor=tk.W)
        
        self.status_labels['defeats'] = ttk.Label(status_frame, text="击败: 0/10", 
                                                    font=("Arial", 12))
        self.status_labels['defeats'].pack(anchor=tk.W)
        
        self.status_labels['base'] = ttk.Label(status_frame, text="基地: 安全", 
                                                 font=("Arial", 12, "bold"), foreground="#4169E1")
        self.status_labels['base'].pack(anchor=tk.W)
        
        element_frame = ttk.LabelFrame(parent, text="【选择属性】", padding=10)
        element_frame.pack(fill=tk.X, pady=5)
        
        self.element_var = tk.StringVar(value="")
        elements = [
            ("金 - 金克木", Element.METAL, "#D3D3D3"),
            ("木 - 木克土", Element.WOOD, "#90EE90"),
            ("水 - 水克火", Element.WATER, "#87CEFA"),
            ("火 - 火克金", Element.FIRE, "#FFA07A"),
            ("土 - 土克水", Element.EARTH, "#F0E68C"),
        ]
        
        for text, elem, color in elements:
            frame = ttk.Frame(element_frame)
            frame.pack(fill=tk.X, pady=2)
            
            color_label = tk.Label(frame, bg=color, width=3, relief=tk.SOLID, bd=1)
            color_label.pack(side=tk.LEFT)
            
            rb = ttk.Radiobutton(
                frame, 
                text=text, 
                variable=self.element_var,
                value=elem.value,
                command=self.on_element_selected
            )
            rb.pack(side=tk.LEFT, padx=5)
        
        info_frame = ttk.LabelFrame(parent, text="【节点/位置信息】", padding=10)
        info_frame.pack(fill=tk.X, pady=5)
        
        self.selected_info = ttk.Label(info_frame, text="点击棋盘选择位置", 
                                        justify=tk.LEFT, wraplength=280,
                                        font=("Arial", 10))
        self.selected_info.pack(anchor=tk.W)
        
        cost_frame = ttk.LabelFrame(parent, text="【操作说明】", padding=10)
        cost_frame.pack(fill=tk.X, pady=5)
        
        info_text = (
            "● 放置节点: 消耗 15 能量\n"
            "● 结束回合: 恢复 10 能量\n"
            "● 中心主基地: 被碰10次失败!\n"
            "● 相克节点: 大幅降低敌人运气"
        )
        ttk.Label(cost_frame, text=info_text, 
                  justify=tk.LEFT, wraplength=280,
                  font=("Arial", 9)).pack(anchor=tk.W)
        
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.place_btn = ttk.Button(button_frame, text="放置节点", 
                                     command=self.try_place_node, state=tk.DISABLED)
        self.place_btn.pack(fill=tk.X, pady=2)
        
        self.end_btn = ttk.Button(button_frame, text="结束回合", 
                                   command=self.end_turn)
        self.end_btn.pack(fill=tk.X, pady=2)
        
        self.help_btn = ttk.Button(button_frame, text="游戏帮助", 
                                    command=self.show_help)
        self.help_btn.pack(fill=tk.X, pady=2)
        
        enemy_frame = ttk.LabelFrame(parent, text="【敌人列表】", padding=10)
        enemy_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        list_frame = ttk.Frame(enemy_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        self.enemy_listbox = tk.Listbox(list_frame, height=8, font=("Consolas", 9),
                                         selectbackground="#4169E1", selectforeground="white")
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.enemy_listbox.yview)
        self.enemy_listbox.config(yscrollcommand=scrollbar.set)
        
        self.enemy_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def create_event_log(self, parent):
        log_frame = ttk.LabelFrame(parent, text="【事件日志】", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        log_container = ttk.Frame(log_frame)
        log_container.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(log_container, height=8, wrap=tk.WORD,
                                 font=("Consolas", 10),
                                 bg="#1E1E1E", fg="#D4D4D4",
                                 insertbackground="white")
        
        log_scrollbar = ttk.Scrollbar(log_container, orient=tk.VERTICAL, 
                                        command=self.log_text.yview)
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_text.tag_configure("success", foreground="#4EC9B0")
        self.log_text.tag_configure("fail", foreground="#F44747")
        self.log_text.tag_configure("info", foreground="#9CDCFE")
        self.log_text.tag_configure("warning", foreground="#DCDCAA")
        self.log_text.tag_configure("turn", foreground="#CE9178", font=("Consolas", 10, "bold"))
        self.log_text.tag_configure("enemy", foreground="#C586C0")
        self.log_text.tag_configure("base", foreground="#FF6B6B", font=("Consolas", 10, "bold"))
        
    def log_message(self, message: str, tag: str = "info"):
        self.log_text.config(state=tk.NORMAL)
        
        timestamp = f"[{self.game.turn:02d}] "
        self.log_text.insert(tk.END, timestamp, "info")
        
        if "[成功]" in message or "[VICTORY]" in message:
            self.log_text.insert(tk.END, message + "\n", "success")
        elif "[失败]" in message or "[GAMEOVER]" in message:
            self.log_text.insert(tk.END, message + "\n", "fail")
        elif "[回合" in message:
            self.log_text.insert(tk.END, message + "\n", "turn")
        elif "[SPAWN]" in message or "[MOVE]" in message or "[ATTACK]" in message or "[DEATH]" in message:
            self.log_text.insert(tk.END, message + "\n", "enemy")
        elif "[BASE_HIT]" in message:
            self.log_text.insert(tk.END, message + "\n", "base")
        elif "[提示]" in message or "[欢迎]" in message:
            self.log_text.insert(tk.END, message + "\n", "warning")
        else:
            self.log_text.insert(tk.END, message + "\n", tag)
        
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def on_element_selected(self):
        elem_value = self.element_var.get()
        for elem in Element:
            if elem.value == elem_value:
                self.selected_element = elem
                self.canvas.set_selected_element(elem)
                self.place_btn.config(state=tk.NORMAL)
                break
        
    def on_hex_clicked(self, pos: HexCoord):
        if not self.game.board.is_valid_position(pos):
            return
            
        if pos == HexCoord(0, 0):
            info = f"位置: ({pos.q}, {pos.r}) [中心主基地]\n"
            info += f"当前受损: {self.game.base_hits}/{self.game.base_max_hits}\n"
            info += f"剩余耐久: {self.game.base_max_hits - self.game.base_hits}\n"
            if self.game.base_hits >= 7:
                info += "\n【警告】基地危急！"
        else:
            info = f"位置: ({pos.q}, {pos.r})\n"
        
            if pos in self.game.board.nodes:
                node = self.game.board.nodes[pos]
                info += f"节点: {node.element.value}属性\n"
                info += f"能量: {node.energy:.0f}/{node.max_energy:.0f}\n"
                info += f"状态: {'活跃' if node.is_active else '休眠'}\n"
                info += f"陷阱: {TRAP_NAMES[node.element]}"
            else:
                info += "空位置"
                
                for enemy in self.game.board.enemies:
                    if enemy.is_alive and enemy.position == pos:
                        info = f"位置: ({pos.q}, {pos.r})\n"
                        info += f"敌人: {enemy.name}\n"
                        info += f"属性: {enemy.element.value}\n"
                        info += f"HP: {enemy.hp:.0f}/{enemy.max_hp:.0f}\n"
                        info += f"运气: {enemy.luck:+.0f} {'(霉运)' if enemy.luck < 0 else '(好运)'}\n"
                        info += f"状态: {'混乱' if enemy.confused > 0 else '正常'}"
                        break
        
        self.selected_info.config(text=info)
        self.selected_position = pos
        
    def try_place_node(self):
        if not hasattr(self, 'selected_element') or not self.selected_element:
            messagebox.showwarning("警告", "请先选择要放置的属性！")
            return
            
        if not hasattr(self, 'selected_position'):
            messagebox.showwarning("警告", "请先点击棋盘选择位置！")
            return
            
        if self.selected_position == HexCoord(0, 0):
            messagebox.showerror("错误", "不能在中心主基地位置放置节点！")
            self.log_message("[失败] 尝试在主基地位置放置节点", "fail")
            return
            
        success, message = self.game.place_node_action(
            self.selected_position.q,
            self.selected_position.r,
            self.selected_element
        )
        
        if success:
            self.log_message(f"[成功] {message}", "success")
        else:
            self.log_message(f"[失败] {message}", "fail")
            messagebox.showerror("失败", message)
            
        self.refresh_all()
        
    def end_turn(self):
        if self.game.game_over:
            return
            
        self.log_message("=" * 50, "info")
        self.log_message(f"[回合 {self.game.turn}] 结束回合...", "turn")
        
        events = self.game.end_turn()
        
        for event in events:
            self.log_message(event)
            
        self.refresh_all()
        
        if self.game.game_over:
            if self.game.victory:
                msg = (
                    f"恭喜通关！\n\n"
                    f"总回合数: {self.game.turn - 1}\n"
                    f"击败敌人: {self.game.enemies_defeated}\n"
                    f"剩余能量: {self.game.player_energy}\n"
                    f"基地耐久: {self.game.base_max_hits - self.game.base_hits}/{self.game.base_max_hits}"
                )
                messagebox.showinfo("胜利", msg)
                self.log_message("[VICTORY] 游戏胜利！", "success")
            else:
                if self.game.base_hits >= self.game.base_max_hits:
                    reason = "主基地被摧毁！"
                else:
                    reason = "能量耗尽！"
                msg = (
                    f"游戏结束！\n\n"
                    f"失败原因: {reason}\n"
                    f"坚持了 {self.game.turn - 1} 回合\n"
                    f"击败敌人: {self.game.enemies_defeated}/{self.game.target_defeats}"
                )
                messagebox.showinfo("游戏结束", msg)
                    
    def refresh_all(self):
        self.canvas.refresh()
        
        self.status_labels['turn'].config(text=f"回合: {self.game.turn}")
        
        energy_text = f"能量: {self.game.player_energy}/{self.game.max_energy}"
        if self.game.player_energy < 30:
            self.status_labels['energy'].config(text=energy_text, foreground="#FF0000")
        else:
            self.status_labels['energy'].config(text=energy_text, foreground="black")
        
        self.status_labels['defeats'].config(
            text=f"击败: {self.game.enemies_defeated}/{self.game.target_defeats}"
        )
        
        base_remaining = self.game.base_max_hits - self.game.base_hits
        if self.game.base_hits >= 8:
            base_text = f"基地: 危急! ({base_remaining}/{self.game.base_max_hits})"
            base_color = "#FF0000"
        elif self.game.base_hits >= 5:
            base_text = f"基地: 受损 ({base_remaining}/{self.game.base_max_hits})"
            base_color = "#FF8C00"
        else:
            base_text = f"基地: 安全 ({base_remaining}/{self.game.base_max_hits})"
            base_color = "#4169E1"
        
        self.status_labels['base'].config(text=base_text, foreground=base_color)
        
        self.enemy_listbox.delete(0, tk.END)
        for enemy in self.game.board.enemies:
            if enemy.is_alive:
                luck_color = "好" if enemy.luck >= 0 else "霉"
                status = "混乱" if enemy.confused > 0 else "正常"
                list_item = (
                    f"{enemy.name:4s}({enemy.element.value}) | "
                    f"HP:{enemy.hp:3.0f} | "
                    f"运气:{enemy.luck:+.0f}({luck_color}) | "
                    f"[{status}]"
                )
                self.enemy_listbox.insert(tk.END, list_item)
                
    def new_game(self):
        if not self.game.game_over:
            if not messagebox.askyesno("确认", "当前游戏进行中，确定要开始新游戏吗？"):
                return
                
        self.game = Game()
        self.canvas.game = self.game
        
        self.element_var.set("")
        self.selected_element = None
        self.canvas.set_selected_element(None)
        self.place_btn.config(state=tk.DISABLED)
        
        if hasattr(self, 'selected_position'):
            delattr(self, 'selected_position')
        self.selected_info.config(text="点击棋盘选择位置")
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        self.log_message("[新游戏] 命运推演开始！", "warning")
        self.log_message("[提示] 保护中心主基地，击败10个敌人获胜！", "warning")
        self.log_message("[提示] 选择属性后，点击棋盘放置节点", "info")
        self.refresh_all()
        
    def show_help(self):
        help_window = tk.Toplevel(self.root)
        help_window.title("游戏帮助 - 命运推演")
        help_window.geometry("600x500")
        help_window.transient(self.root)
        
        text = scrolledtext.ScrolledText(help_window, wrap=tk.WORD, padx=15, pady=15,
                                          font=("Microsoft YaHei", 10))
        text.pack(fill=tk.BOTH, expand=True)
        
        help_text = """
【命运推演 - 增强版 游戏说明】
═══════════════════════════════════════════

【核心玩法】
● 玩家无法直接攻击敌人
● 通过放置属性节点操控"概率场"
● 降低敌人的"运气值"，让敌人因"霉运"触发陷阱或互相攻击
● 保护中心主基地，击败10个敌人获胜

【新机制：主基地】
● 中心位置(0,0)是主基地
● 敌人攻入中心会攻击基地
● 基地被攻击10次 → 游戏失败！
● 不能在基地位置放置节点

【五行系统】
───────────────────────────────────────────
相生关系：金→水→木→火→土→金
  (增强相邻属性，产生连锁加成)

相克关系：金→木→土→水→火→金
  (克制对应属性敌人，大幅降低运气)

【节点效果表】
───────────────────────────────────────────
金节点：克制木属性敌人 → 剑芒陷阱
木节点：克制土属性敌人 → 荆棘陷阱
水节点：克制火属性敌人 → 冰冻陷阱
火节点：克制金属性敌人 → 烈焰陷阱
土节点：克制水属性敌人 → 落石陷阱

【战术提示】
───────────────────────────────────────────
1. 敌人走到节点位置时，可能触发陷阱
   (运气越低，触发概率越高)
   
2. 相克属性节点会大幅降低对应敌人的运气值
   (例如：用金节点对付木属性敌人)
   
3. 敌人运气极低时会混乱，可能攻击队友

4. 合理利用相生关系可以形成连锁反应
   (例如：金节点旁边放水节点，形成金生水的相生加成)

5. 优先在基地周围(距离1-2格)布置节点
   形成保护圈！

【操作说明】
───────────────────────────────────────────
1. 选择属性（左侧面板单选按钮）
2. 点击棋盘选择位置
3. 点击"放置节点"按钮
4. 点击"结束回合"让敌人行动

【快捷键】
───────────────────────────────────────────
Ctrl+N：开始新游戏
"""
        text.insert(tk.END, help_text)
        text.config(state=tk.DISABLED)
        
        ttk.Button(help_window, text="关闭", command=help_window.destroy).pack(pady=10)
        
    def show_elements_info(self):
        info_window = tk.Toplevel(self.root)
        info_window.title("五行相生相克")
        info_window.geometry("450x350")
        info_window.transient(self.root)
        
        frame = ttk.Frame(info_window, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="【五行相生关系】", 
                  font=("Arial", 14, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="金 → 水 → 木 → 火 → 土 → 金", 
                 font=("Arial", 12)).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text="相生属性会相互增强，形成连锁加成", 
                 foreground="gray").pack(anchor=tk.W, pady=(0, 15))
        
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(frame, text="【五行相克关系】", 
                  font=("Arial", 14, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="金 → 木 → 土 → 水 → 火 → 金", 
                 font=("Arial", 12)).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text="相克属性会大幅降低对应敌人的运气值", 
                 foreground="gray").pack(anchor=tk.W, pady=(0, 15))
        
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(frame, text="【克制对应表】", font=("Arial", 11, "bold")).pack(anchor=tk.W)
        
        restrain_table = [
            ("金克木", "用金节点对付木属性敌人"),
            ("木克土", "用木节点对付土属性敌人"),
            ("土克水", "用土节点对付水属性敌人"),
            ("水克火", "用水节点对付火属性敌人"),
            ("火克金", "用火节点对付金属性敌人"),
        ]
        
        for relation, desc in restrain_table:
            row_frame = ttk.Frame(frame)
            row_frame.pack(anchor=tk.W, pady=2)
            ttk.Label(row_frame, text=relation, foreground="#4169E1", 
                      font=("Arial", 10, "bold")).pack(side=tk.LEFT)
            ttk.Label(row_frame, text=f" — {desc}", foreground="#666666",
                      font=("Arial", 9)).pack(side=tk.LEFT)
        
        ttk.Button(info_window, text="关闭", command=info_window.destroy).pack(pady=15)


def run_gui():
    root = tk.Tk()
    
    try:
        root.tk.call('tk', 'scaling', 1.0)
    except:
        pass
    
    app = GameGUI(root)
    app.log_message("[欢迎] 欢迎来到命运推演！", "warning")
    app.log_message("[提示] 保护中心主基地，击败10个敌人获胜！", "warning")
    app.log_message("[提示] 选择属性后，点击棋盘放置节点", "info")
    root.mainloop()


if __name__ == "__main__":
    run_gui()
