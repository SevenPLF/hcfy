"""
历史记录 GUI 界面模块
负责显示和管理翻译历史记录的用户界面
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Optional, Callable, List
import json
import time
from datetime import datetime

from history import HistoryManager, HistoryRecord


class HistoryWindow:
    """历史记录窗口类"""
    
    def __init__(self, parent, history_manager: HistoryManager):
        """
        初始化历史记录窗口
        
        Args:
            parent: 父窗口（FloatingWindow 实例）
            history_manager: 历史管理器实例
        """
        self.parent = parent
        self.history_manager = history_manager
        self.current_page = 1
        self.page_size = 50
        self.total_records = 0
        self.selected_items = []  # 选中的记录 ID
        
        # 创建窗口
        self.window = tk.Toplevel(parent.root)
        self.window.title("翻译历史")
        self.window.geometry("900x650")
        self.window.resizable(True, True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg="#f5f5f5")
        
        # 初始化
        self._create_main_layout()
        self._load_records()
        
        # 绑定关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _create_main_layout(self):
        """创建主布局"""
        # 顶部工具栏
        self._create_toolbar()
        
        # 主内容区（表格）
        self._create_content_area()
        
        # 底部状态栏和分页
        self._create_bottom_bar()
    
    def _create_toolbar(self):
        """创建顶部工具栏"""
        toolbar = tk.Frame(self.window, bg="#e0e0e0", height=60)
        toolbar.pack(fill=tk.X, padx=10, pady=(10, 0))
        toolbar.pack_propagate(False)
        
        # 标题
        title_label = tk.Label(
            toolbar,
            text="翻译历史",
            font=("Microsoft YaHei", 16, "bold"),
            bg="#e0e0e0", fg="#333333"
        )
        title_label.pack(side=tk.LEFT, padx=20)
        
        # 右侧操作按钮组
        btn_frame = tk.Frame(toolbar, bg="#e0e0e0")
        btn_frame.pack(side=tk.RIGHT, padx=20)
        
        # 按钮配置
        buttons = [
            ("刷新", self._refresh_records, "#2196f3"),
            ("导出 JSON", self._export_to_json, "#4caf50"),
            ("清空历史", self._clear_history, "#ff9800"),
            ("关闭", self._on_close, "#f44336")
        ]
        
        for text, command, bg_color in buttons:
            btn = tk.Button(
                btn_frame,
                text=text,
                command=command,
                bg=bg_color, fg="white",
                font=("Microsoft YaHei", 10),
                width=10, height=1, relief="flat",
                activebackground=self._darker_color(bg_color)
            )
            btn.pack(side=tk.LEFT, padx=5)
    
    def _create_content_area(self):
        """创建内容区域（表格）"""
        # 搜索框
        search_frame = tk.Frame(self.window, bg="#f5f5f5")
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        search_label = tk.Label(
            search_frame,
            text="搜索:",
            font=("Microsoft YaHei", 10),
            bg="#f5f5f5"
        )
        search_label.pack(side=tk.LEFT, padx=(10, 5))
        
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search_frame,
            textvariable=self.search_var,
            width=40,
            font=("Microsoft YaHei", 10),
            relief="solid",
            borderwidth=1
        )
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<Return>", lambda e: self._search_records())
        
        search_btn = tk.Button(
            search_frame,
            text="搜索",
            command=self._search_records,
            bg="#2196f3", fg="white",
            font=("Microsoft YaHei", 10),
            width=8, height=1, relief="flat"
        )
        search_btn.pack(side=tk.LEFT, padx=5)
        
        clear_search_btn = tk.Button(
            search_frame,
            text="清除",
            command=self._clear_search,
            bg="#9e9e9e", fg="white",
            font=("Microsoft YaHei", 10),
            width=8, height=1, relief="flat"
        )
        clear_search_btn.pack(side=tk.LEFT, padx=5)
        
        # 显示全部/收藏切换
        filter_frame = tk.Frame(search_frame, bg="#f5f5f5")
        filter_frame.pack(side=tk.LEFT, padx=(30, 0))
        
        self.show_favorites_var = tk.BooleanVar(value=False)
        favorites_check = tk.Checkbutton(
            filter_frame,
            text="仅显示收藏",
            variable=self.show_favorites_var,
            command=self._load_records,
            font=("Microsoft YaHei", 10),
            bg="#f5f5f5"
        )
        favorites_check.pack(side=tk.LEFT)
        
        # 表格容器
        table_frame = tk.Frame(self.window, bg="white", relief="solid", borderwidth=1)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 创建 Treeview（表格）
        columns = ("id", "source", "target", "langs", "time", "mode", "favorite")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="extended"
        )
        
        # 设置列标题
        self.tree.heading("id", text="ID")
        self.tree.heading("source", text="原文")
        self.tree.heading("target", text="译文")
        self.tree.heading("langs", text="语言")
        self.tree.heading("time", text="时间")
        self.tree.heading("mode", text="翻译方式")
        self.tree.heading("favorite", text="收藏")
        
        # 设置列宽
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("source", width=250, anchor="w")
        self.tree.column("target", width=250, anchor="w")
        self.tree.column("langs", width=80, anchor="center")
        self.tree.column("time", width=140, anchor="center")
        self.tree.column("mode", width=80, anchor="center")
        self.tree.column("favorite", width=60, anchor="center")
        
        # 添加滚动条
        y_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        x_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        
        # 布局
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定双击事件（查看详情）
        self.tree.bind("<Double-1>", self._on_item_double_click)
        
        # 绑定右键菜单
        self.tree.bind("<Button-3>", self._show_context_menu)
        
        # 创建右键菜单
        self._create_context_menu()
    
    def _create_context_menu(self):
        """创建右键菜单"""
        self.context_menu = tk.Menu(self.window, tearoff=0)
        self.context_menu.add_command(label="查看详情", command=self._view_detail)
        self.context_menu.add_command(label="复制原文", command=self._copy_source)
        self.context_menu.add_command(label="复制译文", command=self._copy_target)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="加入收藏", command=self._add_to_favorites)
        self.context_menu.add_command(label="取消收藏", command=self._remove_from_favorites)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="删除记录", command=self._delete_selected)
    
    def _create_bottom_bar(self):
        """创建底部状态栏和分页"""
        bottom_frame = tk.Frame(self.window, bg="#e0e0e0", height=40)
        bottom_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        bottom_frame.pack_propagate(False)
        
        # 统计信息
        self.stats_label = tk.Label(
            bottom_frame,
            text="",
            font=("Microsoft YaHei", 10),
            bg="#e0e0e0", fg="#333333"
        )
        self.stats_label.pack(side=tk.LEFT, padx=20)
        
        # 分页控制
        page_frame = tk.Frame(bottom_frame, bg="#e0e0e0")
        page_frame.pack(side=tk.RIGHT, padx=20)
        
        prev_btn = tk.Button(
            page_frame,
            text="上一页",
            command=self._prev_page,
            bg="#2196f3", fg="white",
            font=("Microsoft YaHei", 9),
            width=8, height=1, relief="flat"
        )
        prev_btn.pack(side=tk.LEFT, padx=5)
        
        self.page_label = tk.Label(
            page_frame,
            text="第 1 页",
            font=("Microsoft YaHei", 10),
            bg="#e0e0e0"
        )
        self.page_label.pack(side=tk.LEFT, padx=10)
        
        next_btn = tk.Button(
            page_frame,
            text="下一页",
            command=self._next_page,
            bg="#2196f3", fg="white",
            font=("Microsoft YaHei", 9),
            width=8, height=1, relief="flat"
        )
        next_btn.pack(side=tk.LEFT, padx=5)
    
    def _load_records(self):
        """加载记录"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 获取数据
        offset = (self.current_page - 1) * self.page_size
        
        if self.show_favorites_var.get():
            records = self.history_manager.get_favorites(limit=self.page_size, offset=offset)
        else:
            records = self.history_manager.get_all_records(limit=self.page_size, offset=offset)
        
        # 填充表格
        for record in records:
            langs = f"{record.source_lang[:2]}→{record.target_lang[:2]}" if record.source_lang and record.target_lang else "-"
            time_str = datetime.fromtimestamp(record.created_at).strftime("%Y-%m-%d %H:%M")
            favorite_str = "★" if record.is_favorite else "○"
            
            self.tree.insert("", tk.END, iid=record.id, values=(
                record.id,
                self._truncate_text(record.source_text, 50),
                self._truncate_text(record.translated_text, 50),
                langs,
                time_str,
                record.translate_mode,
                favorite_str
            ))
        
        # 更新统计信息
        self._update_stats()
    
    def _update_stats(self):
        """更新统计信息"""
        stats = self.history_manager.get_statistics()
        total = stats["favorite_count"] if self.show_favorites_var.get() else stats["total_count"]
        
        self.stats_label.config(
            text=f"共 {stats['total_count']} 条记录 | "
                 f"收藏 {stats['favorite_count']} 条 | "
                 f"当前显示 {total} 条"
        )
        
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.page_label.config(text=f"第 {self.current_page}/{total_pages} 页")
    
    def _truncate_text(self, text: str, max_length: int) -> str:
        """截断文本"""
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."
    
    def _search_records(self):
        """搜索记录"""
        keyword = self.search_var.get().strip()
        if not keyword:
            self._load_records()
            return
        
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 搜索
        records = self.history_manager.search_records(keyword, limit=100)
        
        # 填充表格
        for record in records:
            langs = f"{record.source_lang[:2]}→{record.target_lang[:2]}" if record.source_lang and record.target_lang else "-"
            time_str = datetime.fromtimestamp(record.created_at).strftime("%Y-%m-%d %H:%M")
            favorite_str = "★" if record.is_favorite else "○"
            
            self.tree.insert("", tk.END, iid=record.id, values=(
                record.id,
                self._truncate_text(record.source_text, 50),
                self._truncate_text(record.translated_text, 50),
                langs,
                time_str,
                record.translate_mode,
                favorite_str
            ))
        
        self.stats_label.config(text=f"搜索到 {len(records)} 条记录")
    
    def _clear_search(self):
        """清除搜索"""
        self.search_var.set("")
        self._load_records()
    
    def _prev_page(self):
        """上一页"""
        if self.current_page > 1:
            self.current_page -= 1
            self._load_records()
    
    def _next_page(self):
        """下一页"""
        stats = self.history_manager.get_statistics()
        total = stats["favorite_count"] if self.show_favorites_var.get() else stats["total_count"]
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        
        if self.current_page < total_pages:
            self.current_page += 1
            self._load_records()
    
    def _refresh_records(self):
        """刷新记录"""
        self._load_records()
    
    def _on_item_double_click(self, event):
        """双击查看详情"""
        self._view_detail()
    
    def _view_detail(self):
        """查看详情"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请选择一条记录")
            return
        
        item_id = int(selection[0])
        record = self.history_manager.get_record(item_id)
        
        if record:
            # 创建详情窗口
            detail_window = tk.Toplevel(self.window)
            detail_window.title(f"翻译详情 - ID: {record.id}")
            detail_window.geometry("600x400")
            detail_window.attributes("-topmost", True)
            
            # 创建内容
            main_frame = tk.Frame(detail_window, padx=20, pady=20, bg="white")
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # 原文
            tk.Label(
                main_frame, text="原文:",
                font=("Microsoft YaHei", 11, "bold"),
                bg="white", anchor=tk.W
            ).pack(fill=tk.X, pady=(0, 5))
            
            source_text = tk.Text(
                main_frame, height=6, wrap=tk.WORD,
                font=("Microsoft YaHei", 10),
                relief="solid", borderwidth=1
            )
            source_text.pack(fill=tk.X, pady=(0, 15))
            source_text.insert(tk.END, record.source_text)
            source_text.config(state=tk.DISABLED)
            
            # 译文
            tk.Label(
                main_frame, text="译文:",
                font=("Microsoft YaHei", 11, "bold"),
                bg="white", anchor=tk.W
            ).pack(fill=tk.X, pady=(0, 5))
            
            target_text = tk.Text(
                main_frame, height=6, wrap=tk.WORD,
                font=("Microsoft YaHei", 10),
                relief="solid", borderwidth=1
            )
            target_text.pack(fill=tk.X, pady=(0, 15))
            target_text.insert(tk.END, record.translated_text)
            target_text.config(state=tk.DISABLED)
            
            # 信息
            info_frame = tk.Frame(main_frame, bg="white")
            info_frame.pack(fill=tk.X)
            
            time_str = datetime.fromtimestamp(record.created_at).strftime("%Y-%m-%d %H:%M:%S")
            info_text = (
                f"翻译时间：{time_str}\n"
                f"语言方向：{record.source_lang} → {record.target_lang}\n"
                f"翻译方式：{record.translate_mode}\n"
                f"收藏状态：{'已收藏 ★' if record.is_favorite else '未收藏 ○'}"
            )
            
            tk.Label(
                info_frame, text=info_text,
                font=("Microsoft YaHei", 9),
                bg="white", justify=tk.LEFT
            ).pack(anchor=tk.W)
            
            # 按钮
            btn_frame = tk.Frame(detail_window, bg="white")
            btn_frame.pack(pady=10)
            
            tk.Button(
                btn_frame, text="关闭", command=detail_window.destroy,
                bg="#f44336", fg="white",
                font=("Microsoft YaHei", 10),
                width=10, relief="flat"
            ).pack(side=tk.RIGHT, padx=5)
    
    def _show_context_menu(self, event):
        """显示右键菜单"""
        # 选择点击的项目
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def _copy_source(self):
        """复制原文"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item_id = int(selection[0])
        record = self.history_manager.get_record(item_id)
        
        if record:
            self.window.clipboard_clear()
            self.window.clipboard_append(record.source_text)
    
    def _copy_target(self):
        """复制译文"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item_id = int(selection[0])
        record = self.history_manager.get_record(item_id)
        
        if record:
            self.window.clipboard_clear()
            self.window.clipboard_append(record.translated_text)
    
    def _add_to_favorites(self):
        """加入收藏"""
        selection = self.tree.selection()
        if not selection:
            return
        
        for item in selection:
            item_id = int(item)
            self.history_manager.update_favorite(item_id, True)
        
        self._load_records()
    
    def _remove_from_favorites(self):
        """取消收藏"""
        selection = self.tree.selection()
        if not selection:
            return
        
        for item in selection:
            item_id = int(item)
            self.history_manager.update_favorite(item_id, False)
        
        self._load_records()
    
    def _delete_selected(self):
        """删除选中的记录"""
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("提示", "请选择要删除的记录")
            return
        
        ids = [int(item) for item in selection]
        self.history_manager.delete_records(ids)
        self._load_records()
    
    def _export_to_json(self):
        """导出为 JSON"""
        file_path = filedialog.asksaveasfilename(
            title="保存历史记录",
            defaultextension=".json",
            filetypes=[("JSON 文件", "*.json"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                records = self.history_manager.export_to_json(include_favorites=True)
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(records, f, indent=2, ensure_ascii=False)
                
                messagebox.showinfo(
                    "成功",
                    f"已导出 {len(records)} 条记录到:\n{file_path}"
                )
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{str(e)}")
    
    def _clear_history(self):
        """清空历史"""
        # 设置窗口为最顶层，确保确认弹窗显示到顶端
        self.window.attributes("-topmost", True)
        
        if self.show_favorites_var.get():
            result = messagebox.askyesno(
                "确认清空",
                "确定要清空所有收藏记录吗？\n此操作不可撤销！"
            )
            
            if result:
                # 取消所有收藏
                favorites = self.history_manager.get_favorites(limit=10000)
                for fav in favorites:
                    self.history_manager.update_favorite(fav.id, False)
                # 检查窗口是否还存在
                if self.window.winfo_exists():
                    self._load_records()
        else:
            result = messagebox.askyesno(
                "确认清空",
                "确定要清空所有历史记录吗？\n（收藏记录将被保留）\n此操作不可撤销！"
            )
            
            if result:
                self.history_manager.clear_all()
                # 检查窗口是否还存在
                if self.window.winfo_exists():
                    self._load_records()
        
        # 恢复原来的 topmost 设置
        self.window.attributes("-topmost", True)
    
    def _darker_color(self, hex_color: str) -> str:
        """生成较深的颜色"""
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r, g, b = max(0, r - 30), max(0, g - 30), max(0, b - 30)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _on_close(self):
        """关闭窗口"""
        self.window.destroy()
