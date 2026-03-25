"""自定义UI组件"""
import tkinter as tk
from tkinter import font as tkfont
from config import THEME


class HoverButton(tk.Label):
    """支持 hover 效果的自定义按钮"""
    
    def __init__(self, parent, text, command, style="primary", **kwargs):
        if style == "primary":
            self._bg_normal = THEME["accent"]
            self._bg_hover = THEME["accent_hover"]
            self._fg = THEME["btn_fg"]
        elif style == "wrong":
            self._bg_normal = THEME["wrong_bg"]
            self._bg_hover = "#4a1828"
            self._fg = THEME["wrong_fg"]
        else:
            self._bg_normal = THEME["btn2_bg"]
            self._bg_hover = THEME["surface2"]
            self._fg = THEME["btn2_fg"]
        
        super().__init__(parent, text=text, bg=self._bg_normal, fg=self._fg,
                         cursor="hand2", padx=22, pady=10, relief="flat", **kwargs)
        self._command = command
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _on_enter(self, _):
        self.config(bg=self._bg_hover)

    def _on_leave(self, _):
        self.config(bg=self._bg_normal)

    def _on_click(self, _):
        if self._command:
            self._command()


class SimpleButton(tk.Label):
    """简单的文本按钮"""
    
    def __init__(self, parent, text, command, fg=None, bg=None, hover_bg=None, **kwargs):
        self._fg = fg or THEME["text"]
        self._bg = bg or THEME["surface2"]
        self._hover_bg = hover_bg or THEME["accent"]
        self._command = command
        
        super().__init__(parent, text=text, bg=self._bg, fg=self._fg,
                         cursor="hand2", relief="flat", **kwargs)
        self.bind("<Button-1>", lambda _: self._command() if self._command else None)
        self.bind("<Enter>", lambda _: self.config(bg=self._hover_bg))
        self.bind("<Leave>", lambda _: self.config(bg=self._bg))


def create_divider(parent, bg=None):
    """创建分割线"""
    return tk.Frame(parent, bg=bg or THEME["border"], height=1)


def create_text_widget(parent, height=None, **kwargs):
    """创建文本显示区域"""
    config = {
        "wrap": "word",
        "state": "disabled",
        "relief": "flat",
        "bd": 0,
        "bg": THEME["surface"],
        "fg": THEME["text_muted"],
        "insertbackground": THEME["accent"],
        "selectbackground": THEME["accent"],
        "selectforeground": "#ffffff",
        "padx": 14,
        "pady": 12,
        "spacing1": 2,
        "spacing3": 2,
    }
    config.update(kwargs)
    if height:
        config["height"] = height
    return tk.Text(parent, **config)


def set_text(widget, content, fg=None):
    """设置文本内容"""
    if fg is None:
        fg = THEME["text"]
    widget.configure(state="normal", fg=fg)
    widget.delete("1.0", "end")
    widget.insert("end", content)
    widget.configure(state="disabled")

