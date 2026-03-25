"""各类窗口UI"""
import asyncio
import os
import queue
import re
import threading
import tkinter as tk
from tkinter import filedialog, font as tkfont

from config import THEME, THEME_AGENT
from core.parser import parse_markdown
from ui.components import SimpleButton, set_text


class ManageFilesWindow:
    """文件管理窗口"""
    
    def __init__(self, parent, manager, on_update_callback):
        self.manager = manager
        self.on_update = on_update_callback
        self.win = tk.Toplevel(parent)
        self.win.title("已加载文件")
        self.win.geometry("580x400")
        self.win.resizable(False, False)
        self.win.configure(bg=THEME["bg"])
        self.win.transient(parent)
        self.win.grab_set()
        
        self.font_label = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_body = tkfont.Font(family="Microsoft YaHei", size=12)
        self.font_file = tkfont.Font(family="Microsoft YaHei", size=10)
        
        self._build_ui()
        self._populate()

    def _build_ui(self):
        header = tk.Frame(self.win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=THEME["accent2"], width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ☰  已加载文件",
                 font=self.font_label, bg=THEME["surface"], fg=THEME["accent2"]
                 ).pack(side="left", padx=12, pady=12)
        
        list_frame = tk.Frame(self.win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["accent"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        self.lb = tk.Listbox(list_frame, font=self.font_body,
                        bg=THEME["surface"], fg=THEME["text"],
                        selectbackground=THEME["accent"], selectforeground="#ffffff",
                        activestyle="none", relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=THEME["border"],
                        yscrollcommand=sb.set)
        sb.config(command=self.lb.yview)
        self.lb.pack(side="left", fill="both", expand=True)
        
        bottom = tk.Frame(self.win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        self.total_lbl = tk.Label(bottom, text="", font=self.font_file,
                             bg=THEME["surface"], fg=THEME["text_dim"])
        self.total_lbl.pack(side="right", padx=16)
        
        for btn_text, btn_cmd, btn_fg in [
            ("移除选中文件", self._remove_selected, THEME["error"]),
            ("清空全部", self._clear_all, THEME["text_dim"]),
        ]:
            b = SimpleButton(bottom, text=btn_text, command=btn_cmd, fg=btn_fg,
                           bg=THEME["surface"], hover_bg=THEME["surface2"],
                           font=self.font_file, padx=16, pady=6)
            b.pack(side="left", padx=12, pady=10)

    def _populate(self):
        self.lb.delete(0, "end")
        for fp, cnt in self.manager.loaded_files.items():
            self.lb.insert("end", f"  {os.path.basename(fp)}  —  {cnt} 题    [{fp}]")
        self.total_lbl.config(text=f"共 {len(self.manager.loaded_files)} 个文件 / {len(self.manager.questions)} 题")

    def _remove_selected(self):
        sel = self.lb.curselection()
        if not sel:
            return
        item_text = self.lb.get(sel[0])
        fp = item_text[item_text.rfind("[")+1:item_text.rfind("]")]
        self.manager.remove_file(fp)
        self._populate()
        self.on_update()

    def _clear_all(self):
        self.manager.clear_all()
        self._populate()
        self.on_update()


class WrongWindow:
    """错题本窗口"""
    
    def __init__(self, parent, manager, wrong_set, on_goto_callback):
        self.manager = manager
        self.wrong_set = wrong_set
        self.on_goto = on_goto_callback
        self.win = tk.Toplevel(parent)
        self.win.title("错题本")
        self.win.geometry("660x480")
        self.win.resizable(False, False)
        self.win.configure(bg=THEME["bg"])
        self.win.transient(parent)
        self.win.grab_set()
        
        self.font_label = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_body = tkfont.Font(family="Microsoft YaHei", size=12)
        self.font_file = tkfont.Font(family="Microsoft YaHei", size=10)
        self.wrong_list = sorted(self.wrong_set)
        
        self._build_ui()
        self._populate()

    def _build_ui(self):
        header = tk.Frame(self.win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg=THEME["wrong_fg"], width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ✗  错题本",
                 font=self.font_label, bg=THEME["surface"], fg=THEME["wrong_fg"]
                 ).pack(side="left", padx=12, pady=12)
        
        list_frame = tk.Frame(self.win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["wrong_fg"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        self.lb = tk.Listbox(list_frame, font=self.font_body,
                        bg=THEME["surface"], fg=THEME["text"],
                        selectbackground=THEME["wrong_bg"], selectforeground=THEME["wrong_fg"],
                        activestyle="none", relief="flat", bd=0,
                        highlightthickness=1, highlightbackground=THEME["border"],
                        yscrollcommand=sb.set)
        sb.config(command=self.lb.yview)
        self.lb.pack(side="left", fill="both", expand=True)
        
        bottom = tk.Frame(self.win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        self.count_lbl = tk.Label(bottom, text="", font=self.font_file,
                             bg=THEME["surface"], fg=THEME["text_dim"])
        self.count_lbl.pack(side="right", padx=16)
        
        for btn_text, btn_cmd, btn_fg in [
            ("跳转到该题", self._goto, THEME["accent"]),
            ("移除选中", self._remove_sel, THEME["wrong_fg"]),
            ("清空全部", self._clear_all, THEME["text_dim"]),
        ]:
            b = SimpleButton(bottom, text=btn_text, command=btn_cmd, fg=btn_fg,
                           bg=THEME["surface"], hover_bg=THEME["surface2"],
                           font=self.font_file, padx=16, pady=6)
            b.pack(side="left", padx=12, pady=10)

    def _populate(self):
        self.lb.delete(0, "end")
        for i, q in enumerate(self.wrong_list):
            self.lb.insert("end", f"  {i+1}. {q[:60]}{'…' if len(q)>60 else ''}")
        self.count_lbl.config(text=f"共 {len(self.wrong_list)} 题")

    def _goto(self):
        sel = self.lb.curselection()
        if not sel:
            return
        q_text = self.wrong_list[sel[0]]
        if q_text in self.manager.questions:
            gi = self.manager.questions.index(q_text)
            self.on_goto(gi)
            self.win.destroy()

    def _remove_sel(self):
        sel = self.lb.curselection()
        if not sel:
            return
        q_text = self.wrong_list.pop(sel[0])
        self.wrong_set.discard(q_text)
        self._populate()

    def _clear_all(self):
        self.wrong_list.clear()
        self.wrong_set.clear()
        self._populate()


class FavoritesWindow:
    """收藏窗口"""
    
    def __init__(self, parent, manager, favorites, on_goto_callback):
        self.manager = manager
        self.favorites = favorites
        self.on_goto = on_goto_callback
        self.selected_path = ""
        
        self.win = tk.Toplevel(parent)
        self.win.title("收藏列表")
        self.win.geometry("660x480")
        self.win.resizable(False, False)
        self.win.configure(bg=THEME["bg"])
        self.win.transient(parent)
        self.win.grab_set()
        
        self.font_label = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_body = tkfont.Font(family="Microsoft YaHei", size=12)
        self.font_file = tkfont.Font(family="Microsoft YaHei", size=10)
        
        self._build_ui()
        self._init_selection()

    def _build_ui(self):
        header = tk.Frame(self.win, bg=THEME["surface"], height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(header, bg="#f4c430", width=4).pack(side="left", fill="y")
        tk.Label(header, text="  ★  我的收藏",
                 font=self.font_label, bg=THEME["surface"], fg="#f4c430"
                 ).pack(side="left", padx=12, pady=12)
        
        ctrl_bar = tk.Frame(self.win, bg=THEME["surface2"], height=38)
        ctrl_bar.pack(fill="x")
        ctrl_bar.pack_propagate(False)
        tk.Label(ctrl_bar, text="题库：", font=self.font_file,
                 bg=THEME["surface2"], fg=THEME["text_dim"]
                 ).pack(side="left", padx=(16, 4), pady=8)
        
        self.file_var = tk.StringVar()
        self.opt_container = tk.Frame(ctrl_bar, bg=THEME["surface2"])
        self.opt_container.pack(side="left")
        
        list_frame = tk.Frame(self.win, bg=THEME["bg"])
        list_frame.pack(fill="both", expand=True, padx=16, pady=10)
        sb = tk.Scrollbar(list_frame, bg=THEME["surface"], troughcolor=THEME["surface"],
                          activebackground=THEME["accent"], relief="flat", bd=0, width=8)
        sb.pack(side="right", fill="y")
        self.fav_lb = tk.Listbox(list_frame, font=self.font_body,
                            bg=THEME["surface"], fg=THEME["text"],
                            selectbackground=THEME["accent"], selectforeground="#ffffff",
                            activestyle="none", relief="flat", bd=0,
                            highlightthickness=1, highlightbackground=THEME["border"],
                            yscrollcommand=sb.set)
        sb.config(command=self.fav_lb.yview)
        self.fav_lb.pack(side="left", fill="both", expand=True)
        
        bottom = tk.Frame(self.win, bg=THEME["surface"], height=52)
        bottom.pack(fill="x", side="bottom")
        bottom.pack_propagate(False)
        self.fav_count_lbl = tk.Label(bottom, text="", font=self.font_file,
                                 bg=THEME["surface"], fg=THEME["text_dim"])
        self.fav_count_lbl.pack(side="right", padx=16)
        
        for btn_text, btn_cmd, btn_fg in [
            ("跳转到该题", self._goto_question, THEME["accent"]),
            ("删除选中", self._remove_selected, THEME["error"]),
            ("清空全部", self._clear_all, THEME["text_dim"]),
        ]:
            b = SimpleButton(bottom, text=btn_text, command=btn_cmd, fg=btn_fg,
                           bg=THEME["surface"], hover_bg=THEME["surface2"],
                           font=self.font_file, padx=16, pady=6)
            b.pack(side="left", padx=12, pady=10)

    def _get_files_with_favs(self):
        return [fp for fp, qs in self.favorites.items() if qs]

    def _display_name(self, fp, fwf):
        parent = os.path.basename(os.path.dirname(fp))
        return f"{os.path.basename(fp)} ({parent})" if len(fwf) > 1 else os.path.basename(fp)

    def _init_selection(self):
        fwf = self._get_files_with_favs()
        if fwf:
            self.selected_path = fwf[0]
        self._rebuild_dropdown()

    def _rebuild_dropdown(self):
        fwf = self._get_files_with_favs()
        if self.selected_path not in fwf:
            self.selected_path = fwf[0] if fwf else ""
        
        if self.selected_path:
            self.file_var.set(self._display_name(self.selected_path, fwf))
        else:
            self.file_var.set("（无收藏）")
        
        for w in self.opt_container.winfo_children():
            w.destroy()
        
        if fwf:
            display_names = [self._display_name(fp, fwf) for fp in fwf]
            opt = tk.OptionMenu(
                self.opt_container, self.file_var, *display_names,
                command=lambda name: self._on_select(name, fwf)
            )
            opt.config(bg=THEME["surface2"], fg=THEME["text"],
                       activebackground=THEME["accent"], activeforeground="#fff",
                       highlightthickness=0, relief="flat", font=self.font_file)
            opt["menu"].config(bg=THEME["surface"], fg=THEME["text"], font=self.font_file)
            opt.pack(side="left")
        
        self._populate_list()

    def _on_select(self, name, fwf):
        for fp in fwf:
            if self._display_name(fp, fwf) == name:
                self.selected_path = fp
                break
        self._populate_list()

    def _populate_list(self):
        self.fav_lb.delete(0, "end")
        favs = self.favorites.get(self.selected_path, [])
        for i, q in enumerate(favs):
            self.fav_lb.insert("end", f"  {i+1}. {q[:60]}{'…' if len(q)>60 else ''}")
        self.fav_count_lbl.config(text=f"共 {len(favs)} 题")

    def _goto_question(self):
        sel = self.fav_lb.curselection()
        if not sel:
            return
        favs = self.favorites.get(self.selected_path, [])
        if sel[0] >= len(favs):
            return
        q_text = favs[sel[0]]
        if self.selected_path in self.manager.loaded_files and q_text in self.manager.questions:
            for gi, (q, src) in enumerate(zip(self.manager.questions, self.manager.file_sources)):
                if q == q_text and src == self.selected_path:
                    self.on_goto(gi)
                    break
            self.win.destroy()

    def _remove_selected(self):
        sel = self.fav_lb.curselection()
        if not sel:
            return
        favs = self.favorites.get(self.selected_path, [])
        if sel[0] < len(favs):
            favs.pop(sel[0])
            self._rebuild_dropdown()

    def _clear_all(self):
        if self.selected_path:
            self.favorites[self.selected_path] = []
            self._rebuild_dropdown()


class AgentWindow:
    """AI 面试助手对话窗口"""

    def __init__(self, parent, agent):
        self.agent = agent
        self.queue = queue.Queue()
        self.current_ai_start = None
        self.ai_streaming = False
        self.batch_mode_active = False
        self.stop_current_requested = False
        self.chat_use_search = tk.BooleanVar(value=True)

        self.win = tk.Toplevel(parent)
        self.win.title("AI 面试助手")
        self.win.geometry("860x700")
        self.win.minsize(760, 620)
        self.win.configure(bg=THEME["bg"])
        self.win.transient(parent)

        self.font_label = tkfont.Font(family="Microsoft YaHei", size=11, weight="bold")
        self.font_body = tkfont.Font(family="Microsoft YaHei", size=11)
        self.font_file = tkfont.Font(family="Microsoft YaHei", size=10)

        self._build_ui()
        self.win.after(60, self._poll_queue)

    def _build_ui(self):
        # 使用 grid 固定三段布局：header / chat / input，避免输入区被挤压遮挡
        self.win.grid_rowconfigure(0, weight=0)
        self.win.grid_rowconfigure(1, weight=1)
        self.win.grid_rowconfigure(2, weight=0)
        self.win.grid_columnconfigure(0, weight=1)

        header = tk.Frame(self.win, bg=THEME["surface"], height=52)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        tk.Frame(header, bg=THEME["accent2"], width=4).pack(side="left", fill="y")
        tk.Label(
            header,
            text="  🤖  AI 面试助手",
            font=self.font_label,
            bg=THEME["surface"],
            fg=THEME["accent2"],
        ).pack(side="left", padx=12, pady=12)

        chat_frame = tk.Frame(self.win, bg=THEME["bg"])
        chat_frame.grid(row=1, column=0, sticky="nsew", padx=14, pady=(10, 8))
        chat_frame.grid_rowconfigure(0, weight=1)
        chat_frame.grid_columnconfigure(0, weight=1)

        scroll = tk.Scrollbar(
            chat_frame,
            bg=THEME["surface"],
            troughcolor=THEME["surface"],
            activebackground=THEME["accent"],
            relief="flat",
            bd=0,
            width=8,
        )
        scroll.grid(row=0, column=1, sticky="ns")

        self.chat_text = tk.Text(
            chat_frame,
            font=self.font_body,
            wrap="word",
            state="disabled",
            relief="flat",
            bd=0,
            bg=THEME["surface"],
            fg=THEME["text"],
            insertbackground=THEME["accent"],
            padx=14,
            pady=12,
            spacing1=2,
            spacing3=2,
            yscrollcommand=scroll.set,
        )
        scroll.config(command=self.chat_text.yview)
        self.chat_text.grid(row=0, column=0, sticky="nsew")

        self.chat_text.tag_configure("user_prefix", foreground=THEME_AGENT["user_bubble_fg"], font=self.font_label)
        self.chat_text.tag_configure("user_content", foreground=THEME_AGENT["user_bubble_fg"])
        self.chat_text.tag_configure("ai_prefix", foreground=THEME_AGENT["ai_bubble_fg"], font=self.font_label)
        self.chat_text.tag_configure("ai_content", foreground=THEME_AGENT["ai_bubble_fg"])
        self.chat_text.tag_configure("sys", foreground=THEME_AGENT["system_fg"], font=self.font_file)
        self.chat_text.tag_configure("tool", foreground=THEME_AGENT["tool_fg"], font=self.font_file)

        input_wrap = tk.Frame(self.win, bg=THEME["surface"], height=84)
        input_wrap.grid(row=2, column=0, sticky="ew")
        input_wrap.grid_propagate(False)
        input_wrap.grid_columnconfigure(0, weight=1)

        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(
            input_wrap,
            textvariable=self.input_var,
            font=self.font_body,
            bg=THEME_AGENT["input_bg"],
            fg=THEME_AGENT["input_fg"],
            insertbackground=THEME_AGENT["input_fg"],
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=THEME["border"],
            highlightcolor=THEME["accent"],
        )
        self.input_entry.grid(row=0, column=0, sticky="ew", padx=(14, 8), pady=18, ipady=8)
        self.input_entry.bind("<Return>", lambda _: self._send_message())

        self.send_btn = SimpleButton(
            input_wrap,
            text="发送",
            command=self._send_message,
            fg=THEME_AGENT["send_fg"],
            bg=THEME_AGENT["send_bg"],
            hover_bg=THEME_AGENT["send_hover_bg"],
            font=self.font_file,
            padx=14,
            pady=8,
        )
        self.send_btn.grid(row=0, column=1, padx=4, pady=18)

        self.clear_btn = SimpleButton(
            input_wrap,
            text="清空",
            command=self._clear_history,
            fg=THEME_AGENT["clear_fg"],
            bg=THEME["surface"],
            hover_bg=THEME["surface2"],
            font=self.font_file,
            padx=14,
            pady=8,
        )
        self.clear_btn.grid(row=0, column=2, padx=4, pady=18)

        self.export_btn = SimpleButton(
            input_wrap,
            text="导出",
            command=self._export_questions,
            fg=THEME_AGENT["send_fg"],
            bg=THEME["accent2"],
            hover_bg=THEME["accent2"],
            font=self.font_file,
            padx=14,
            pady=8,
        )
        self.export_btn.grid(row=0, column=3, padx=(4, 6), pady=18)

        self.answer_file_btn = SimpleButton(
            input_wrap,
            text="读取题单并作答",
            command=self._answer_questions_from_file,
            fg=THEME_AGENT["send_fg"],
            bg=THEME["accent"],
            hover_bg=THEME["accent_hover"],
            font=self.font_file,
            padx=14,
            pady=8,
        )
        self.answer_file_btn.grid(row=0, column=4, padx=(4, 6), pady=18)

        self.stop_btn = SimpleButton(
            input_wrap,
            text="停止",
            command=self._request_stop_current,
            fg=THEME["wrong_fg"],
            bg=THEME["wrong_bg"],
            hover_bg="#4a1828",
            font=self.font_file,
            padx=14,
            pady=8,
        )
        self.stop_btn.grid(row=0, column=5, padx=(4, 10), pady=18)

        self.search_toggle = tk.Checkbutton(
            input_wrap,
            text="联网搜索",
            variable=self.chat_use_search,
            onvalue=True,
            offvalue=False,
            bg=THEME["surface"],
            fg=THEME["text_dim"],
            activebackground=THEME["surface"],
            activeforeground=THEME["text"],
            selectcolor=THEME["surface2"],
            font=self.font_file,
            padx=6,
            pady=4,
            relief="flat",
            highlightthickness=0,
        )
        self.search_toggle.grid(row=0, column=6, padx=(0, 14), pady=18)

        self._append_line("sys", "系统", "你好，我是 AI 面试助手。你可以直接提问，例如：Redis 缓存穿透怎么解决？")

    def _append_line(self, kind, prefix, content):
        if not content:
            return

        self.chat_text.configure(state="normal")
        if kind == "user":
            self.chat_text.insert("end", f"你：{content}\n\n", ("user_prefix", "user_content"))
        elif kind == "ai":
            self.chat_text.insert("end", f"AI：{content}\n\n", ("ai_prefix", "ai_content"))
        elif kind == "tool":
            self.chat_text.insert("end", f"{content}\n", ("tool",))
        else:
            self.chat_text.insert("end", f"{prefix}：{content}\n\n", ("sys",))

        self.chat_text.see("end")
        self.chat_text.configure(state="disabled")

    def _append_ai_chunk(self, text):
        if text is None:
            return
        if not isinstance(text, str):
            text = str(text)
        if not text:
            return
        self.chat_text.configure(state="normal")
        if self.current_ai_start is None:
            self.current_ai_start = self.chat_text.index("end-1c")
            self.chat_text.insert("end", "AI：", ("ai_prefix",))
        self.chat_text.insert("end", text, ("ai_content",))
        self.chat_text.see("end")
        self.chat_text.configure(state="disabled")

    def _finish_ai_stream(self):
        if self.current_ai_start is None:
            return
        self.chat_text.configure(state="normal")
        self.chat_text.insert("end", "\n\n")
        self.chat_text.configure(state="disabled")
        self.chat_text.see("end")
        self.current_ai_start = None

    def _set_sending(self, sending):
        self.ai_streaming = sending
        # 允许用户在 AI 回复过程中继续输入下一条问题，避免输入框被锁死
        self.input_entry.config(state="normal")
        self.input_entry.focus_set()

    def _request_stop_current(self):
        """请求停止当前正在生成的回答。"""
        if not self.ai_streaming:
            return
        self.stop_current_requested = True
        tip = "已请求停止当前题目，下一题将继续。" if self.batch_mode_active else "已请求停止当前回答。"
        self._append_line("sys", "系统", tip)

    def _send_message(self):
        if self.ai_streaming:
            return

        user_input = self.input_var.get().strip()
        if not user_input:
            return

        self.input_var.set("")
        self._append_line("user", "你", user_input)
        self.stop_current_requested = False
        self.batch_mode_active = False
        self._set_sending(True)

        def _worker():
            try:
                async def _run_chat():
                    chat_stream = self.agent.chat(user_input) if self.chat_use_search.get() else self.agent.chat_local(user_input)
                    async for chunk in chat_stream:
                        if self.stop_current_requested:
                            break
                        self.queue.put(("chunk", chunk))
                    self.queue.put(("done", None))

                asyncio.run(_run_chat())
            except Exception as e:
                self.queue.put(("error", str(e)))

        threading.Thread(target=_worker, daemon=True).start()

    def _poll_queue(self):
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break

            if kind == "chunk":
                if isinstance(payload, str) and payload.startswith("\n[正在调用"):
                    self._finish_ai_stream()
                    self._append_line("tool", "工具", payload.strip())
                else:
                    self._append_ai_chunk(payload)
            elif kind == "batch_question_start":
                self._finish_ai_stream()
                question = (payload or {}).get("question", "")
                idx = (payload or {}).get("idx")
                total = (payload or {}).get("total")
                if idx and total:
                    self._append_line("sys", "系统", f"正在回答第 {idx}/{total} 题")
                self._append_line("user", "你", question)
            elif kind == "batch_question_end":
                self._finish_ai_stream()
            elif kind == "done":
                self._finish_ai_stream()
                self.batch_mode_active = False
                self.stop_current_requested = False
                self._set_sending(False)
            elif kind == "error":
                self._finish_ai_stream()
                self.batch_mode_active = False
                self.stop_current_requested = False
                self._append_line("sys", "系统", f"❌ 出错了：{payload}")
                self._set_sending(False)

        if self.win.winfo_exists():
            self.win.after(60, self._poll_queue)

    def _clear_history(self):
        if self.ai_streaming:
            return
        self.agent.clear_history()
        set_text(self.chat_text, "")
        self._append_line("sys", "系统", "对话历史已清空。")

    def _normalize_question_for_asking(self, text):
        """清洗从题库文件中读取出的题目文本。"""
        q = (text or "").strip()
        q = re.sub(r"^\d+[\.、\)]\s*", "", q)
        q = re.sub(r"^[（(]?\d+[）)]\s*", "", q)
        return q.strip()

    def _answer_questions_from_file(self):
        """读取题目文件并让模型逐题流式作答。"""
        if self.ai_streaming:
            return

        file_path = filedialog.askopenfilename(
            title="选择题目文件",
            filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")],
        )
        if not file_path:
            return

        questions, _ = parse_markdown(file_path)
        if not questions:
            self._append_line("sys", "系统", "未从该文件解析到题目，请检查文件格式。")
            return

        normalized_questions = []
        seen = set()
        for q in questions:
            nq = self._normalize_question_for_asking(q)
            if nq and nq not in seen:
                seen.add(nq)
                normalized_questions.append(nq)

        if not normalized_questions:
            self._append_line("sys", "系统", "文件中没有可用题目。")
            return

        self._append_line("sys", "系统", f"已读取 {len(normalized_questions)} 道题，开始逐题流式作答……")
        self.stop_current_requested = False
        self.batch_mode_active = True
        self._set_sending(True)

        def _worker():
            try:
                async def _run_batch():
                    total = len(normalized_questions)
                    for idx, q in enumerate(normalized_questions, start=1):
                        self.queue.put(("batch_question_start", {"idx": idx, "total": total, "question": q}))
                        async for chunk in self.agent.chat_local(q):
                            if self.stop_current_requested:
                                break
                            self.queue.put(("chunk", chunk))
                        self.queue.put(("batch_question_end", None))
                        self.stop_current_requested = False
                    self.queue.put(("done", None))

                asyncio.run(_run_batch())
            except Exception as e:
                self.queue.put(("error", str(e)))

        threading.Thread(target=_worker, daemon=True).start()

    def _looks_like_interview_question(self, text):
        """判断文本是否像“高频面试题”题干。"""
        s = (text or "").strip()
        if not s:
            return False
        if "？" in s or "?" in s:
            return True

        keywords = [
            "什么", "如何", "为什么", "区别", "原理", "机制", "流程", "场景", "优化", "设计", "问题", "怎么",
        ]
        return any(k in s for k in keywords)

    def _clean_candidate_question(self, text):
        """清洗候选题目文本。"""
        q = (text or "").strip()
        q = re.sub(r"^\*\*(.+)\*\*$", r"\1", q)
        q = re.sub(r"^`(.+)`$", r"\1", q)
        q = re.sub(r"\s+", " ", q)
        q = q.strip("-•* ")
        return q

    def _collect_qa_pairs_from_history(self):
        """从 AI 历史回复中提取“面试题 -> 对应答案”。"""
        history = self.agent.get_history()
        qa_pairs = []
        seen = set()

        for item in history:
            role = item.get("role")
            content = (item.get("content") or "").strip()
            if role != "ai" or not content:
                continue

            extracted = self._split_answer_to_questions(content)
            if extracted:
                for title, section_answer in extracted:
                    q = self._clean_candidate_question(title)
                    if not q or q in seen:
                        continue
                    seen.add(q)
                    qa_pairs.append({
                        "question": q,
                        "answer": section_answer or "（暂无答案）",
                    })
                continue

            # 兜底：从普通编号/列表行中抽取题目（常见于“高频问题清单”）
            for line in content.split("\n"):
                raw = line.strip()
                if not raw:
                    continue

                m = re.match(r"^\s*(?:[-*]\s*)?(?:\d{1,3}[\.、\)]\s*|[（(]?\d+[）)]\s*)(.+)$", raw)
                if m:
                    candidate = self._clean_candidate_question(m.group(1))
                    if candidate and self._looks_like_interview_question(candidate) and candidate not in seen:
                        seen.add(candidate)
                        qa_pairs.append({
                            "question": candidate,
                            "answer": "（暂无答案）",
                        })

        return qa_pairs

    def _split_answer_to_questions(self, answer_text):
        """将 AI 回答中“多题结构”拆分成多道题。"""
        lines = (answer_text or "").split("\n")
        heading_pattern = re.compile(
            r"^\s*(?:#{2,4}\s*)?(?:\*\*)?(\d{1,3})[\.、\)]\s*(.+?)(?:\*\*)?\s*$"
        )

        sections = []
        current_title = None
        current_lines = []

        for line in lines:
            m = heading_pattern.match(line)
            if m:
                title = self._clean_candidate_question(m.group(2))
                if title and self._looks_like_interview_question(title):
                    if current_title is not None:
                        sections.append((current_title, "\n".join(current_lines).strip()))
                    current_title = title
                    current_lines = []
                    continue

            if current_title is not None:
                current_lines.append(line)

        if current_title is not None:
            sections.append((current_title, "\n".join(current_lines).strip()))

        return sections

    def _expand_selected_pairs(self, selected_pairs):
        """当前 selected_pairs 已是题目粒度，直接返回。"""
        return selected_pairs

    def _select_export_rounds(self, qa_pairs):
        """弹窗勾选要导出的面试题，返回选中的下标列表。"""
        selector = tk.Toplevel(self.win)
        selector.title("选择导出题目")
        selector.geometry("760x520")
        selector.minsize(680, 460)
        selector.configure(bg=THEME["bg"])
        selector.transient(self.win)
        selector.grab_set()

        title = tk.Label(
            selector,
            text="勾选要导出的高频面试题",
            font=self.font_label,
            bg=THEME["bg"],
            fg=THEME["accent2"],
        )
        title.pack(anchor="w", padx=16, pady=(14, 8))

        container = tk.Frame(selector, bg=THEME["surface"], highlightthickness=1, highlightbackground=THEME["border"])
        container.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        scroll = tk.Scrollbar(container, bg=THEME["surface"], troughcolor=THEME["surface"], relief="flat", bd=0, width=8)
        scroll.pack(side="right", fill="y")

        canvas = tk.Canvas(
            container,
            bg=THEME["surface"],
            highlightthickness=0,
            yscrollcommand=scroll.set,
        )
        canvas.pack(side="left", fill="both", expand=True)
        scroll.config(command=canvas.yview)

        list_frame = tk.Frame(canvas, bg=THEME["surface"])
        canvas_window = canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def _on_configure(_):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(canvas_window, width=canvas.winfo_width())

        list_frame.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", _on_configure)

        vars_list = []
        for i, pair in enumerate(qa_pairs, start=1):
            var = tk.BooleanVar(value=True)
            vars_list.append(var)
            preview = pair["question"].replace("\n", " ")
            if len(preview) > 90:
                preview = preview[:90] + "…"
            row = tk.Checkbutton(
                list_frame,
                text=f"题目{i}：{preview}",
                variable=var,
                onvalue=True,
                offvalue=False,
                bg=THEME["surface"],
                fg=THEME["text"],
                activebackground=THEME["surface2"],
                activeforeground=THEME["text"],
                selectcolor=THEME["surface2"],
                font=self.font_file,
                anchor="w",
                padx=8,
                pady=6,
            )
            row.pack(fill="x", padx=8, pady=2)

        btn_bar = tk.Frame(selector, bg=THEME["bg"])
        btn_bar.pack(fill="x", padx=16, pady=(0, 16))

        selected_indices = []
        confirmed = {"ok": False}

        def select_all():
            for v in vars_list:
                v.set(True)

        def clear_all():
            for v in vars_list:
                v.set(False)

        def confirm():
            selected_indices.extend([idx for idx, v in enumerate(vars_list) if v.get()])
            confirmed["ok"] = True
            selector.destroy()

        def cancel():
            selector.destroy()

        SimpleButton(btn_bar, text="全选", command=select_all, fg=THEME["text"], bg=THEME["surface2"], hover_bg=THEME["surface"], font=self.font_file, padx=12, pady=6).pack(side="left", padx=(0, 6))
        SimpleButton(btn_bar, text="全不选", command=clear_all, fg=THEME["text"], bg=THEME["surface2"], hover_bg=THEME["surface"], font=self.font_file, padx=12, pady=6).pack(side="left")

        SimpleButton(btn_bar, text="取消", command=cancel, fg=THEME["text_dim"], bg=THEME["surface"], hover_bg=THEME["surface2"], font=self.font_file, padx=12, pady=6).pack(side="right")
        SimpleButton(btn_bar, text="确定导出", command=confirm, fg=THEME_AGENT["send_fg"], bg=THEME_AGENT["send_bg"], hover_bg=THEME_AGENT["send_hover_bg"], font=self.font_file, padx=12, pady=6).pack(side="right", padx=(0, 6))

        selector.wait_window()
        if not confirmed["ok"]:
            return None
        return selected_indices

    def _export_questions(self):
        if self.ai_streaming:
            return

        qa_pairs = self._collect_qa_pairs_from_history()
        if not qa_pairs:
            self._append_line("sys", "系统", "未在 AI 历史回复中识别到可导出的高频面试题。")
            return

        selected = self._select_export_rounds(qa_pairs)
        if selected is None:
            return
        if not selected:
            self._append_line("sys", "系统", "请至少勾选一道面试题后再导出。")
            return

        selected_pairs = [qa_pairs[i] for i in selected]
        expanded_pairs = self._expand_selected_pairs(selected_pairs)

        questions = [pair["question"] for pair in expanded_pairs]
        answers = [pair["answer"] for pair in expanded_pairs]

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        template_candidates = [
            os.path.join(base_dir, "模板_单主题格式.md"),
            os.path.join(base_dir, "模板_多章节格式.md"),
        ]
        template_path = next((p for p in template_candidates if os.path.exists(p)), None)
        if not template_path:
            self._append_line("sys", "系统", "未找到导出模板文件（模板_单主题格式.md / 模板_多章节格式.md）。")
            return

        save_path = filedialog.asksaveasfilename(
            title="保存导出文档",
            initialfile="AI面试问答导出.md",
            defaultextension=".md",
            filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")],
        )
        if not save_path:
            return

        try:
            from core.agent import InterviewAgent

            title = os.path.splitext(os.path.basename(save_path))[0] or "AI面试问答导出"
            out_path = InterviewAgent.generate_markdown_from_template(
                template_path=template_path,
                output_path=save_path,
                questions=questions,
                answers=answers,
                title=title,
                sanitize_answer_headings=True,
            )
            self._append_line("sys", "系统", f"导出成功：{out_path}")
        except Exception as e:
            self._append_line("sys", "系统", f"导出失败：{e}")

