#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI界面模块 - 使用tkinter实现可视化界面
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import math

from core.constants import (
    Element, MUTUALLY_GENERATING, MUTUALLY_RESTRICTING,
    ELEMENT_COLORS, ELEMENT_NAMES, TRAP_NAMES, BOARD_RADIUS
)
from core.models import HexCoord
from core.game import Game


HEX_SIZE = 40
CANVAS_SIZE = 600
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
    """六角棋盘画布"""
    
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
                     outline: str = "black", width: int = 1, 
                     alpha: float = 1.0):
        points = []
        for i in range(6):
            angle = math.pi / 3 * i
            hx = x + HEX_SIZE * 0.95 * math.cos(angle)
            hy = y + HEX_SIZE * 0.95 * math.sin(angle)
            points.extend([hx, hy])
        
        return self.create_polygon(points, fill=fill, outline=outline, width=width)
    
    def refresh(self):
        self.delete("all")
        
        for i in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
            for j in range(-BOARD_RADIUS, BOARD_RADIUS + 1):
                pos = HexCoord(i, j)
                if not self.game.board.is_valid_position(pos):
                    continue
                    
                x, y = self.hex_to_pixel(i, j)
                
                fill = "#F5F5DC"
                
                if pos in self.game.board.nodes:
                    node = self.game.board.nodes[pos]
                    fill = ELEMENT_DISPLAY_COLORS[node.element]
                
                has_enemy = False
                for enemy in self.game.board.enemies:
                    if enemy.is_alive and enemy.position == pos:
                        has_enemy = True
                        break
                
                if self.hovered_hex == pos:
                    outline = "#00FF00"
                    width = 3
                else:
                    outline = "black"
                    width = 1
                
                hex_id = self.draw_hexagon(x, y, fill=fill, outline=outline, width=width)
                self.tag_raise(hex_id)
                
                if pos in self.game.board.nodes:
                    node = self.game.board.nodes[pos]
                    self.create_text(x, y - 5, text=node.element.value, 
                                    font=("Arial", 14, "bold"), fill="black")
                    energy_text = f"{int(node.energy)}"
                    self.create_text(x, y + 12, text=energy_text, 
                                    font=("Arial", 8), fill="gray")
                
                if has_enemy:
                    self.create_oval(x - 15, y - 15, x + 15, y + 15, 
                                    fill="#FF69B4", outline="#8B008B", width=2)
                    self.create_text(x, y, text="👾", font=("Arial", 16))
                    
                    for enemy in self.game.board.enemies:
                        if enemy.is_alive and enemy.position == pos:
                            hp_ratio = enemy.hp / enemy.max_hp
                            bar_width = 30
                            bar_height = 4
                            fill_color = "#00FF00" if hp_ratio > 0.5 else "#FFFF00" if hp_ratio > 0.25 else "#FF0000"
                            self.create_rectangle(
                                x - bar_width/2, y - 25, 
                                x - bar_width/2 + bar_width * hp_ratio, y - 25 + bar_height,
                                fill=fill_color, outline=""
                            )
                            self.create_rectangle(
                                x - bar_width/2, y - 25, 
                                x + bar_width/2, y - 25 + bar_height,
                                fill="", outline="black"
                            )
                            break
                
                if pos == HexCoord(0, 0):
                    self.create_text(x, y - 20, text="★", font=("Arial", 10), fill="#FFD700")
        
        if self.selected_element and self.hovered_hex:
            x, y = self.hex_to_pixel(self.hovered_hex.q, self.hovered_hex.r)
            if self.game.board.is_valid_position(self.hovered_hex):
                self.create_text(x, y, text=self.selected_element.value, 
                                font=("Arial", 20, "bold"), fill="green", alpha=0.5)
    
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
    """游戏主GUI窗口"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("命运推演 - 概率操控策略游戏")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        self.game = Game()
        
        self.create_menu()
        self.create_main_layout()
        
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        game_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="游戏", menu=game_menu)
        game_menu.add_command(label="新游戏", command=self.new_game)
        game_menu.add_separator()
        game_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="游戏说明", command=self.show_help)
        help_menu.add_command(label="五行相生相克", command=self.show_elements_info)
        
    def create_main_layout(self):
        left_frame = ttk.Frame(self.root, padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        right_frame = ttk.Frame(self.root, padding=10, width=250)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)
        right_frame.pack_propagate(False)
        
        self.create_board_canvas(left_frame)
        self.create_control_panel(right_frame)
        
        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.create_event_log(bottom_frame)
        
        self.refresh_all()
        
    def create_board_canvas(self, parent):
        canvas_frame = ttk.LabelFrame(parent, text="游戏棋盘", padding=5)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        self.canvas = HexBoardCanvas(
            canvas_frame, 
            self.game,
            width=CANVAS_SIZE, 
            height=CANVAS_SIZE,
            bg="#F0F0F0"
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.set_click_callback(self.on_hex_clicked)
        
    def create_control_panel(self, parent):
        status_frame = ttk.LabelFrame(parent, text="游戏状态", padding=5)
        status_frame.pack(fill=tk.X, pady=5)
        
        self.status_labels = {}
        
        self.status_labels['turn'] = ttk.Label(status_frame, text="回合: 1")
        self.status_labels['turn'].pack(anchor=tk.W)
        
        self.status_labels['energy'] = ttk.Label(status_frame, text="能量: 100/100")
        self.status_labels['energy'].pack(anchor=tk.W)
        
        self.status_labels['defeats'] = ttk.Label(status_frame, text="击败: 0/10")
        self.status_labels['defeats'].pack(anchor=tk.W)
        
        element_frame = ttk.LabelFrame(parent, text="选择属性", padding=5)
        element_frame.pack(fill=tk.X, pady=5)
        
        self.element_var = tk.StringVar(value="")
        elements = [
            ("金", Element.METAL),
            ("木", Element.WOOD),
            ("水", Element.WATER),
            ("火", Element.FIRE),
            ("土", Element.EARTH),
        ]
        
        for text, elem in elements:
            rb = ttk.Radiobutton(
                element_frame, 
                text=text, 
                variable=self.element_var,
                value=elem.value,
                command=self.on_element_selected
            )
            rb.pack(anchor=tk.W, pady=2)
        
        info_frame = ttk.LabelFrame(parent, text="节点信息", padding=5)
        info_frame.pack(fill=tk.X, pady=5)
        
        self.selected_info = ttk.Label(info_frame, text="点击棋盘选择位置", 
                                        justify=tk.LEFT, wraplength=200)
        self.selected_info.pack(anchor=tk.W)
        
        cost_frame = ttk.LabelFrame(parent, text="操作说明", padding=5)
        cost_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(cost_frame, text="放置节点: 消耗15能量", 
                  justify=tk.LEFT, wraplength=200).pack(anchor=tk.W)
        ttk.Label(cost_frame, text="结束回合: 恢复10能量", 
                  justify=tk.LEFT, wraplength=200).pack(anchor=tk.W)
        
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
        
        enemy_frame = ttk.LabelFrame(parent, text="敌人列表", padding=5)
        enemy_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.enemy_listbox = tk.Listbox(enemy_frame, height=8)
        self.enemy_listbox.pack(fill=tk.BOTH, expand=True)
        
    def create_event_log(self, parent):
        log_frame = ttk.LabelFrame(parent, text="事件日志", padding=5)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=6, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
        
    def log_message(self, message: str):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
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
            
        info = f"位置: ({pos.q}, {pos.r})\n"
        
        if pos in self.game.board.nodes:
            node = self.game.board.nodes[pos]
            info += f"节点: {node.element.value}\n"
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
                    info += f"运气: {enemy.luck:+.0f}\n"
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
            
        success, message = self.game.place_node_action(
            self.selected_position.q,
            self.selected_position.r,
            self.selected_element
        )
        
        if success:
            self.log_message(f"[成功] {message}")
        else:
            self.log_message(f"[失败] {message}")
            messagebox.showerror("失败", message)
            
        self.refresh_all()
        
    def end_turn(self):
        if self.game.game_over:
            return
            
        self.log_message("-" * 40)
        self.log_message(f"[回合 {self.game.turn}] 结束回合...")
        
        events = self.game.end_turn()
        
        for event in events:
            self.log_message(event)
            
        self.refresh_all()
        
        if self.game.game_over:
            if self.game.victory:
                messagebox.showinfo("胜利", 
                    f"恭喜通关！\n\n总回合数: {self.game.turn - 1}\n"
                    f"击败敌人: {self.game.enemies_defeated}\n"
                    f"剩余能量: {self.game.player_energy}")
            else:
                messagebox.showinfo("游戏结束",
                    f"游戏结束！\n\n坚持了 {self.game.turn - 1} 回合\n"
                    f"击败敌人: {self.game.enemies_defeated}/{self.game.target_defeats}")
                    
    def refresh_all(self):
        self.canvas.refresh()
        
        self.status_labels['turn'].config(text=f"回合: {self.game.turn}")
        self.status_labels['energy'].config(
            text=f"能量: {self.game.player_energy}/{self.game.max_energy}"
        )
        self.status_labels['defeats'].config(
            text=f"击败: {self.game.enemies_defeated}/{self.game.target_defeats}"
        )
        
        self.enemy_listbox.delete(0, tk.END)
        for enemy in self.game.board.enemies:
            if enemy.is_alive:
                luck_color = "好运" if enemy.luck >= 0 else "霉运"
                status = "混乱" if enemy.confused > 0 else "正常"
                self.enemy_listbox.insert(tk.END, 
                    f"{enemy.name}({enemy.element.value}) - "
                    f"HP:{enemy.hp:.0f} 运气:{enemy.luck:+.0f}({luck_color}) [{status}]"
                )
                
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
        
        self.log_message("[新游戏] 命运推演开始！")
        self.log_message("[提示] 选择属性后，点击棋盘放置节点")
        self.refresh_all()
        
    def show_help(self):
        help_window = tk.Toplevel(self.root)
        help_window.title("游戏帮助")
        help_window.geometry("500x400")
        help_window.transient(self.root)
        
        text = scrolledtext.ScrolledText(help_window, wrap=tk.WORD, padx=10, pady=10)
        text.pack(fill=tk.BOTH, expand=True)
        
        help_text = """
【命运推演 - 游戏说明】

【核心玩法】
- 玩家无法直接攻击敌人，需通过放置属性节点操控"概率场"
- 降低敌人的"运气值"，让敌人因"霉运"触发陷阱或互相攻击
- 目标：击败10个敌人

【五行系统】
相生关系：金→水→木→火→土→金
  (增强相邻属性，产生连锁加成)

相克关系：金→木→土→水→火→金
  (克制对应属性敌人，大幅降低运气)

【节点效果】
- 金节点：克制木属性敌人，触发剑芒陷阱
- 木节点：克制土属性敌人，触发荆棘陷阱
- 水节点：克制火属性敌人，触发冰冻陷阱
- 火节点：克制金属性敌人，触发烈焰陷阱
- 土节点：克制水属性敌人，触发落石陷阱

【战术提示】
1. 敌人走到节点位置时，可能触发陷阱
   (运气越低，触发概率越高)
   
2. 相克属性节点会大幅降低对应敌人的运气值
   (例如：用金节点对付木属性敌人)
   
3. 敌人运气极低时会混乱，可能攻击队友

4. 合理利用相生关系可以形成连锁反应
   (例如：金节点旁边放水节点，形成金生水的相生加成)

【操作说明】
GUI:
- 选择属性 → 点击棋盘位置 → 点击"放置节点"
- 点击"结束回合"让敌人行动

CLI:
- p q r 元素: 放置节点 (例: p 0 1 金)
- e: 结束回合
- h: 查看帮助
- q: 退出游戏
"""
        text.insert(tk.END, help_text)
        text.config(state=tk.DISABLED)
        
        ttk.Button(help_window, text="关闭", command=help_window.destroy).pack(pady=5)
        
    def show_elements_info(self):
        info_window = tk.Toplevel(self.root)
        info_window.title("五行相生相克")
        info_window.geometry("400x300")
        info_window.transient(self.root)
        
        frame = ttk.Frame(info_window, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="五行相生关系", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="金 → 水 → 木 → 火 → 土 → 金", 
                 font=("Arial", 11)).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text="(相生属性会相互增强，形成连锁加成)", 
                 foreground="gray").pack(anchor=tk.W, pady=(0, 15))
        
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(frame, text="五行相克关系", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="金 → 木 → 土 → 水 → 火 → 金", 
                 font=("Arial", 11)).pack(anchor=tk.W, pady=5)
        ttk.Label(frame, text="(相克属性会大幅降低对应敌人的运气值)", 
                 foreground="gray").pack(anchor=tk.W, pady=(0, 15))
        
        ttk.Separator(frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        ttk.Label(frame, text="克制对应表:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="金克木 | 木克土 | 土克水 | 水克火 | 火克金", 
                 foreground="blue").pack(anchor=tk.W, pady=5)
        
        ttk.Button(info_window, text="关闭", command=info_window.destroy).pack(pady=10)


def run_gui():
    root = tk.Tk()
    app = GameGUI(root)
    app.log_message("[欢迎] 欢迎来到命运推演！")
    app.log_message("[提示] 选择属性后，点击棋盘放置节点")
    root.mainloop()


if __name__ == "__main__":
    run_gui()
