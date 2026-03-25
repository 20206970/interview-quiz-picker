"""模块化主窗口（从原 question_picker 拆出）"""

import json
import os
import random
import re
import tkinter as tk
from tkinter import filedialog, font as tkfont

from config import THEME, TEMPLATE_MULTI_CHAPTER
from core.agent import InterviewAgent
from core.parser import parse_markdown, parse_text
from core.manager import QuestionManager
from utils.storage import StorageManager


try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except ImportError:
    HAS_DND = False

class HoverButton(tk.Label):
    """支持 hover 效果的自定义按钮"""
    def __init__(self, parent, text, command, style="primary", **kwargs):
        if style == "primary":
            self._bg_normal = THEME["accent"]
            self._bg_hover  = THEME["accent_hover"]
            self._fg        = THEME["btn_fg"]
        elif style == "wrong":
            self._bg_normal = THEME["wrong_bg"]
            self._bg_hover  = "#4a1828"
            self._fg        = THEME["wrong_fg"]
        else:
            self._bg_normal = THEME["btn2_bg"]
            self._bg_hover  = THEME["surface2"]
            self._fg        = THEME["btn2_fg"]
        super().__init__(parent, text=text, bg=self._bg_normal, fg=self._fg,
                         cursor="hand2", padx=22, pady=10, relief="flat", **kwargs)
        self._command = command
        self.bind("<Enter>",    self._on_enter)
        self.bind("<Leave>",    self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _on_enter(self, _): self.config(bg=self._bg_hover)
    def _on_leave(self, _): self.config(bg=self._bg_normal)
    def _on_click(self, _):
        if self._command:
            self._command()


class RandomQuestionGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("本地随机抽题器")
        self.root.geometry("960x700")
        self.root.minsize(720, 560)
        self.root.resizable(True, True)
        self.root.configure(bg=THEME["bg"])

        self.manager = QuestionManager()
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.storage = StorageManager(base_dir)

        self._tip_after_id  = None
        self.favorites      = {}
        self._fav_btn       = None
        self._wrong_btn     = None
        self.wrong_set      = set()
        self.agent          = None

        self._load_favorites()
        self._load_wrong()
        self._init_fonts()
        self.create_ui()
        self._bind_hotkeys()

    @property
    def questions(self):
        return self.manager.questions

    @questions.setter
    def questions(self, value):
        self.manager.questions = value

    @property
    def answers(self):
        return self.manager.answers

    @answers.setter
    def answers(self, value):
        self.manager.answers = value

    @property
    def file_sources(self):
        return self.manager.file_sources

    @file_sources.setter
    def file_sources(self, value):
        self.manager.file_sources = value

    @property
    def loaded_files(self):
        return self.manager.loaded_files

    @loaded_files.setter
    def loaded_files(self, value):
        self.manager.loaded_files = value

    @property
    def current_index(self):
        return self.manager.current_index

    @current_index.setter
    def current_index(self, value):
        self.manager.current_index = value

    @property
    def _shuffle_pool(self):
        return self.manager._shuffle_pool

    @_shuffle_pool.setter
    def _shuffle_pool(self, value):
        self.manager._shuffle_pool = value

    @property
    def _filter_file(self):
        return self.manager._filter_file

    @_filter_file.setter
    def _filter_file(self, value):
        self.manager._filter_file = value

    @property
    def _wrong_mode(self):
        return self.manager._wrong_mode

    @_wrong_mode.setter
    def _wrong_mode(self, value):
        self.manager._wrong_mode = value

    def _init_fonts(self):
        self.font_title    = tkfont.Font(family="Microsoft YaHei", size=18, weight="bold")
        self.font_subtitle = tkfont.Font(family="Microsoft YaHei", size=10)
        self.font_label    = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_body     = tkfont.Font(family="Microsoft YaHei", size=12)
        self.font_btn      = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_tip      = tkfont.Font(family="Microsoft YaHei", size=10)
        self.font_file     = tkfont.Font(family="Microsoft YaHei", size=10)

    # ── P1: 快捷键 ──
    def _bind_hotkeys(self):
        self.root.bind("<space>",  lambda e: self._hotkey_guard(self.random_question))
        self.root.bind("<Return>", lambda e: self._hotkey_guard(self.show_answer))
        self.root.bind("<Right>",  lambda e: self._hotkey_guard(self.random_question))
        self.root.bind("<f>",      lambda e: self._hotkey_guard(self.toggle_favorite))
        self.root.bind("<F>",      lambda e: self._hotkey_guard(self.toggle_favorite))

    def _hotkey_guard(self, fn):
        focused = self.root.focus_get()
        if isinstance(focused, tk.Entry):
            return
        fn()

    # ── UI 构建 ──
    def create_ui(self):
        self._build_header()
        self._build_file_bar()
        self._build_search_bar()
        self._build_divider()
        self._build_tip_bar()
        self._build_buttons()
        self._build_answer_panel()
        self._build_question_panel()
        if HAS_DND:
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<DragEnter>>", self._on_drag_enter)
            self.root.dnd_bind("<<DragLeave>>", self._on_drag_leave)
            self.root.dnd_bind("<<Drop>>",      self._on_drop)

    def _build_header(self):
        header = tk.Frame(self.root, bg=THEME["surface"], height=72)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=THEME["accent"], width=4).pack(side="left", fill="y")
        inner = tk.Frame(header, bg=THEME["surface"])
        inner.pack(side="left", fill="both", expand=True, padx=20)
        tk.Label(inner, text="本地随机抽题器", font=self.font_title,
                 bg=THEME["surface"], fg=THEME["text"]).pack(anchor="w", pady=(12, 0))
        tk.Label(inner, text="RANDOM  QUESTION  PICKER", font=self.font_subtitle,
                 bg=THEME["surface"], fg=THEME["accent"]).pack(anchor="w")
        tk.Label(header, text="Space=抽题  Enter=答案  →=下一题  F=收藏",
                 font=tkfont.Font(family="Consolas", size=8),
                 bg=THEME["surface"], fg=THEME["text_muted"]).pack(side="right", padx=20)

    def _build_file_bar(self):
        bar = tk.Frame(self.root, bg=THEME["surface2"], height=44)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        inner = tk.Frame(bar, bg=THEME["surface2"])
        inner.pack(side="left", padx=12, fill="y")

        def _btn(parent, text, fg, bg, cmd, hfg="#ffffff", hbg=None):
            _hbg = hbg or THEME["accent"]
            b = tk.Label(parent, text=text, font=self.font_file, bg=bg, fg=fg,
                         cursor="hand2", padx=10, pady=6, relief="flat")
            b.pack(side="left", pady=8, padx=2)
            b.bind("<Enter>", lambda _: b.config(fg=hfg, bg=_hbg))
            b.bind("<Leave>", lambda _: b.config(fg=fg, bg=bg))
            b.bind("<Button-1>", lambda _: cmd())
            return b

        _btn(inner, "  ＋  添加文件", "#ffffff", THEME["accent"],
             self.select_file, hbg=THEME["accent_hover"])
        tk.Frame(inner, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=8, pady=10)
        _btn(inner, "  ☰  管理文件", THEME["accent2"], THEME["surface2"],
             self.show_manage_files_window, hbg=THEME["accent2"])
        tk.Frame(inner, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=8, pady=10)
        self.file_label = tk.Label(inner, text="未加载任何文件",
                                   font=self.font_file, bg=THEME["surface2"], fg=THEME["text_dim"])
        self.file_label.pack(side="left", padx=4)

        right = tk.Frame(bar, bg=THEME["surface2"])
        right.pack(side="right", padx=8, fill="y")
        _btn(right, "  ★  查看收藏", "#f4c430", THEME["surface2"],
             self.show_favorites_window, hfg="#0f1117", hbg="#f4c430")
        tk.Frame(right, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=6, pady=10)
        _btn(right, "  ✗  错题本", THEME["wrong_fg"], THEME["surface2"],
             self.show_wrong_window, hbg=THEME["wrong_bg"])
        tk.Frame(right, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=6, pady=10)
        _btn(right, "  🤖  AI 助手", THEME["accent2"], THEME["surface2"],
             self.show_agent_window, hbg=THEME["accent2"])
        tk.Frame(right, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=6, pady=10)
        _btn(right, "  ⤓  导出题库", THEME["accent2"], THEME["surface2"],
             self.export_questions_markdown, hbg=THEME["accent2"])
        tk.Frame(right, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=6, pady=10)
        _btn(right, "  ↓  模板", THEME["accent2"], THEME["surface2"],
             self.download_template, hbg=THEME["accent2"])

    # ── P1: 搜索 + 筛选栏 ──
    def _build_search_bar(self):
        bar = tk.Frame(self.root, bg=THEME["bg"], height=38)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        inner = tk.Frame(bar, bg=THEME["bg"])
        inner.pack(side="left", padx=16, fill="y")

        tk.Label(inner, text="题库筛选：", font=self.font_file,
                 bg=THEME["bg"], fg=THEME["text_dim"]).pack(side="left", pady=8)
        self._filter_var = tk.StringVar(value="全部")
        self._filter_menu_btn = tk.Label(
            inner, textvariable=self._filter_var,
            font=self.font_file, bg=THEME["surface2"], fg=THEME["accent2"],
            cursor="hand2", padx=10, pady=3, relief="flat", width=14, anchor="w")
        self._filter_menu_btn.pack(side="left", pady=8, padx=(0, 8))
        self._filter_menu_btn.bind("<Button-1>", self._show_filter_menu)

        tk.Frame(inner, bg=THEME["border"], width=1).pack(side="left", fill="y", padx=8, pady=8)
        tk.Label(inner, text="搜索题目：", font=self.font_file,
                 bg=THEME["bg"], fg=THEME["text_dim"]).pack(side="left", pady=8)
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_change)
        se = tk.Entry(inner, textvariable=self._search_var,
                      font=self.font_file, bg=THEME["surface2"], fg=THEME["text"],
                      insertbackground=THEME["accent"], relief="flat", bd=0,
                      highlightthickness=1, highlightbackground=THEME["border"],
                      highlightcolor=THEME["accent"], width=26)
        se.pack(side="left", pady=8, ipady=4)
        self._search_result_label = tk.Label(inner, text="", font=self.font_file,
                                             bg=THEME["bg"], fg=THEME["text_dim"])
        self._search_result_label.pack(side="left", padx=8)

        right = tk.Frame(bar, bg=THEME["bg"])
        right.pack(side="right", padx=16, fill="y")
        self._wrong_mode_btn = tk.Label(
            right, text="  ✗  仅练错题",
            font=self.font_file, bg=THEME["bg"], fg=THEME["text_dim"],
            cursor="hand2", padx=10, pady=4, relief="flat")
        self._wrong_mode_btn.pack(side="right", pady=8)
        self._wrong_mode_btn.bind("<Button-1>", lambda _: self.toggle_wrong_mode())
        self._wrong_mode_btn.bind("<Enter>", lambda _: self._wrong_mode_btn.config(bg=THEME["surface2"]))
        self._wrong_mode_btn.bind("<Leave>", lambda _: self._wrong_mode_btn.config(
            bg=THEME["wrong_bg"] if self._wrong_mode else THEME["bg"]))

        # 搜索结果弹出列表
        self._search_popup = None

    def _show_filter_menu(self, event=None):
        menu = tk.Menu(self.root, tearoff=0,
                       bg=THEME["surface"], fg=THEME["text"],
                       activebackground=THEME["accent"], activeforeground="#fff",
                       font=self.font_file, bd=0, relief="flat")
        menu.add_command(label="全部", command=lambda: self._set_filter(None, "全部"))
        for fp in list(self.loaded_files.keys()):
            name = os.path.basename(fp)
            menu.add_command(label=name, command=lambda p=fp, n=name: self._set_filter(p, n))
        try:
            x = self._filter_menu_btn.winfo_rootx()
            y = self._filter_menu_btn.winfo_rooty() + self._filter_menu_btn.winfo_height()
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def _set_filter(self, file_path, label):
        self._filter_file = file_path
        self._filter_var.set(label)
        self._shuffle_pool = []  # 重置洗牌池
        self.show_tip(f"筛选：{label}", "success")

    def _get_active_indices(self):
        """根据筛选+错题模式，返回当前可用题目的索引列表"""
        return self.manager.get_active_indices(self.wrong_set)

    def _on_search_change(self, *args):
        kw = self._search_var.get().strip()
        if not kw:
            self._search_result_label.config(text="")
            self._close_search_popup()
            return
        matched = [(i, self.questions[i]) for i in range(len(self.questions))
                   if kw.lower() in self.questions[i].lower()]
        self._search_result_label.config(text=f"找到 {len(matched)} 题")
        self._show_search_popup(matched)

    def _show_search_popup(self, matched):
        self._close_search_popup()
        if not matched:
            return
        popup = tk.Toplevel(self.root)
        popup.overrideredirect(True)
        popup.configure(bg=THEME["surface"])
        popup.attributes("-topmost", True)
        self._search_popup = popup

        frame = tk.Frame(popup, bg=THEME["surface"],
                         highlightbackground=THEME["border"], highlightthickness=1)
        frame.pack(fill="both", expand=True)

        sb = tk.Scrollbar(frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        lb = tk.Listbox(frame, font=self.font_file,
                        bg=THEME["surface"], fg=THEME["text"],
                        selectbackground=THEME["accent"], selectforeground="#fff",
                        activestyle="none", relief="flat", bd=0,
                        highlightthickness=0, yscrollcommand=sb.set, height=min(8, len(matched)))
        sb.config(command=lb.yview)
        lb.pack(side="left", fill="both", expand=True)

        self._search_matched = matched
        for i, (idx, q) in enumerate(matched):
            src = os.path.basename(self.file_sources[idx]) if self.file_sources else ""
            lb.insert("end", f"  [{src}] {q[:55]}{'…' if len(q)>55 else ''}")

        def on_select(event):
            sel = lb.curselection()
            if not sel:
                return
            real_idx = self._search_matched[sel[0]][0]
            self.current_index = real_idx
            self._display_question(real_idx)
            self._search_var.set("")
            self._close_search_popup()

        lb.bind("<<ListboxSelect>>", on_select)
        lb.bind("<Return>", on_select)

        # 定位到搜索框下方
        self.root.update_idletasks()
        rx = self.root.winfo_rootx() + 16
        ry = self.root.winfo_rooty() + 72 + 44 + 38  # header+filebar+searchbar
        popup.geometry(f"520x{min(8,len(matched))*22+8}+{rx}+{ry}")
        popup.lift()

        # 点击其他地方关闭
        self.root.bind("<Button-1>", self._close_search_popup_event, "+")

    def _close_search_popup(self):
        if self._search_popup:
            try:
                self._search_popup.destroy()
            except Exception:
                pass
            self._search_popup = None
        self.root.unbind("<Button-1>")

    def _close_search_popup_event(self, event):
        if self._search_popup:
            self._close_search_popup()

    def _build_divider(self):
        tk.Frame(self.root, bg=THEME["border"], height=1).pack(fill="x")

    def _build_question_panel(self):
        wrapper = tk.Frame(self.root, bg=THEME["bg"])
        wrapper.pack(fill="both", expand=True, padx=20, pady=(16, 8))
        label_row = tk.Frame(wrapper, bg=THEME["bg"])
        label_row.pack(fill="x", pady=(0, 6))
        tk.Frame(label_row, bg=THEME["accent"], width=3).pack(side="left", fill="y", padx=(0, 8))
        tk.Label(label_row, text="题目", font=self.font_label,
                 bg=THEME["bg"], fg=THEME["accent"]).pack(side="left")
        self._shuffle_label = tk.Label(label_row, text="",
                                       font=self.font_tip, bg=THEME["bg"], fg=THEME["accent2"])
        self._shuffle_label.pack(side="left", padx=12)
        self.source_label = tk.Label(label_row, text="",
                                     font=self.font_tip, bg=THEME["bg"], fg=THEME["text_dim"])
        self.source_label.pack(side="right")
        card = tk.Frame(wrapper, bg=THEME["surface"],
                        highlightbackground=THEME["border"], highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.question_text = tk.Text(
            card, font=self.font_body, wrap="word", state="disabled",
            relief="flat", bd=0, bg=THEME["surface"], fg=THEME["text_muted"],
            insertbackground=THEME["accent"], selectbackground=THEME["accent"],
            selectforeground="#ffffff", padx=14, pady=12, spacing1=2, spacing3=2)
        q_scroll = tk.Scrollbar(card, command=self.question_text.yview,
                                bg=THEME["surface"], troughcolor=THEME["surface"],
                                activebackground=THEME["accent"],
                                relief="flat", bd=0, width=8)
        self.question_text.configure(yscrollcommand=q_scroll.set)
        q_scroll.pack(side="right", fill="y", pady=4, padx=(0, 4))
        self.question_text.pack(side="left", fill="both", expand=True)
        self._set_text(self.question_text, "请先添加文件，然后点击「随机抽题」开始练习",
                       fg=THEME["text_muted"])

    def _build_answer_panel(self):
        wrapper = tk.Frame(self.root, bg=THEME["bg"])
        wrapper.pack(fill="both", expand=False, padx=20, pady=(0, 8))
        label_row = tk.Frame(wrapper, bg=THEME["bg"])
        label_row.pack(fill="x", pady=(0, 6))
        tk.Frame(label_row, bg=THEME["accent2"], width=3).pack(side="left", fill="y", padx=(0, 8))
        tk.Label(label_row, text="答案", font=self.font_label,
                 bg=THEME["bg"], fg=THEME["accent2"]).pack(side="left")
        card = tk.Frame(wrapper, bg=THEME["surface"],
                        highlightbackground=THEME["border"], highlightthickness=1)
        card.pack(fill="x", expand=False)
        self.answer_text = tk.Text(
            card, height=6, font=self.font_body, wrap="word", state="disabled",
            relief="flat", bd=0, bg=THEME["surface"], fg=THEME["text_muted"],
            insertbackground=THEME["accent2"], selectbackground=THEME["accent2"],
            selectforeground="#ffffff", padx=14, pady=12, spacing1=2, spacing3=2)
        a_scroll = tk.Scrollbar(card, command=self.answer_text.yview,
                                bg=THEME["surface"], troughcolor=THEME["surface"],
                                activebackground=THEME["accent2"],
                                relief="flat", bd=0, width=8)
        self.answer_text.configure(yscrollcommand=a_scroll.set)
        a_scroll.pack(side="right", fill="y", pady=4, padx=(0, 4))
        self.answer_text.pack(side="left", fill="both", expand=True)
        self._set_text(self.answer_text, "点击「显示答案」查看标准答案", fg=THEME["text_muted"])
        self._refresh_fav_btn()

    def _build_buttons(self):
        btn_frame = tk.Frame(self.root, bg=THEME["bg"])
        btn_frame.pack(side="bottom", pady=4)
        for text, cmd, style in [
            ("随机抽题", self.random_question, "primary"),
            ("显示答案", self.show_answer,      "secondary"),
            ("下一题",   self.random_question,  "secondary"),
        ]:
            HoverButton(btn_frame, text=text, command=cmd,
                        style=style, font=self.font_btn).pack(side="left", padx=6)
        # 收藏按钮
        self._fav_btn = tk.Label(btn_frame, text="☆  收藏", font=self.font_btn,
                                  bg=THEME["btn2_bg"], fg="#6b7280",
                                  cursor="hand2", padx=22, pady=10, relief="flat")
        self._fav_btn.pack(side="left", padx=6)
        self._fav_btn.bind("<Button-1>", lambda _: self.toggle_favorite())
        self._fav_btn.bind("<Enter>",    lambda _: self._fav_btn.config(bg=THEME["surface2"]))
        self._fav_btn.bind("<Leave>",    lambda _: self._fav_btn.config(bg=THEME["btn2_bg"]))
        # 不会按钮
        self._wrong_btn = tk.Label(btn_frame, text="✗  不会", font=self.font_btn,
                                    bg=THEME["wrong_bg"], fg=THEME["wrong_fg"],
                                    cursor="hand2", padx=22, pady=10, relief="flat")
        self._wrong_btn.pack(side="left", padx=6)
        self._wrong_btn.bind("<Button-1>", lambda _: self.mark_wrong())
        self._wrong_btn.bind("<Enter>",    lambda _: self._wrong_btn.config(bg="#4a1828"))
        self._wrong_btn.bind("<Leave>",    lambda _: self._wrong_btn.config(bg=THEME["wrong_bg"]))

    def _build_tip_bar(self):
        footer = tk.Frame(self.root, bg=THEME["surface"], height=36)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.tip_label = tk.Label(footer, text="", font=self.font_tip,
                                  bg=THEME["surface"], fg=THEME["text_dim"])
        self.tip_label.pack(side="left", padx=20, pady=8)
        tk.Label(footer, text="先思考 · 再看答案",
                 font=tkfont.Font(family="Microsoft YaHei", size=9),
                 bg=THEME["surface"], fg=THEME["text_muted"]).pack(side="right", padx=20)

    # ── 工具方法 ──
    def _set_text(self, widget, content, fg=None):
        if fg is None:
            fg = THEME["text"]
        widget.configure(state="normal", fg=fg)
        widget.delete("1.0", "end")
        widget.insert("end", content)
        widget.configure(state="disabled")

    def _update_file_label(self):
        n_files = len(self.loaded_files)
        n_q = len(self.questions)
        if n_files == 0:
            self.file_label.config(text="未加载任何文件", fg=THEME["text_dim"])
        elif n_files == 1:
            fname = os.path.basename(list(self.loaded_files.keys())[0])
            self.file_label.config(text=f"{fname}（共 {n_q} 题）", fg=THEME["text"])
        else:
            self.file_label.config(text=f"{n_files} 个文件（共 {n_q} 题）", fg=THEME["text"])

    def _update_source_label(self):
        if self.current_index == -1 or not self.file_sources:
            self.source_label.config(text="")
            return
        src = self.file_sources[self.current_index]
        self.source_label.config(text=f"来源：{os.path.basename(src)}")

    def _update_shuffle_label(self):
        if not self._shuffle_pool:
            self._shuffle_label.config(text="")
        else:
            self._shuffle_label.config(text=f"本轮剩余 {len(self._shuffle_pool)} 题")

    # ── 拖拽 ──
    def _on_drag_enter(self, event):
        self.tip_label.config(text="  ⇩  松开鼠标以加载文件", fg=THEME["accent"])

    def _on_drag_leave(self, event):
        self.tip_label.config(text="", fg=THEME["text_dim"])

    def _on_drop(self, event):
        raw = event.data.strip()
        paths = self._parse_dnd_paths(raw)
        loaded, skipped = 0, []
        for path in paths:
            if not (path.endswith(".md") or path.endswith(".txt")):
                skipped.append(os.path.basename(path))
                continue
            if path in self.loaded_files:
                skipped.append(f"{os.path.basename(path)}（已加载）")
                continue
            if path.endswith(".md"):
                self._append_md_file(path)
            else:
                self._append_txt_file(path)
            loaded += 1
        if loaded > 0 and not skipped:
            self.show_tip(f"成功加载 {loaded} 个文件，共 {len(self.questions)} 题", "success")
        elif loaded > 0:
            self.show_tip(f"加载 {loaded} 个文件，跳过：{', '.join(skipped)}", "success")
        else:
            self.show_tip(f"未加载任何文件，跳过：{', '.join(skipped)}", "error")
        self._update_file_label()
        self._refresh_fav_btn()

    @staticmethod
    def _parse_dnd_paths(raw):
        paths = []
        i = 0
        while i < len(raw):
            if raw[i] == "{":
                j = raw.index("}", i)
                paths.append(raw[i+1:j])
                i = j + 1
            elif raw[i] == " ":
                i += 1
            else:
                j = raw.find(" ", i)
                if j == -1:
                    paths.append(raw[i:])
                    break
                paths.append(raw[i:j])
                i = j + 1
        return [p.strip() for p in paths if p.strip()]

    # ── 文件选择 ──
    def select_file(self):
        paths = filedialog.askopenfilenames(
            title="选择题目文件（可多选）",
            filetypes=[("题目文件", "*.txt *.md"), ("TXT文件", "*.txt"), ("Markdown文件", "*.md")]
        )
        if not paths:
            self.show_tip("未选择任何文件", "error")
            return
        loaded, dup, failed = 0, [], []
        for path in paths:
            if path in self.loaded_files:
                dup.append(os.path.basename(path))
                continue
            before = len(self.questions)
            ok = self._append_md_file(path) if path.endswith(".md") else self._append_txt_file(path)
            if ok and len(self.questions) > before:
                loaded += 1
            elif not ok:
                failed.append(os.path.basename(path))
        self._update_file_label()
        self._refresh_fav_btn()
        parts = []
        if loaded:
            parts.append(f"成功加载 {loaded} 个文件，共 {len(self.questions)} 题")
        if dup:
            parts.append(f"重复跳过：{', '.join(dup)}")
        if failed:
            parts.append(f"失败：{', '.join(failed)}")
        if parts:
            self.show_tip("；".join(parts), "success" if loaded else "error")

    # ── 文件解析 ──
    def _append_md_file(self, file_path):
        new_qs, new_as = parse_markdown(file_path)
        if new_qs is None:
            self.show_tip(f"{os.path.basename(file_path)} 读取失败或未解析到题目，请检查格式", "error")
            return False
        if len(new_qs) == 0:
            self.show_tip(f"{os.path.basename(file_path)} 未解析到题目，请检查格式", "error")
            return False
        self.manager.add_questions(file_path, new_qs, new_as)
        return True

    def _append_txt_file(self, file_path):
        new_qs, new_as, skipped = parse_text(file_path)
        if new_qs is None:
            self.show_tip(f"{os.path.basename(file_path)} 读取失败或未解析到题目，请检查格式", "error")
            return False
        if len(new_qs) == 0:
            self.show_tip(f"{os.path.basename(file_path)} 未解析到题目，请检查格式", "error")
            return False
        self.manager.add_questions(file_path, new_qs, new_as)
        if skipped:
            self.show_tip(
                f"{os.path.basename(file_path)} 加载 {len(new_qs)} 题，跳过 {skipped} 道格式异常题",
                "error"
            )
        return True

    # ── 文件管理窗口 ──
    def show_manage_files_window(self):
        win = tk.Toplevel(self.root)
        win.title("已加载文件")
        win.geometry("580x400")
        win.resizable(False, False)
        win.configure(bg=THEME["bg"])
        win.transient(self.root)
        win.grab_set()
        header = tk.Frame(win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=THEME["accent2"], width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ☰  已加载文件",
                 font=self.font_label, bg=THEME["surface"], fg=THEME["accent2"]
                 ).pack(side="left", padx=12, pady=12)
        list_frame = tk.Frame(win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["accent"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        lb = tk.Listbox(list_frame, font=self.font_body,
                        bg=THEME["surface"], fg=THEME["text"],
                        selectbackground=THEME["accent"], selectforeground="#ffffff",
                        activestyle="none", relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=THEME["border"],
                        yscrollcommand=sb.set)
        sb.config(command=lb.yview)
        lb.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        total_lbl = tk.Label(bottom, text="", font=self.font_file,
                             bg=THEME["surface"], fg=THEME["text_dim"])
        total_lbl.pack(side="right", padx=16)

        def _populate():
            lb.delete(0, "end")
            for fp, cnt in self.loaded_files.items():
                lb.insert("end", f"  {os.path.basename(fp)}  —  {cnt} 题    [{fp}]")
            total_lbl.config(text=f"共 {len(self.loaded_files)} 个文件 / {len(self.questions)} 题")

        def remove_selected():
            sel = lb.curselection()
            if not sel:
                return
            item_text = lb.get(sel[0])
            fp = item_text[item_text.rfind("[")+1:item_text.rfind("]")]
            self._remove_file(fp)
            _populate()
            self._update_file_label()
            self._update_source_label()
            self._refresh_fav_btn()
            self.show_tip(f"已移除：{os.path.basename(fp)}", "success")

        def clear_all():
            self.manager.clear_all()
            self._set_text(self.question_text, "请先添加文件，然后点击「随机抽题」开始练习", fg=THEME["text_muted"])
            self._set_text(self.answer_text, "点击「显示答案」查看标准答案", fg=THEME["text_muted"])
            self.source_label.config(text="")
            _populate()
            self._update_file_label()
            self._refresh_fav_btn()
            self.show_tip("已清空所有文件", "success")

        for btn_text, btn_cmd, btn_fg in [
            ("移除选中文件", remove_selected, THEME["error"]),
            ("清空全部",     clear_all,       THEME["text_dim"]),
        ]:
            b = tk.Label(bottom, text=btn_text, font=self.font_file,
                         bg=THEME["surface"], fg=btn_fg,
                         cursor="hand2", padx=16, pady=6, relief="flat")
            b.pack(side="left", padx=12, pady=10)
            b.bind("<Button-1>", lambda _, c=btn_cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.config(bg=THEME["surface2"]))
            b.bind("<Leave>", lambda e, w=b: w.config(bg=THEME["surface"]))
        _populate()

    def _remove_file(self, file_path):
        self.manager.remove_file(file_path)
        if self.current_index == -1:
            self._set_text(self.question_text, "请先添加文件，然后点击「随机抽题」开始练习", fg=THEME["text_muted"])
            self._set_text(self.answer_text, "点击「显示答案」查看标准答案", fg=THEME["text_muted"])
            self.source_label.config(text="")

    # ══════════════════════════════════════════════════════════════
    #  P1: 洗牌模式核心 + 展示题目
    # ══════════════════════════════════════════════════════════════
    def _display_question(self, idx):
        """将索引 idx 的题目展示到 UI"""
        idx_info = f"[{idx + 1} / {len(self.questions)}]\n\n"
        self._set_text(self.question_text, idx_info + self.questions[idx])
        self.question_text.configure(state="normal")
        self.question_text.tag_configure(
            "idx", foreground=THEME["text_dim"],
            font=tkfont.Font(family="Microsoft YaHei", size=10))
        self.question_text.tag_add("idx", "1.0", "2.0")
        self.question_text.configure(state="disabled")
        self._set_text(self.answer_text, "点击「显示答案」查看标准答案", fg=THEME["text_muted"])
        self.question_text.yview_moveto(0)
        self.answer_text.yview_moveto(0)
        self._update_source_label()
        self._refresh_fav_btn()
        self._refresh_wrong_btn()
        self._update_shuffle_label()

    def random_question(self):
        active = self._get_active_indices()
        if not active:
            if self._wrong_mode:
                self.show_tip("错题本为空，请先标记不会的题目", "error")
            else:
                self.show_tip("无可用题目，请先添加文件", "error")
            return
        idx, need_refill = self.manager.pick_next_question(self.wrong_set)
        if need_refill:
            self.show_tip("本轮已抽完，重新开始新一轮 ✓", "success")
        self._display_question(idx)

    def show_answer(self):
        if self.current_index == -1:
            self.show_tip("请先点击随机抽题", "error")
            return
        self._set_text(self.answer_text, self.answers[self.current_index], fg=THEME["answer_fg"])

    def show_tip(self, text, level="error"):
        if self._tip_after_id is not None:
            self.root.after_cancel(self._tip_after_id)
        color = THEME["success"] if level == "success" else THEME["error"]
        self.tip_label.config(text=f"  {'✓' if level == 'success' else '!'} {text}", fg=color)
        self._tip_after_id = self.root.after(3000, lambda: self.tip_label.config(text=""))

    # ══════════════════════════════════════════════════════════════
    #  P1: 错题本
    # ══════════════════════════════════════════════════════════════
    def _load_wrong(self):
        self.wrong_set = self.storage.load_wrong()

    def _save_wrong(self):
        ok = self.storage.save_wrong(self.wrong_set)
        if not ok:
            self.show_tip("错题保存失败", "error")

    def mark_wrong(self):
        if self.current_index == -1:
            self.show_tip("请先随机抽题", "error")
            return
        q = self.questions[self.current_index]
        if q in self.wrong_set:
            self.wrong_set.discard(q)
            self.show_tip("已从错题本移除", "success")
        else:
            self.wrong_set.add(q)
            self.show_tip("已加入错题本！", "success")
        self._save_wrong()
        self._refresh_wrong_btn()

    def _refresh_wrong_btn(self):
        if self._wrong_btn is None:
            return
        if self.current_index != -1 and self.questions[self.current_index] in self.wrong_set:
            self._wrong_btn.config(text="✓  已标错", fg="#ffaa00", bg="#3a2800")
        else:
            self._wrong_btn.config(text="✗  不会", fg=THEME["wrong_fg"], bg=THEME["wrong_bg"])

    def toggle_wrong_mode(self):
        self._wrong_mode = not self._wrong_mode
        self._shuffle_pool = []
        if self._wrong_mode:
            self._wrong_mode_btn.config(text="  ✓  错题模式", fg="#ffaa00", bg=THEME["wrong_bg"])
            self.show_tip(f"已切换为错题模式（{len(self.wrong_set)} 题）", "success")
        else:
            self._wrong_mode_btn.config(text="  ✗  仅练错题", fg=THEME["text_dim"], bg=THEME["bg"])
            self.show_tip("已切换为全部模式", "success")

    def show_wrong_window(self):
        win = tk.Toplevel(self.root)
        win.title("错题本")
        win.geometry("660x480")
        win.resizable(False, False)
        win.configure(bg=THEME["bg"])
        win.transient(self.root)
        win.grab_set()
        header = tk.Frame(win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=THEME["wrong_fg"], width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ✗  错题本",
                 font=self.font_label, bg=THEME["surface"], fg=THEME["wrong_fg"]
                 ).pack(side="left", padx=12, pady=12)
        list_frame = tk.Frame(win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["wrong_fg"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        lb = tk.Listbox(list_frame, font=self.font_body,
                        bg=THEME["surface"], fg=THEME["text"],
                        selectbackground=THEME["wrong_bg"], selectforeground=THEME["wrong_fg"],
                        activestyle="none", relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=THEME["border"],
                        yscrollcommand=sb.set)
        sb.config(command=lb.yview)
        lb.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        count_lbl = tk.Label(bottom, text="", font=self.font_file,
                             bg=THEME["surface"], fg=THEME["text_dim"])
        count_lbl.pack(side="right", padx=16)
        wrong_list = sorted(self.wrong_set)

        def _populate():
            lb.delete(0, "end")
            for i, q in enumerate(wrong_list):
                lb.insert("end", f"  {i+1}. {q[:60]}{'…' if len(q)>60 else ''}")
            count_lbl.config(text=f"共 {len(wrong_list)} 题")

        def goto():
            sel = lb.curselection()
            if not sel:
                return
            q_text = wrong_list[sel[0]]
            if q_text in self.questions:
                gi = self.questions.index(q_text)
                self.current_index = gi
                self._display_question(gi)
                win.destroy()
            else:
                self.show_tip("请先加载对应题库文件", "error")

        def remove_sel():
            sel = lb.curselection()
            if not sel:
                return
            q_text = wrong_list.pop(sel[0])
            self.wrong_set.discard(q_text)
            self._save_wrong()
            self._refresh_wrong_btn()
            _populate()

        def clear_all():
            wrong_list.clear()
            self.wrong_set.clear()
            self._save_wrong()
            self._refresh_wrong_btn()
            _populate()

        for btn_text, btn_cmd, btn_fg in [
            ("跳转到该题", goto,       THEME["accent"]),
            ("移除选中",   remove_sel, THEME["wrong_fg"]),
            ("清空全部",   clear_all,  THEME["text_dim"]),
        ]:
            b = tk.Label(bottom, text=btn_text, font=self.font_file,
                         bg=THEME["surface"], fg=btn_fg,
                         cursor="hand2", padx=16, pady=6, relief="flat")
            b.pack(side="left", padx=12, pady=10)
            b.bind("<Button-1>", lambda _, c=btn_cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.config(bg=THEME["surface2"]))
            b.bind("<Leave>", lambda e, w=b: w.config(bg=THEME["surface"]))
        _populate()

    # ══════════════════════════════════════════════════════════════
    #  收藏功能
    # ══════════════════════════════════════════════════════════════
    def _load_favorites(self):
        self.favorites = self.storage.load_favorites()

    def _save_favorites(self):
        ok = self.storage.save_favorites(self.favorites)
        if not ok:
            self.show_tip("收藏保存失败", "error")

    def _current_source_file(self):
        if self.current_index == -1 or self.current_index >= len(self.file_sources):
            return ""
        return self.file_sources[self.current_index]

    def _is_favorited(self):
        src = self._current_source_file()
        if not src:
            return False
        return self.questions[self.current_index] in self.favorites.get(src, [])

    def _refresh_fav_btn(self):
        if self._fav_btn is None:
            return
        if self._is_favorited():
            self._fav_btn.config(text="★  已收藏", fg="#f4c430", bg="#2a2400")
            self._fav_btn.bind("<Enter>", lambda _: self._fav_btn.config(bg="#3a3200"))
            self._fav_btn.bind("<Leave>", lambda _: self._fav_btn.config(bg="#2a2400"))
        else:
            self._fav_btn.config(text="☆  收藏", fg="#6b7280", bg=THEME["btn2_bg"])
            self._fav_btn.bind("<Enter>", lambda _: self._fav_btn.config(bg=THEME["surface2"]))
            self._fav_btn.bind("<Leave>", lambda _: self._fav_btn.config(bg=THEME["btn2_bg"]))

    def toggle_favorite(self):
        if self.current_index == -1:
            self.show_tip("请先随机抽题再收藏", "error")
            return
        src = self._current_source_file()
        if not src:
            self.show_tip("请先选择题目文件", "error")
            return
        q = self.questions[self.current_index]
        favs = self.favorites.setdefault(src, [])
        if q in favs:
            favs.remove(q)
            self.show_tip("已取消收藏", "success")
        else:
            favs.append(q)
            self.show_tip("收藏成功！", "success")
        self._save_favorites()
        self._refresh_fav_btn()

    def show_favorites_window(self):
        win = tk.Toplevel(self.root)
        win.title("收藏列表")
        win.geometry("660x480")
        win.resizable(False, False)
        win.configure(bg=THEME["bg"])
        win.transient(self.root)
        win.grab_set()
        header = tk.Frame(win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg="#f4c430", width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ★  我的收藏",
                 font=self.font_label, bg=THEME["surface"], fg="#f4c430"
                 ).pack(side="left", padx=12, pady=12)

        ctrl_bar = tk.Frame(win, bg=THEME["surface2"], height=38)
        ctrl_bar.pack(fill="x")
        ctrl_bar.pack_propagate(False)
        self._fav_file_var = tk.StringVar()
        self._fav_selected_path = ""

        def _display_name(fp, fwf):
            """文件显示名，多文件同名时加上级目录区分"""
            parent = os.path.basename(os.path.dirname(fp))
            return f"{os.path.basename(fp)} ({parent})" if len(fwf) > 1 else os.path.basename(fp)

        def _get_files_with_favs():
            """实时从 self.favorites 获取有收藏的文件列表"""
            return [fp for fp, qs in self.favorites.items() if qs]

        tk.Label(ctrl_bar, text="题库：", font=self.font_file,
                 bg=THEME["surface2"], fg=THEME["text_dim"]
                 ).pack(side="left", padx=(16, 4), pady=8)

        # 下拉菜单容器，后续动态重建
        opt_container = tk.Frame(ctrl_bar, bg=THEME["surface2"])
        opt_container.pack(side="left")

        def _rebuild_dropdown():
            """根据最新 favorites 重建下拉菜单并刷新列表"""
            fwf = _get_files_with_favs()
            # 若当前选中路径已无收藏，重置为第一个有收藏的文件
            if self._fav_selected_path not in fwf:
                if fwf:
                    self._fav_selected_path = fwf[0]
                else:
                    self._fav_selected_path = ""
            # 更新显示名
            if self._fav_selected_path:
                self._fav_file_var.set(_display_name(self._fav_selected_path, fwf))
            else:
                self._fav_file_var.set("（无收藏）")
            # 销毁旧下拉菜单，重建
            for w in opt_container.winfo_children():
                w.destroy()
            if fwf:
                display_names = [_display_name(fp, fwf) for fp in fwf]
                opt = tk.OptionMenu(
                    opt_container, self._fav_file_var, *display_names,
                    command=lambda name: _on_select(name, fwf)
                )
                opt.config(bg=THEME["surface2"], fg=THEME["text"],
                           activebackground=THEME["accent"], activeforeground="#fff",
                           highlightthickness=0, relief="flat", font=self.font_file)
                opt["menu"].config(bg=THEME["surface"], fg=THEME["text"], font=self.font_file)
                opt.pack(side="left")
            _populate_list()

        def _on_select(name, fwf):
            for fp in fwf:
                if _display_name(fp, fwf) == name:
                    self._fav_selected_path = fp
                    break
            _populate_list()

        list_frame = tk.Frame(win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["accent"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        fav_lb = tk.Listbox(list_frame, font=self.font_body,
                            bg=THEME["surface"], fg=THEME["text"],
                            selectbackground=THEME["accent"], selectforeground="#ffffff",
                            activestyle="none", relief="flat", bd=0,
                            highlightthickness=1, highlightbackground=THEME["border"],
                            yscrollcommand=sb.set)
        sb.config(command=fav_lb.yview)
        fav_lb.pack(side="left", fill="both", expand=True)
        bottom = tk.Frame(win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        fav_count_lbl = tk.Label(bottom, text="", font=self.font_file,
                                 bg=THEME["surface"], fg=THEME["text_dim"])
        fav_count_lbl.pack(side="right", padx=16)

        def _populate_list():
            fav_lb.delete(0, "end")
            favs = self.favorites.get(self._fav_selected_path, [])
            for i, q in enumerate(favs):
                fav_lb.insert("end", f"  {i+1}. {q[:60]}{'…' if len(q)>60 else ''}")
            fav_count_lbl.config(text=f"共 {len(favs)} 题")

        def goto_question():
            sel = fav_lb.curselection()
            if not sel:
                return
            favs = self.favorites.get(self._fav_selected_path, [])
            if sel[0] >= len(favs):
                return
            q_text = favs[sel[0]]
            if self._fav_selected_path in self.loaded_files and q_text in self.questions:
                for gi, (q, src) in enumerate(zip(self.questions, self.file_sources)):
                    if q == q_text and src == self._fav_selected_path:
                        self.current_index = gi
                        break
                self._display_question(self.current_index)
                win.destroy()
            else:
                self.show_tip("请先在主界面加载对应题库文件", "error")

        def remove_selected():
            sel = fav_lb.curselection()
            if not sel:
                return
            favs = self.favorites.get(self._fav_selected_path, [])
            if sel[0] < len(favs):
                favs.pop(sel[0])
                self._save_favorites()
                self._refresh_fav_btn()
                _rebuild_dropdown()

        def clear_all():
            if self._fav_selected_path:
                self.favorites[self._fav_selected_path] = []
                self._save_favorites()
                self._refresh_fav_btn()
                _rebuild_dropdown()

        for btn_text, btn_cmd, btn_fg in [
            ("跳转到该题", goto_question,  THEME["accent"]),
            ("删除选中",   remove_selected, THEME["error"]),
            ("清空全部",   clear_all,       THEME["text_dim"]),
        ]:
            b = tk.Label(bottom, text=btn_text, font=self.font_file,
                         bg=THEME["surface"], fg=btn_fg,
                         cursor="hand2", padx=16, pady=6, relief="flat")
            b.pack(side="left", padx=12, pady=10)
            b.bind("<Button-1>", lambda _, c=btn_cmd: c())
            b.bind("<Enter>", lambda e, w=b: w.config(bg=THEME["surface2"]))
            b.bind("<Leave>", lambda e, w=b: w.config(bg=THEME["surface"]))
        # 初始化：动态构建下拉菜单并填充列表
        # 先设置默认选中文件
        _fwf_init = _get_files_with_favs()
        if _fwf_init:
            default_fp = self._current_source_file()
            if default_fp not in _fwf_init:
                default_fp = _fwf_init[0]
            self._fav_selected_path = default_fp
        _rebuild_dropdown()

    def _on_fav_file_change(self, name, files_with_favs, fav_lb, fav_count_lbl):
        # 直接按索引对应，不用文件名反查（避免同名文件歧义）
        def _display_name(fp):
            parent = os.path.basename(os.path.dirname(fp))
            return f"{os.path.basename(fp)} ({parent})" if len(files_with_favs) > 1 else os.path.basename(fp)
        for fp in files_with_favs:
            if _display_name(fp) == name:
                self._fav_selected_path = fp
                break
        fav_lb.delete(0, "end")
        favs = self.favorites.get(self._fav_selected_path, [])
        for i, q in enumerate(favs):
            fav_lb.insert("end", f"  {i+1}. {q[:60]}{'…' if len(q)>60 else ''}")
        fav_count_lbl.config(text=f"共 {len(favs)} 题")

    def show_agent_window(self):
        from ui.windows import AgentWindow

        if self.agent is None:
            try:
                self.agent = InterviewAgent()
            except Exception as e:
                self.show_tip(f"AI 助手初始化失败：{e}", "error")
                return

        AgentWindow(self.root, self.agent)

    def export_questions_markdown(self):
        if not self.questions:
            self.show_tip("无可导出题目，请先加载题库", "error")
            return

        template_path = filedialog.askopenfilename(
            title="选择导出模板",
            filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")],
            initialdir=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        )
        if not template_path:
            return

        save_path = filedialog.asksaveasfilename(
            title="保存导出文档",
            initialfile="题库导出.md",
            defaultextension=".md",
            filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")]
        )
        if not save_path:
            return

        try:
            title = os.path.splitext(os.path.basename(save_path))[0] or "题库导出"
            out_path = InterviewAgent.generate_markdown_from_template(
                template_path=template_path,
                output_path=save_path,
                questions=self.questions,
                answers=self.answers,
                file_sources=self.file_sources,
                title=title,
            )
            self.show_tip(f"导出成功：{out_path}", "success")
        except Exception as e:
            self.show_tip(f"导出失败：{e}", "error")

    def download_template(self):
        save_path = filedialog.asksaveasfilename(
            title="保存模板文件",
            initialfile="模板_多章节格式.md",
            defaultextension=".md",
            filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")]
        )
        if not save_path:
            return
        try:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(TEMPLATE_MULTI_CHAPTER)
            self.show_tip(f"模板已保存至：{save_path}", "success")
        except Exception as e:
            self.show_tip(f"保存失败：{e}", "error")


def main():
    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    app = RandomQuestionGenerator(root)
    root.mainloop()


# ── 启动程序 ──
if __name__ == "__main__":
    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    app = RandomQuestionGenerator(root)
    root.mainloop()
