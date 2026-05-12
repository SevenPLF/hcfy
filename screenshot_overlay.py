"""
截图遮罩窗口模块
负责显示全屏遮罩（挖洞效果），处理区域选择，支持选取后拖拽/缩放和贴图
"""
import tkinter as tk
from typing import Optional, Callable, List
from PIL import ImageGrab
import ctypes
import threading
import time


SNAP_THRESHOLD = 8


class ScreenshotOverlay:

    def __init__(self, 
                 on_pin_callback: Callable[[int, int, int, int], None],
                 overlay_opacity: float = 0.3,
                 selection_color: str = "#2196F3",
                 selection_width: int = 3,
                 min_selection_size: int = 20):
        self.on_pin_callback = on_pin_callback
        self.overlay_opacity = overlay_opacity
        self.selection_color = selection_color
        self.selection_width = selection_width
        self.min_selection_size = min_selection_size

        self.root: Optional[tk.Tk] = None
        self.canvas: Optional[tk.Canvas] = None

        self.is_selecting: bool = False
        self.selection_start_x: int = 0
        self.selection_start_y: int = 0

        self.screen_width: int = 0
        self.screen_height: int = 0
        self._virtual_left: int = 0
        self._virtual_top: int = 0

        self._edit_mode: bool = False
        self._toolbar_win: Optional[tk.Toplevel] = None
        self._sel_border: Optional[int] = None
        self._mask_items: List[int] = []
        self._handle_items: List[int] = []
        self._sel_x: int = 0
        self._sel_y: int = 0
        self._sel_w: int = 0
        self._sel_h: int = 0
        self._tb_w: int = 0
        self._tb_h: int = 0

        self._drag_start_x: int = 0
        self._drag_start_y: int = 0
        self._resize_handle: Optional[str] = None

        self._tool_buttons: dict = {}
        self._mask_wins: List[tk.Toplevel] = []
        self._last_mask_geometries: List[str] = []

        self._size_win: Optional[tk.Toplevel] = None
        self._size_label: Optional[tk.Label] = None
        self._last_size_geom: str = ''
        self._last_toolbar_geom: str = ''
        self._last_coord_has_cursor: bool = False
        self._snap_lines: List[int] = []
        self._hint_win: Optional[tk.Toplevel] = None

        self._ROOT_ALPHA_EDIT = 0.02

    def show(self):
        try:
            self.root = tk.Tk()
            self.root.title("Screenshot Selection")
            self.root.overrideredirect(True)

            user32 = ctypes.windll.user32
            SM_XVIRTUALSCREEN = 76
            SM_YVIRTUALSCREEN = 77
            SM_CXVIRTUALSCREEN = 78
            SM_CYVIRTUALSCREEN = 79
            self._virtual_left = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
            self._virtual_top = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
            self.screen_width = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
            self.screen_height = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)

            self.root.geometry(f"{self.screen_width}x{self.screen_height}+{self._virtual_left}+{self._virtual_top}")
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", self.overlay_opacity)

            self.canvas = tk.Canvas(
                self.root,
                width=self.screen_width,
                height=self.screen_height,
                bg='black',
                highlightthickness=0,
                cursor="crosshair"
            )
            self.canvas.pack(fill=tk.BOTH, expand=True)

            self._bind_events()
            self._start_esc_listener()

            self.root.mainloop()

        except Exception as e:
            print("Error showing screenshot overlay: %s" % str(e))
            self._cleanup()

    def hide(self):
        self._cleanup()

    def _bind_events(self):
        if not self.canvas or not self.root:
            return
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)
        self.root.bind("<Escape>", self._on_escape)

    def _on_mouse_press(self, event):
        if self._edit_mode:
            return
        self.is_selecting = True
        self.selection_start_x = event.x
        self.selection_start_y = event.y
        self._clear_mask()

    def _on_mouse_drag(self, event):
        if self._edit_mode:
            return
        if not self.is_selecting or not self.canvas:
            return
        x1 = min(self.selection_start_x, event.x)
        y1 = min(self.selection_start_y, event.y)
        x2 = max(self.selection_start_x, event.x)
        y2 = max(self.selection_start_y, event.y)
        self._clear_mask()
        self._draw_selection_rect(x1, y1, x2 - x1, y2 - y1)
        self._sel_x, self._sel_y, self._sel_w, self._sel_h = x1, y1, x2 - x1, y2 - y1
        abs_x = event.x + self._virtual_left
        abs_y = event.y + self._virtual_top
        self._update_size_indicator(cursor_pos=(abs_x, abs_y))

    def _on_mouse_release(self, event):
        if self._edit_mode:
            return
        if not self.is_selecting:
            return
        self.is_selecting = False

        x1 = min(self.selection_start_x, event.x)
        y1 = min(self.selection_start_y, event.y)
        x2 = max(self.selection_start_x, event.x)
        y2 = max(self.selection_start_y, event.y)

        width = x2 - x1
        height = y2 - y1

        self._clear_mask()
        self._clear_border()

        if width >= self.min_selection_size and height >= self.min_selection_size:
            self._enter_edit_mode(x1, y1, width, height)
        else:
            self._destroy_size_indicator()
            self._cleanup()

    def _draw_selection_rect(self, x: int, y: int, w: int, h: int):
        if not self.canvas:
            return
        bw = self.selection_width
        sw, sh = self.screen_width, self.screen_height
        items = []
        items.append(self.canvas.create_rectangle(
            x - bw, y - bw, x + w + bw, y + h + bw,
            outline=self.selection_color, width=bw + 1
        ))
        items.append(self.canvas.create_rectangle(
            x, y, x + w, y + h,
            outline='white', width=1
        ))
        items.append(self.canvas.create_rectangle(0, 0, sw, y - bw, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(0, y + h + bw, sw, sh, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(0, y - bw, x - bw, y + h + bw, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(x + w + bw, y - bw, sw, y + h + bw, fill='#000000', outline=''))
        self._mask_items = items

    def _enter_edit_mode(self, x: int, y: int, w: int, h: int):
        self._edit_mode = True
        self._sel_x = x
        self._sel_y = y
        self._sel_w = w
        self._sel_h = h

        self.root.attributes("-alpha", self._ROOT_ALPHA_EDIT)
        self._create_mask_windows()

        self.canvas.unbind("<ButtonPress-1>")
        self.canvas.unbind("<B1-Motion>")
        self.canvas.unbind("<ButtonRelease-1>")
        self.canvas.bind("<ButtonPress-1>", self._on_edit_press)
        self.canvas.bind("<B1-Motion>", self._on_edit_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_edit_release)

        self._redraw_all()
        self._create_toolbar()
        self._create_hint()

        self.root.bind("<Return>", self._on_enter_pin)
        self._bind_edit_keyboard()
        self.canvas.config(cursor="arrow")
        self.canvas.bind("<Motion>", self._on_edit_motion)

    def _on_enter_pin(self, event=None):
        self.root.unbind("<Return>")
        self._on_pin()

    def _bind_edit_keyboard(self):
        self.root.bind("<Left>", lambda e: self._on_key_arrow(-1, 0, False, ''))
        self.root.bind("<Right>", lambda e: self._on_key_arrow(1, 0, False, ''))
        self.root.bind("<Up>", lambda e: self._on_key_arrow(0, -1, False, ''))
        self.root.bind("<Down>", lambda e: self._on_key_arrow(0, 1, False, ''))
        self.root.bind("<Shift-Left>", lambda e: self._on_key_arrow(-1, 0, True, 'w'))
        self.root.bind("<Shift-Right>", lambda e: self._on_key_arrow(1, 0, True, 'e'))
        self.root.bind("<Shift-Up>", lambda e: self._on_key_arrow(0, -1, True, 'n'))
        self.root.bind("<Shift-Down>", lambda e: self._on_key_arrow(0, 1, True, 's'))
        self.root.bind("<Control-Left>", lambda e: self._on_key_arrow(-10, 0, False, ''))
        self.root.bind("<Control-Right>", lambda e: self._on_key_arrow(10, 0, False, ''))
        self.root.bind("<Control-Up>", lambda e: self._on_key_arrow(0, -10, False, ''))
        self.root.bind("<Control-Down>", lambda e: self._on_key_arrow(0, 10, False, ''))
        self.root.bind("<Control-Shift-Left>", lambda e: self._on_key_arrow(-10, 0, True, 'w'))
        self.root.bind("<Control-Shift-Right>", lambda e: self._on_key_arrow(10, 0, True, 'e'))
        self.root.bind("<Control-Shift-Up>", lambda e: self._on_key_arrow(0, -10, True, 'n'))
        self.root.bind("<Control-Shift-Down>", lambda e: self._on_key_arrow(0, 10, True, 's'))

    def _unbind_edit_keyboard(self):
        for seq in ['<Left>', '<Right>', '<Up>', '<Down>',
                     '<Shift-Left>', '<Shift-Right>', '<Shift-Up>', '<Shift-Down>',
                     '<Control-Left>', '<Control-Right>', '<Control-Up>', '<Control-Down>',
                     '<Control-Shift-Left>', '<Control-Shift-Right>',
                     '<Control-Shift-Up>', '<Control-Shift-Down>']:
            try:
                self.root.unbind(seq)
            except:
                pass

    def _on_key_arrow(self, dx, dy, is_resize, handle):
        if not self._edit_mode or not self.canvas:
            return
        if is_resize:
            self._do_resize(handle, dx, dy)
        else:
            self._do_drag(dx, dy)

    def _on_edit_motion(self, event):
        if not self._edit_mode or not self.canvas:
            return
        x, y = event.x, event.y
        sx, sy, sw, sh = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        hs = 12

        near_items = self.canvas.find_overlapping(x - hs, y - hs, x + hs, y + hs)
        for item in near_items:
            tags = self.canvas.gettags(item)
            if any(tag.startswith('handle_') for tag in tags):
                return

        if (sx - bw <= x <= sx + sw + bw and sy - bw <= y <= sy + sh + bw):
            if (x < sx or x > sx + sw or y < sy or y > sy + sh):
                edge_cursors = {
                    (True, False): 'sb_h_double_arrow',
                    (False, True): 'sb_v_double_arrow',
                    (True, True): 'sizing',
                }
                on_left_right = (x < sx or x > sx + sw)
                on_top_bottom = (y < sy or y > sy + sh)
                self.canvas.config(cursor=edge_cursors.get((on_left_right, on_top_bottom), 'arrow'))
            else:
                self.canvas.config(cursor="fleur")
        else:
            self.canvas.config(cursor="arrow")

    def _draw_mask(self, x: int, y: int, w: int, h: int):
        if not self.canvas:
            return
        sw = self.screen_width
        sh = self.screen_height
        bw = self.selection_width
        items = []
        items.append(self.canvas.create_rectangle(0, 0, sw, y - bw, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(0, y + h + bw, sw, sh, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(0, y - bw, x - bw, y + h + bw, fill='#000000', outline=''))
        items.append(self.canvas.create_rectangle(x + w + bw, y - bw, sw, y + h + bw, fill='#000000', outline=''))
        self._mask_items = items

    def _clear_mask(self):
        for item in self._mask_items:
            try:
                self.canvas.delete(item)
            except:
                pass
        self._mask_items.clear()

    def _draw_border(self, x: int, y: int, w: int, h: int):
        if not self.canvas:
            return
        self._clear_border()
        bw = self.selection_width
        self._sel_border = self.canvas.create_rectangle(
            x - bw, y - bw, x + w + bw, y + h + bw,
            outline=self.selection_color,
            width=bw + 1
        )

    def _clear_border(self):
        if self.canvas and self._sel_border:
            try:
                self.canvas.delete(self._sel_border)
            except:
                pass
            self._sel_border = None

    def _draw_handles(self, x: int, y: int, w: int, h: int):
        if not self.canvas:
            return
        self._clear_handles()
        bw = self.selection_width
        hs = 12
        positions = [
            (x - bw, y - bw, 'nw'), (x + w // 2, y - bw, 'n'), (x + w + bw, y - bw, 'ne'),
            (x - bw, y + h // 2, 'w'), (x + w + bw, y + h // 2, 'e'),
            (x - bw, y + h + bw, 'sw'), (x + w // 2, y + h + bw, 's'), (x + w + bw, y + h + bw, 'se')
        ]
        for hx, hy, pos in positions:
            r = self.canvas.create_rectangle(
                hx - hs // 2, hy - hs // 2, hx + hs // 2, hy + hs // 2,
                fill='white', outline=self.selection_color, width=2,
                tags=(f'handle_{pos}',)
            )
            self.canvas.tag_bind(r, '<Enter>', lambda e, p=pos, h=r: [
                self.canvas.config(cursor={'nw': 'sizing', 'n': 'sb_v_double_arrow', 'ne': 'sizing',
                                          'w': 'sb_h_double_arrow', 'e': 'sb_h_double_arrow',
                                          'sw': 'sizing', 's': 'sb_v_double_arrow', 'se': 'sizing'}.get(p, 'arrow')),
                self.canvas.itemconfig(h, fill='#BBDEFB')
            ])
            self.canvas.tag_bind(r, '<Leave>', lambda e, h=r: [
                self.canvas.config(cursor='arrow'),
                self.canvas.itemconfig(h, fill='white')
            ])
            self._handle_items.append(r)

    def _clear_handles(self):
        for hdl in self._handle_items:
            try:
                self.canvas.delete(hdl)
            except:
                pass
        self._handle_items.clear()

    def _redraw_all(self):
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        self._clear_mask()
        self._clear_border()
        self._clear_handles()
        self._draw_mask(x, y, w, h)
        self._draw_border(x, y, w, h)
        self._draw_handles(x, y, w, h)
        self._update_mask_windows()
        if self._toolbar_win:
            self._toolbar_win.lift()
        self._sync_toolbar()
        self._update_size_indicator()

    def _create_mask_windows(self):
        self._last_mask_geometries = ['' for _ in range(4)]
        for _ in range(4):
            win = tk.Toplevel(self.root)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.attributes("-alpha", self.overlay_opacity)
            win.configure(bg='#000000')
            win.bind("<ButtonPress-1>", self._on_mask_press)
            win.bind("<B1-Motion>", self._on_mask_drag)
            win.bind("<ButtonRelease-1>", self._on_mask_release)
            win.bind("<Motion>", self._on_mask_motion)
            self._mask_wins.append(win)
        self._update_mask_windows()

    def _update_mask_windows(self):
        if not self._mask_wins:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        sw, sh = self.screen_width, self.screen_height
        positions = [
            (0, 0, sw, max(0, y - bw)),
            (0, min(sh, y + h + bw), sw, sh),
            (0, max(0, y - bw), max(0, x - bw), min(sh, y + h + bw)),
            (min(sw, x + w + bw), max(0, y - bw), sw, min(sh, y + h + bw))
        ]
        for i, (x1, y1, x2, y2) in enumerate(positions):
            win = self._mask_wins[i]
            gw = max(0, x2 - x1)
            gh = max(0, y2 - y1)
            if gw <= 0 or gh <= 0:
                geom = "1x1+-9999+-9999"
            else:
                geom = f"{gw}x{gh}+{x1}+{y1}"
            if geom != self._last_mask_geometries[i]:
                self._last_mask_geometries[i] = geom
                win.geometry(geom)

    def _destroy_mask_windows(self):
        for win in self._mask_wins:
            try:
                win.destroy()
            except:
                pass
        self._mask_wins.clear()

    def _on_mask_press(self, event):
        if self._edit_mode:
            fake = type('Event', (), {
                'x': event.x_root - self._virtual_left,
                'y': event.y_root - self._virtual_top,
                'x_root': event.x_root, 'y_root': event.y_root
            })()
            self._on_edit_press(fake)

    def _on_mask_drag(self, event):
        if self._edit_mode:
            fake = type('Event', (), {
                'x': event.x_root - self._virtual_left,
                'y': event.y_root - self._virtual_top,
                'x_root': event.x_root, 'y_root': event.y_root
            })()
            self._on_edit_drag(fake)

    def _on_mask_release(self, event):
        if self._edit_mode:
            self._on_edit_release(event)

    def _on_mask_motion(self, event):
        if self._edit_mode:
            fake = type('Event', (), {
                'x': event.x_root - self._virtual_left,
                'y': event.y_root - self._virtual_top,
                'x_root': event.x_root, 'y_root': event.y_root
            })()
            self._on_edit_motion(fake)

    def _update_size_indicator(self, cursor_pos=None):
        if not self.canvas:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        if w <= 0 or h <= 0:
            self._destroy_size_indicator()
            return
        if cursor_pos:
            cx, cy = cursor_pos
            text = f"{cx},{cy}  |  {w} × {h}"
        else:
            text = f"{w} × {h}"
        if not self._size_win:
            self._size_win = tk.Toplevel(self.root)
            self._size_win.overrideredirect(True)
            self._size_win.attributes("-topmost", True)
            self._size_win.attributes("-alpha", 1.0)
            self._size_label = tk.Label(
                self._size_win, text=text,
                font=('Consolas', 12), fg='white', bg='#333333',
                relief=tk.FLAT, bd=2, padx=6, pady=2
            )
            self._size_label.pack()
        else:
            self._size_label.config(text=text)
        self._size_win.update_idletasks()
        sw, sh = self.screen_width, self.screen_height
        win_w = self._size_win.winfo_reqwidth()
        win_h = self._size_win.winfo_reqheight()
        if cursor_pos:
            px = cursor_pos[0] + 12 - self._virtual_left
            py = cursor_pos[1] + 12 - self._virtual_top
            if px + win_w > sw:
                px = cursor_pos[0] - win_w - 4 - self._virtual_left
            if py + win_h > sh:
                py = cursor_pos[1] - win_h - 4 - self._virtual_top
        else:
            cx = x + w // 2
            ty = y + h + self.selection_width + 4
            px = max(4, min(cx - win_w // 2, sw - win_w - 4))
            py = max(4, min(ty, sh - win_h - 4))
        px = max(0, min(px, sw - win_w))
        py = max(0, min(py, sh - win_h))
        geom = f"+{px + self._virtual_left}+{py + self._virtual_top}"
        if geom != self._last_size_geom:
            self._last_size_geom = geom
            self._size_win.geometry(geom)
            self._size_win.lift()

    def _destroy_size_indicator(self):
        if self._size_win:
            try:
                self._size_win.destroy()
            except:
                pass
            self._size_win = None
            self._size_label = None
            self._last_size_geom = ''

    def _create_toolbar(self):
        self._toolbar_win = tk.Toplevel(self.root)
        self._toolbar_win.overrideredirect(True)
        self._toolbar_win.attributes("-topmost", True)
        self._toolbar_win.lift()
        self._toolbar_win.configure(bg='#2c2c2c')

        frame = tk.Frame(self._toolbar_win, bg='#2c2c2c')
        frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        self._tool_buttons = {}
        tools = [
            ('\u2194', 'drag', '拖拽移动'),
            ('\u2728', 'pin', '贴图'),
            ('\u2715', 'close', '关闭'),
        ]
        for text, tool, tip in tools:
            cmd = lambda t=tool: self._on_toolbar_action(t)
            btn = tk.Button(
                frame, text=text, width=4,
                font=('Segoe UI', 11),
                relief='flat', bg='#2c2c2c', fg='#cccccc',
                command=cmd,
                activebackground='#444444'
            )
            btn.pack(side=tk.LEFT, padx=2)
            self._tool_buttons[tool] = btn
            self._bind_tooltip(btn, tip)

        self._toolbar_win.update_idletasks()
        self._tb_w = frame.winfo_reqwidth() + 8
        self._tb_h = frame.winfo_reqheight() + 8
        self._set_active_tool('drag')
        self._sync_toolbar()

    def _sync_toolbar(self):
        if not self._toolbar_win:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        tx = x + w - self._tb_w + bw
        ty = y + h + bw + 8
        tw, th = self._tb_w, self._tb_h
        sw, sh = self.screen_width, self.screen_height
        if tx + tw > sw:
            tx = max(0, x + bw)
        if ty + th > sh:
            ty = max(0, y - th - bw - 8)
        if tx < 0:
            tx = x + w - tw + bw
        if ty < 0:
            ty = y + h + bw + 8
        tx = max(0, min(tx, sw - tw))
        ty = max(0, min(ty, sh - th))
        geom = f"{tw}x{th}+{tx + self._virtual_left}+{ty + self._virtual_top}"
        if geom != self._last_toolbar_geom:
            self._last_toolbar_geom = geom
            self._toolbar_win.geometry(geom)

    def _bind_tooltip(self, widget, text: str):
        tip_win = None
        def show_tip(event):
            nonlocal tip_win
            if tip_win:
                return
            tip_win = tk.Toplevel(self._toolbar_win)
            tip_win.overrideredirect(True)
            tip_win.attributes("-topmost", True)
            tip_win.configure(bg='#333')
            lbl = tk.Label(tip_win, text=text, bg='#333', fg='white',
                           font=('Segoe UI', 9), padx=6, pady=2)
            lbl.pack()
            x = event.widget.winfo_rootx() + 10
            y = event.widget.winfo_rooty() - 28
            tip_win.geometry(f"+{x}+{y}")
        def hide_tip(event):
            nonlocal tip_win
            if tip_win:
                try: tip_win.destroy()
                except: pass
                tip_win = None
        widget.bind("<Enter>", show_tip)
        widget.bind("<Leave>", hide_tip)

    def _create_hint(self):
        if self._hint_win:
            return
        self._hint_win = tk.Toplevel(self.root)
        self._hint_win.overrideredirect(True)
        self._hint_win.attributes("-topmost", True)
        self._hint_win.attributes("-alpha", 0.9)
        self._hint_win.configure(bg='#222222')
        lines = [
            "↑ ↓ ← →    移动选区 (1px)",
            "Ctrl + ↑ ↓ ← →    移动选区 (10px)",
            "Shift + ↑ ↓ ← →    缩放选区 (1px)",
            "Ctrl+Shift + ↑ ↓ ← →    缩放选区 (10px)",
            "Enter    贴图",
            "Esc    退出",
        ]
        frame = tk.Frame(self._hint_win, bg='#222222')
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        for line in lines:
            tk.Label(
                frame, text=line, fg='#cccccc', bg='#222222',
                font=('Consolas', 10), anchor=tk.W, justify=tk.LEFT
            ).pack(fill=tk.X, padx=2, pady=1)
        self._hint_win.update_idletasks()
        sw, sh = self.screen_width, self.screen_height
        hw = self._hint_win.winfo_reqwidth()
        hh = self._hint_win.winfo_reqheight()
        px = 12
        py = sh - hh - 12
        self._hint_win.geometry(f"+{px + self._virtual_left}+{py + self._virtual_top}")

    def _destroy_hint(self):
        if self._hint_win:
            try:
                self._hint_win.destroy()
            except:
                pass
            self._hint_win = None

    def _set_active_tool(self, tool: str):
        for t, btn in self._tool_buttons.items():
            if t == tool:
                btn.configure(bg='#0d47a1', fg='white')
            else:
                btn.configure(bg='#2c2c2c', fg='#cccccc')

    def _on_edit_press(self, event):
        x, y = event.x, event.y
        bw = self.selection_width

        hs = 12
        near_items = self.canvas.find_overlapping(x - hs, y - hs, x + hs, y + hs)
        for item in near_items:
            tags = self.canvas.gettags(item)
            for tag in tags:
                if tag.startswith('handle_'):
                    self._resize_handle = tag.replace('handle_', '')
                    self._drag_start_x = event.x_root
                    self._drag_start_y = event.y_root
                    return

        if (self._sel_x - bw <= x <= self._sel_x + self._sel_w + bw and
            self._sel_y - bw <= y <= self._sel_y + self._sel_h + bw):
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root

    def _on_edit_drag(self, event):
        if self._resize_handle:
            dx = event.x_root - self._drag_start_x
            dy = event.y_root - self._drag_start_y
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root
            self._do_resize(self._resize_handle, dx, dy)
            return

        if self._drag_start_x is not None:
            dx = event.x_root - self._drag_start_x
            dy = event.y_root - self._drag_start_y
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root
            self._do_drag(dx, dy)

    def _on_edit_release(self, event):
        self._resize_handle = None
        self._drag_start_x = None
        self._drag_start_y = None
        try:
            self.root.attributes("-alpha", self._ROOT_ALPHA_EDIT)
        except:
            pass
        self._redraw_all()

    def _quick_update(self):
        self._move_mask_items()
        self._move_border_item()
        self._move_handle_items()
        try:
            self.root.attributes("-alpha", self.overlay_opacity)
        except:
            pass
        if self._toolbar_win:
            self._toolbar_win.lift()
        self._sync_toolbar()
        self._update_size_indicator()
        self._clear_snap_lines()

    def _move_mask_items(self):
        if len(self._mask_items) < 4:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        sw, sh = self.screen_width, self.screen_height
        coords_list = [
            (0, 0, sw, y - bw),
            (0, y + h + bw, sw, sh),
            (0, y - bw, x - bw, y + h + bw),
            (x + w + bw, y - bw, sw, y + h + bw)
        ]
        for i, (x1, y1, x2, y2) in enumerate(coords_list):
            try:
                self.canvas.coords(self._mask_items[i], x1, y1, x2, y2)
            except:
                pass

    def _move_border_item(self):
        if not self._sel_border:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        try:
            self.canvas.coords(self._sel_border, x - bw, y - bw, x + w + bw, y + h + bw)
        except:
            pass

    def _move_handle_items(self):
        if len(self._handle_items) < 8:
            return
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        bw = self.selection_width
        hs = 12
        positions = [
            (x - bw, y - bw), (x + w // 2, y - bw), (x + w + bw, y - bw),
            (x - bw, y + h // 2), (x + w + bw, y + h // 2),
            (x - bw, y + h + bw), (x + w // 2, y + h + bw), (x + w + bw, y + h + bw)
        ]
        for i, (hx, hy) in enumerate(positions):
            try:
                self.canvas.coords(
                    self._handle_items[i],
                    hx - hs // 2, hy - hs // 2, hx + hs // 2, hy + hs // 2
                )
            except:
                pass

    def _clear_snap_lines(self):
        for item in self._snap_lines:
            try:
                self.canvas.delete(item)
            except:
                pass
        self._snap_lines.clear()

    def _snap_position(self, x: int, y: int, w: int, h: int):
        sw, sh = self.screen_width, self.screen_height
        scx, scy = sw // 2, sh // 2
        cx, cy = x + w // 2, y + h // 2
        if abs(x - 0) <= SNAP_THRESHOLD:
            x = 0
        if abs(x + w - sw) <= SNAP_THRESHOLD:
            x = sw - w
        if abs(y - 0) <= SNAP_THRESHOLD:
            y = 0
        if abs(y + h - sh) <= SNAP_THRESHOLD:
            y = sh - h
        if abs(cx - scx) <= SNAP_THRESHOLD:
            x = scx - w // 2
        if abs(cy - scy) <= SNAP_THRESHOLD:
            y = scy - h // 2
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        return x, y

    def _snap_resize(self, handle: str, x: int, y: int, w: int, h: int):
        sw, sh = self.screen_width, self.screen_height
        if 'n' in handle and abs(y - 0) <= SNAP_THRESHOLD:
            h += y
            y = 0
        if 's' in handle and abs(y + h - sh) <= SNAP_THRESHOLD:
            h = sh - y
        if 'w' in handle and abs(x - 0) <= SNAP_THRESHOLD:
            w += x
            x = 0
        if 'e' in handle and abs(x + w - sw) <= SNAP_THRESHOLD:
            w = sw - x
        return x, y, w, h

    def _show_snap_guides(self, x: int, y: int, w: int, h: int):
        self._clear_snap_lines()
        if not self.canvas:
            return
        sw, sh = self.screen_width, self.screen_height
        scx, scy = sw // 2, sh // 2
        cx, cy = x + w // 2, y + h // 2
        if x == 0:
            self._snap_lines.append(
                self.canvas.create_line(0, 0, 0, sh, fill='#FFD600', width=1, dash=(4, 2))
            )
        if x + w == sw:
            self._snap_lines.append(
                self.canvas.create_line(sw, 0, sw, sh, fill='#FFD600', width=1, dash=(4, 2))
            )
        if y == 0:
            self._snap_lines.append(
                self.canvas.create_line(0, 0, sw, 0, fill='#FFD600', width=1, dash=(4, 2))
            )
        if y + h == sh:
            self._snap_lines.append(
                self.canvas.create_line(0, sh, sw, sh, fill='#FFD600', width=1, dash=(4, 2))
            )
        if cx == scx:
            self._snap_lines.append(
                self.canvas.create_line(scx, 0, scx, sh, fill='#FFD600', width=1, dash=(4, 2))
            )
        if cy == scy:
            self._snap_lines.append(
                self.canvas.create_line(0, scy, sw, scy, fill='#FFD600', width=1, dash=(4, 2))
            )

    def _do_drag(self, dx: int, dy: int):
        new_x = self._sel_x + dx
        new_y = self._sel_y + dy
        new_x = max(0, min(new_x, self.screen_width - self._sel_w))
        new_y = max(0, min(new_y, self.screen_height - self._sel_h))
        new_x, new_y = self._snap_position(new_x, new_y, self._sel_w, self._sel_h)
        self._sel_x = new_x
        self._sel_y = new_y
        self._quick_update()
        self._show_snap_guides(new_x, new_y, self._sel_w, self._sel_h)

    def _do_resize(self, handle: str, dx: int, dy: int):
        x, y, w, h = self._sel_x, self._sel_y, self._sel_w, self._sel_h
        if 'n' in handle:
            ny = y + dy
            nh = h - dy
            if nh < self.min_selection_size:
                return
            ny = max(0, ny)
            nh = h + (y - ny)
            y = ny
            h = nh
        if 's' in handle:
            nh = h + dy
            if nh < self.min_selection_size:
                return
            nh = min(nh, self.screen_height - y)
            h = nh
        if 'w' in handle:
            nx = x + dx
            nw = w - dx
            if nw < self.min_selection_size:
                return
            nx = max(0, nx)
            nw = w + (x - nx)
            x = nx
            w = nw
        if 'e' in handle:
            nw = w + dx
            if nw < self.min_selection_size:
                return
            nw = min(nw, self.screen_width - x)
            w = nw

        x, y, w, h = self._snap_resize(handle, x, y, w, h)
        self._sel_x, self._sel_y, self._sel_w, self._sel_h = x, y, w, h
        self._quick_update()
        self._show_snap_guides(x, y, w, h)

    def _on_toolbar_action(self, tool: str):
        if tool == 'pin':
            self._on_pin()
        elif tool == 'close':
            self._cleanup()
        elif tool == 'drag':
            self._set_active_tool(tool)

    def _on_pin(self):
        try:
            self._cleanup_editor()
            if self.canvas:
                self.canvas.delete("all")
            for win in self._mask_wins:
                try:
                    win.withdraw()
                except:
                    pass
            if self.root:
                self.root.withdraw()
                self.root.update_idletasks()
            if self.on_pin_callback:
                callback = self.on_pin_callback
                self.on_pin_callback = None
                callback(self._sel_x, self._sel_y, self._sel_w, self._sel_h)
            self._cleanup()
        except Exception as e:
            print(f"贴图失败：{e}")
            self._cleanup()

    def _on_escape(self, event=None):
        self._cleanup()

    def _start_esc_listener(self):
        def esc_listener():
            vk_escape = 0x1B
            while self.root:
                try:
                    if ctypes.windll.user32.GetAsyncKeyState(vk_escape) & 0x8000 != 0:
                        if self.root:
                            self.root.after(0, self._on_escape)
                        break
                    time.sleep(0.01)
                except:
                    break
        esc_thread = threading.Thread(target=esc_listener, daemon=True)
        esc_thread.start()

    def _cleanup_editor(self):
        self._clear_mask()
        self._clear_border()
        self._clear_handles()
        self._clear_snap_lines()
        self._destroy_hint()
        self._unbind_edit_keyboard()
        if self.canvas:
            try: self.canvas.unbind("<Motion>")
            except: pass
        if self._toolbar_win:
            try: self._toolbar_win.destroy()
            except: pass
            self._toolbar_win = None
            self._last_toolbar_geom = ''

    def _cleanup(self):
        self._destroy_mask_windows()
        self._destroy_size_indicator()
        self._cleanup_editor()
        if self.root:
            try: self.root.destroy()
            except: pass
            self.root = None
        self.canvas = None
