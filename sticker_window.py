"""
贴图窗口模块 - 截图后直接创建贴图，内嵌标注工具栏
"""
import tkinter as tk
from PIL import Image
import ctypes
import math
import io
import os
import tempfile
from typing import Optional


GLOW_PAD = 6

_TOOL_SIZE_PRESETS = {
    "arrow": {"S": 1, "M": 3, "L": 5},
    "rect": {"S": 1, "M": 2, "L": 4},
    "circle": {"S": 1, "M": 2, "L": 4},
    "text": {"S": 10, "M": 14, "L": 18},
    "brush": {"S": 2, "M": 4, "L": 8},
    "mosaic": {"S": 4, "M": 8, "L": 16},
}


class ArrowTool:
    def __init__(self, canvas, color="#F44336", width=3):
        self.canvas, self.color, self.width = canvas, color, width
        self.drawing = False
        self.sx = self.sy = self.item = None
        self.on_item_created = None
        self.size_level = "M"

    def set_size(self, value):
        self.width = value

    def reset_color(self, color):
        self.color = color

    def press(self, x, y):
        self.drawing, self.sx, self.sy, self.item = True, x, y, None

    def drag(self, x, y):
        if not self.drawing: return
        if self.item: self.canvas.delete(self.item)
        self.item = self.canvas.create_line(
            self.sx, self.sy, x, y,
            fill=self.color, width=self.width,
            arrow=tk.LAST, arrowshape=(15, 18, 8),
            capstyle=tk.ROUND
        )

    def release(self, x, y):
        if self.drawing and self.item and self.on_item_created:
            self.on_item_created(self.item)
        self.drawing = False


class RectTool:
    def __init__(self, canvas, color="#2196F3", width=2):
        self.canvas, self.color, self.width = canvas, color, width
        self.drawing = False
        self.sx = self.sy = self.item = None
        self.on_item_created = None
        self.size_level = "M"

    def set_size(self, value):
        self.width = value

    def reset_color(self, color):
        self.color = color

    def press(self, x, y):
        self.drawing, self.sx, self.sy, self.item = True, x, y, None

    def drag(self, x, y):
        if not self.drawing: return
        if self.item: self.canvas.delete(self.item)
        self.item = self.canvas.create_rectangle(
            min(self.sx,x), min(self.sy,y),
            max(self.sx,x), max(self.sy,y),
            outline=self.color, width=self.width
        )

    def release(self, x, y):
        if self.drawing and self.item and self.on_item_created:
            self.on_item_created(self.item)
        self.drawing = False


class CircleTool:
    def __init__(self, canvas, color="#FF9800", width=2):
        self.canvas, self.color, self.width = canvas, color, width
        self.drawing = False
        self.sx = self.sy = self.item = None
        self.on_item_created = None
        self.size_level = "M"

    def set_size(self, value):
        self.width = value

    def reset_color(self, color):
        self.color = color

    def press(self, x, y):
        self.drawing, self.sx, self.sy, self.item = True, x, y, None

    def drag(self, x, y):
        if not self.drawing: return
        if self.item: self.canvas.delete(self.item)
        self.item = self.canvas.create_oval(
            min(self.sx,x), min(self.sy,y),
            max(self.sx,x), max(self.sy,y),
            outline=self.color, width=self.width
        )

    def release(self, x, y):
        if self.drawing and self.item and self.on_item_created:
            self.on_item_created(self.item)
        self.drawing = False


class TextTool:
    def __init__(self, canvas, color="#000000"):
        self.canvas = canvas
        self.color = color
        self.font_size = 14
        self.on_item_created = None
        self._lines = []
        self._cursor_item = None
        self._text_items = []
        self._cx = 0
        self._cy = 0
        self._active = False
        self._blink_id = None
        self._cursor_visible = True
        self._key_binding = None
        self._focusout_binding = None
        self.size_level = "M"

    def set_size(self, value):
        self.font_size = value

    def reset_color(self, color):
        self.color = color

    def press(self, x, y):
        if self._active:
            self._confirm()
        self._start_input(x, y)

    def _start_input(self, x, y):
        self._active = True
        self._lines = ['']
        self._cx = x + GLOW_PAD
        self._cy = y + GLOW_PAD
        self._text_items = []
        self._cursor_visible = True
        self._draw_cursor()
        self._start_blink()
        self.canvas.focus_set()
        self._key_binding = self.canvas.bind("<Key>", self._on_key, add=True)
        self._focusout_binding = self.canvas.bind("<FocusOut>", lambda e: self._confirm(), add=True)

    def _on_key(self, event):
        if not self._active:
            return
        if event.keysym == 'Escape':
            self.cancel()
        elif event.keysym == 'BackSpace':
            self._handle_backspace()
        elif event.keysym == 'Return':
            self._lines.append('')
            self._update_display()
        elif event.char and len(event.char) == 1:
            self._lines[-1] += event.char
            self._update_display()

    def _handle_backspace(self):
        if self._lines[-1]:
            self._lines[-1] = self._lines[-1][:-1]
        elif len(self._lines) > 1:
            self._lines.pop()
        self._update_display()

    def _update_display(self):
        for item in self._text_items:
            try:
                self.canvas.delete(item)
            except:
                pass
        self._text_items.clear()
        y = self._cy
        line_h = self.font_size + 8
        for line in self._lines:
            text_id = self.canvas.create_text(
                self._cx, y + 2,
                text=line, fill=self.color,
                font=('Microsoft YaHei', self.font_size), anchor=tk.NW
            )
            self._text_items.append(text_id)
            y += line_h
        self._draw_cursor()

    def _draw_cursor(self):
        if self._cursor_item:
            try:
                self.canvas.delete(self._cursor_item)
            except:
                pass
            self._cursor_item = None
        last_line = self._lines[-1] if self._lines else ''
        if last_line:
            temp_id = self.canvas.create_text(
                self._cx, self._cy, text=last_line,
                font=('Microsoft YaHei', self.font_size), anchor=tk.NW
            )
            bbox = self.canvas.bbox(temp_id)
            self.canvas.delete(temp_id)
            cx = bbox[2] + 1 if bbox else self._cx
        else:
            cx = self._cx
        line_h = self.font_size + 8
        cy = self._cy + (len(self._lines) - 1) * line_h
        ch = self.font_size + 4
        self._cursor_item = self.canvas.create_line(
            cx, cy + 2, cx, cy + ch,
            fill=self.color, width=1.5
        )

    def _start_blink(self):
        def blink():
            if not self._active:
                return
            if self._cursor_item:
                try:
                    self._cursor_visible = not self._cursor_visible
                    self.canvas.itemconfigure(
                        self._cursor_item,
                        state='normal' if self._cursor_visible else 'hidden'
                    )
                except:
                    pass
            self._blink_id = self.canvas.after(500, blink)
        self._blink_id = self.canvas.after(500, blink)

    def _confirm(self):
        if not self._active:
            return
        text = '\n'.join(self._lines)
        if text:
            text_id = self.canvas.create_text(
                self._cx, self._cy + 2,
                text=text, fill=self.color,
                font=('Microsoft YaHei', self.font_size), anchor=tk.NW
            )
            self.canvas.tag_raise(text_id)
            if self.on_item_created:
                self.on_item_created(text_id)
        self._cleanup()

    def _cleanup(self):
        self._active = False
        if self._blink_id:
            try:
                self.canvas.after_cancel(self._blink_id)
            except:
                pass
            self._blink_id = None
        if self._cursor_item:
            try:
                self.canvas.delete(self._cursor_item)
            except:
                pass
            self._cursor_item = None
        for item in self._text_items:
            try:
                self.canvas.delete(item)
            except:
                pass
        self._text_items.clear()
        if self._key_binding:
            try:
                self.canvas.unbind("<Key>", self._key_binding)
            except:
                pass
            self._key_binding = None
        if self._focusout_binding:
            try:
                self.canvas.unbind("<FocusOut>", self._focusout_binding)
            except:
                pass
            self._focusout_binding = None

    def cancel(self):
        self._cleanup()

    def drag(self, x, y):
        pass

    def release(self, x, y):
        pass


class MosaicTool:
    def __init__(self, canvas, display_image=None, glow_pad=6, size=8):
        self.canvas, self.size = canvas, size
        self.drawing = False
        self._batch = []
        self.image = display_image
        self.glow_pad = glow_pad
        self.on_item_created = None
        self.size_level = "M"

    def set_size(self, value):
        self.size = value

    def reset_color(self, color): pass

    def press(self, x, y):
        self.drawing = True; self._batch = []; self._add(x, y)

    def drag(self, x, y):
        if self.drawing: self._add(x, y)

    def release(self, x, y):
        self.drawing = False

    def _add(self, x, y):
        bx, by = (x // self.size) * self.size, (y // self.size) * self.size
        hex_color = '#E0E0E0'
        if self.image:
            ix, iy = bx - self.glow_pad, by - self.glow_pad
            if 0 <= ix < self.image.width and 0 <= iy < self.image.height:
                pixel = self.image.getpixel((ix, iy))
                hex_color = '#{:02x}{:02x}{:02x}'.format(pixel[0], pixel[1], pixel[2])
        item = self.canvas.create_rectangle(
            bx, by, bx+self.size, by+self.size,
            fill=hex_color, outline=hex_color, width=1
        )
        self._batch.append(item)
        if self.on_item_created:
            self.on_item_created(item)


class BrushTool:
    def __init__(self, canvas, color="#000000", size=2):
        self.canvas, self.color, self.size = canvas, color, size
        self.drawing, self.lx, self.ly = False, 0, 0
        self._batch = []
        self.on_item_created = None
        self.size_level = "M"

    def set_size(self, value):
        self.size = value

    def reset_color(self, color):
        self.color = color

    def press(self, x, y):
        self.drawing, self.lx, self.ly, self._batch = True, x, y, []

    def drag(self, x, y):
        if not self.drawing: return
        item = self.canvas.create_line(
            self.lx, self.ly, x, y,
            fill=self.color, width=self.size,
            capstyle=tk.ROUND, smooth=tk.TRUE
        )
        self._batch.append(item)
        self.lx, self.ly = x, y
        if self.on_item_created:
            self.on_item_created(item)

    def release(self, x, y):
        self.drawing = False


class StickerWindow:

    def __init__(self, image: Image.Image, screen_x: int = 0, screen_y: int = 0, master=None, save_dir: str = "StickerFile"):
        self.image = image
        self.screen_x = screen_x
        self.screen_y = screen_y
        self.master = master
        self.save_dir = save_dir
        self.root: Optional[tk.Tk] = None
        self.frame: Optional[tk.Frame] = None
        self.canvas: Optional[tk.Canvas] = None
        self.toolbar_window: Optional[tk.Tk] = None
        self._photo = None
        self._temp_path = None
        self._glow_items = []
        self._constant_glow = None
        self._anim_shown = 0
        self._anim_timer = None
        self.current_tool = None
        self.tools = {}
        self._tool_buttons = {}
        self._drag_btn = None
        self._img_w = 0
        self._img_h = 0
        self._tool_colors = {
            "arrow": "#F44336",
            "rect": "#2196F3",
            "circle": "#FF9800",
            "text": "#000000",
            "mosaic": "#808080",
            "brush": "#000000",
        }
        self._drag_on = False
        self._drag_sx = 0
        self._drag_sy = 0
        self._wx = 0
        self._wy = 0
        self._toolbar_visible = False
        self._hide_timer_id = None
        self._mouse_on_sticker = False
        self._mouse_on_toolbar = False
        self._undo_stack = []
        self._redo_stack = []
        self._tool_items = []
        self._undo_batch_active = False
        self._undo_batch = []
        self._current_palette_color = "#F44336"
        self._toolbar_width = 0
        self._current_sizes = {
            "arrow": "M",
            "rect": "M",
            "circle": "M",
            "text": "M",
            "brush": "M",
            "mosaic": "M",
        }
        self._secondary_win: Optional[tk.Toplevel] = None
        print("贴图窗口初始化完成")

    def show(self):
        try:
            if self.master is None:
                self.root = tk.Tk()
            else:
                self.root = tk.Toplevel(self.master)

            self.root.overrideredirect(True)
            self.root.attributes("-topmost", True)
            self.root.attributes("-alpha", 1.0)

            dw, dh = self.image.size
            user32 = ctypes.windll.user32
            sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)

            max_w = sw - 40
            max_h = sh - 80
            scale = min(max_w / dw, max_h / dh, 1.0)

            if scale < 1.0:
                dw, dh = int(dw * scale), int(dh * scale)
                display_img = self.image.resize((dw, dh), Image.LANCZOS)
            else:
                display_img = self.image

            self._img_w, self._img_h = dw, dh

            tf = tempfile.NamedTemporaryFile(suffix='.ppm', delete=False)
            self._temp_path = tf.name; tf.close()
            display_img.save(self._temp_path, format='PPM')
            self._photo = tk.PhotoImage(file=self._temp_path)

            # Canvas 尺寸 = 图片尺寸 + 2*GLOW_PAD，让光晕有绘制空间
            canvas_w = dw + GLOW_PAD * 2
            canvas_h = dh + GLOW_PAD * 2

            self.frame = tk.Frame(self.root, bg='#E3F2FD', highlightthickness=0, bd=0)
            self.frame.pack()

            self.canvas = tk.Canvas(
                self.frame, width=canvas_w, height=canvas_h,
                bg='#E3F2FD', highlightthickness=0
            )
            self.canvas.pack()
            # 图片放在 Canvas 中央偏移 GLOW_PAD 的位置
            self.canvas.create_image(GLOW_PAD, GLOW_PAD, anchor=tk.NW, image=self._photo, tags="sticker_bg")

            x, y = self.screen_x, self.screen_y
            self._wx, self._wy = x - GLOW_PAD, y - GLOW_PAD

            # 窗口尺寸 = Canvas 尺寸（包含光晕空间）
            win_w = canvas_w
            win_h = canvas_h
            self.root.geometry(f"{win_w}x{win_h}+{x - GLOW_PAD}+{y - GLOW_PAD}")

            self._create_glow(dw, dh)
            self._init_tools(display_img)
            self._bind_events()
            self._create_toolbar(x - GLOW_PAD, y - GLOW_PAD + canvas_h, canvas_w)
            self._hide_toolbar()

            self.root.mainloop()
        except Exception as e:
            print(f"显示贴图窗口失败：{e}")
            import traceback; traceback.print_exc()
            self.close()

    def _create_glow(self, w: int, h: int):
        """8层渐变色光晕，首层常驻"""
        ANIM_COUNT = 8
        colors = ['#E3F2FD', '#BBDEFB', '#90CAF9', '#64B5F6',
                  '#42A5F5', '#2196F3', '#1E88E5', '#1976D2']
        offsets = [1, 2, 3, 4, 5, 6, 7, 9]
        for i in range(ANIM_COUNT):
            o = offsets[i]
            rect = self.canvas.create_rectangle(
                GLOW_PAD - o, GLOW_PAD - o,
                GLOW_PAD + w + o, GLOW_PAD + h + o,
                outline=colors[i],
                width=2,
                state='normal' if i == 0 else 'hidden'
            )
            self._glow_items.append(rect)
        self._anim_shown = 1  # 第一层常驻

    def _show_glow_animated(self):
        self._cancel_anim()
        if self._anim_shown >= len(self._glow_items):
            return
        if self._anim_shown == 0:
            self.canvas.itemconfigure(self._glow_items[0], state='normal')
            self._anim_shown = 1
        self._anim_step(1)

    def _hide_glow_animated(self):
        self._cancel_anim()
        if self._anim_shown <= 1:
            return
        self._anim_step(-1)

    def _cancel_anim(self):
        if self._anim_timer:
            try: self.root.after_cancel(self._anim_timer)
            except: pass
            self._anim_timer = None

    def _anim_step(self, direction):
        GAP = 62
        if direction > 0:
            idx = self._anim_shown
            if idx < len(self._glow_items):
                self.canvas.itemconfigure(self._glow_items[idx], state='normal')
                self._anim_shown = idx + 1
                if self._anim_shown < len(self._glow_items):
                    self._anim_timer = self.root.after(GAP, lambda: self._anim_step(1))
        else:
            idx = self._anim_shown - 1
            if idx >= 1:
                self.canvas.itemconfigure(self._glow_items[idx], state='hidden')
                self._anim_shown = idx
                if self._anim_shown > 1:
                    self._anim_timer = self.root.after(GAP, lambda: self._anim_step(-1))

    def _init_tools(self, display_image=None):
        self.tools = {
            "arrow": ArrowTool(self.canvas, color=self._tool_colors["arrow"]),
            "rect": RectTool(self.canvas, color=self._tool_colors["rect"]),
            "circle": CircleTool(self.canvas, color=self._tool_colors["circle"]),
            "text": TextTool(self.canvas, color=self._tool_colors["text"]),
            "mosaic": MosaicTool(self.canvas, display_image, GLOW_PAD),
            "brush": BrushTool(self.canvas, color=self._tool_colors["brush"]),
        }
        for t in self.tools.values():
            t.on_item_created = self._on_item_created
        for name, tool in self.tools.items():
            if name in self._current_sizes:
                level = self._current_sizes[name]
                val = _TOOL_SIZE_PRESETS[name][level]
                tool.set_size(val)
                tool.size_level = level

    def _bind_events(self):
        def press(e):
            self._on_sticker_enter()
            if self.current_tool and self.current_tool in self.tools:
                if self.current_tool in ('mosaic', 'brush'):
                    self._start_undo_batch()
                self.tools[self.current_tool].press(e.x, e.y)
            else:
                self._drag_on = True
                self._drag_sx = e.x_root
                self._drag_sy = e.y_root
                self._hide_toolbar()

        def drag(e):
            if self.current_tool and self.current_tool in self.tools:
                self.tools[self.current_tool].drag(e.x, e.y)
            elif self._drag_on:
                dx = e.x_root - self._drag_sx
                dy = e.y_root - self._drag_sy
                self.root.geometry(f"+{self._wx + dx}+{self._wy + dy}")

        def release(e):
            if self.current_tool and self.current_tool in self.tools:
                if self.current_tool in ('mosaic', 'brush'):
                    self._end_undo_batch()
                self.tools[self.current_tool].release(e.x, e.y)
            elif self._drag_on:
                self._wx += e.x_root - self._drag_sx
                self._wy += e.y_root - self._drag_sy
                self._sync_toolbar_position()
                if self._mouse_on_sticker:
                    self._show_toolbar_now()
            self._drag_on = False

        def enter_frame(e):
            self._on_sticker_enter()

        def leave_frame(e):
            self._on_sticker_leave()

        self.frame.bind("<Enter>", enter_frame)
        self.frame.bind("<Leave>", leave_frame)
        self.canvas.bind("<ButtonPress-1>", press)
        self.canvas.bind("<B1-Motion>", drag)
        self.canvas.bind("<ButtonRelease-1>", release)
        self.root.bind("<Escape>", lambda e: self._on_escape())

    def _on_sticker_enter(self):
        self._cancel_hide_timer()
        if not self._mouse_on_sticker:
            self._mouse_on_sticker = True
            self._show_glow_animated()
            self._show_toolbar_now()

    def _on_sticker_leave(self):
        self._mouse_on_sticker = False
        # 光晕立马开始消退，工具栏延迟隐藏
        self._hide_glow_animated()
        if not self._mouse_on_toolbar:
            self._start_hide_timer()

    def _on_toolbar_enter(self):
        self._cancel_hide_timer()
        if not self._mouse_on_toolbar:
            self._mouse_on_toolbar = True
            self._show_glow_animated()
            self._show_toolbar_now()

    def _on_toolbar_leave(self):
        self._mouse_on_toolbar = False
        if not self._mouse_on_sticker:
            self._hide_glow_animated()
            self._start_hide_timer()

    def _start_hide_timer(self):
        self._cancel_hide_timer()
        self._hide_timer_id = self.root.after(600, self._do_hide_all)

    def _cancel_hide_timer(self):
        if self._hide_timer_id:
            try: self.root.after_cancel(self._hide_timer_id)
            except: pass
            self._hide_timer_id = None

    def _do_hide_all(self):
        self._hide_timer_id = None
        if not self._mouse_on_sticker and not self._mouse_on_toolbar:
            self._hide_toolbar()

    def _show_toolbar_now(self):
        if self.toolbar_window and not self._toolbar_visible:
            try:
                self.toolbar_window.deiconify()
                self.toolbar_window.lift()
                self._toolbar_visible = True
            except: pass

    def _hide_toolbar(self):
        if self.toolbar_window and self._toolbar_visible:
            try:
                self.toolbar_window.withdraw()
                self._toolbar_visible = False
            except: pass

    def _sync_toolbar_position(self):
        if self.toolbar_window and self.root:
            try:
                self.root.update_idletasks()
                rx = self.root.winfo_x()
                ry = self.root.winfo_y()
                rh = self.root.winfo_height()
                rw = self.root.winfo_width()
                tx = rx + rw - self._toolbar_width
                ty = ry + rh
                self.toolbar_window.geometry(f"{self._toolbar_width}x32+{tx}+{ty}")
                self.toolbar_window.lift()
                self._sync_secondary_toolbar()
            except: pass

    def _show_secondary_toolbar(self):
        if not self.current_tool or self.current_tool not in self.tools:
            self._destroy_secondary_toolbar()
            return
        self._create_secondary_toolbar()
        self._sync_secondary_toolbar()

    def _create_secondary_toolbar(self):
        self._destroy_secondary_toolbar()
        if not self.current_tool:
            return
        self._secondary_win = tk.Toplevel(self.root)
        self._secondary_win.overrideredirect(True)
        self._secondary_win.attributes("-topmost", True)
        self._secondary_win.attributes("-alpha", 0.92)
        self._secondary_win.configure(bg='#333')
        self._secondary_win.bind("<Enter>", lambda e: self._on_toolbar_enter())
        self._secondary_win.bind("<Leave>", lambda e: self._on_toolbar_leave())
        frame = tk.Frame(self._secondary_win, bg='#333')
        frame.pack(fill=tk.X, padx=4, pady=3)
        tool = self.current_tool

        size_frame = tk.Frame(frame, bg='#333')
        size_frame.pack(side=tk.LEFT)
        current_level = self._current_sizes.get(tool, "M")
        for level in ("S", "M", "L"):
            size_label = {"S": "小", "M": "中", "L": "大"}[level]
            btn = tk.Button(
                size_frame, text=size_label,
                bg='#1565C0' if level == current_level else '#444',
                fg='#eee', borderwidth=0, width=3, height=1,
                font=('Segoe UI', 10),
                activebackground='#555', activeforeground='white',
                command=lambda l=level: self._set_tool_size(tool, l)
            )
            btn.pack(side=tk.LEFT, padx=1)

        sep = tk.Frame(frame, width=1, bg='#555')
        sep.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=2)

        color_frame = tk.Frame(frame, bg='#333')
        color_frame.pack(side=tk.LEFT)
        sub_colors = ['#F44336', '#FF9800', '#FFEB3B', '#4CAF50', '#2196F3', '#9C27B0', '#000000']
        current_color = self._tool_colors.get(tool, '#F44336')
        for pc in sub_colors:
            cv = tk.Canvas(color_frame, width=16, height=16, bg='#333',
                           highlightthickness=0, bd=0)
            cv.create_oval(1, 1, 15, 15, fill=pc,
                           outline='#fff' if pc == current_color else '#888')
            cv.pack(side=tk.LEFT, padx=2)
            cv.bind("<Button-1>", lambda e, c=pc: self._set_sub_color(tool, c))

    def _sync_secondary_toolbar(self):
        if not self._secondary_win or not self.toolbar_window:
            return
        try:
            self._secondary_win.update_idletasks()
            sw = self._secondary_win.winfo_reqwidth()
            sh = self._secondary_win.winfo_reqheight()
            tx = self.toolbar_window.winfo_x()
            ty = self.toolbar_window.winfo_y() + self.toolbar_window.winfo_height()
            geom_w = max(self._toolbar_width, sw)
            self._secondary_win.geometry(f"{geom_w}x{sh}+{tx}+{ty}")
            self._secondary_win.lift()
        except:
            pass

    def _destroy_secondary_toolbar(self):
        if self._secondary_win:
            try:
                self._secondary_win.destroy()
            except:
                pass
            self._secondary_win = None

    def _set_tool_size(self, tool_name, level):
        self._current_sizes[tool_name] = level
        if tool_name in self.tools:
            val = _TOOL_SIZE_PRESETS[tool_name][level]
            self.tools[tool_name].set_size(val)
            self.tools[tool_name].size_level = level
        self._show_secondary_toolbar()

    def _set_sub_color(self, tool_name, hex_color):
        self._current_palette_color = hex_color
        self._tool_colors[tool_name] = hex_color
        if tool_name in self.tools:
            self.tools[tool_name].reset_color(hex_color)
        self._show_secondary_toolbar()

    def _on_escape(self):
        if "text" in self.tools:
            self.tools["text"].cancel()
        self.close()

    def _set_tool(self, tool_name):
        if self.current_tool != tool_name:
            if "text" in self.tools:
                self.tools["text"].cancel()

        if self.current_tool == tool_name:
            self.current_tool = None
            self.canvas.config(cursor="arrow")
            self._update_tool_button_styles()
            self._destroy_secondary_toolbar()
            return

        self.current_tool = tool_name
        cursors = {
            "arrow": "crosshair", "rect": "crosshair",
            "circle": "crosshair", "text": "xterm",
            "mosaic": "crosshair", "brush": "pencil"
        }
        self.canvas.config(cursor=cursors.get(tool_name, "arrow"))
        if tool_name in self.tools:
            self._tool_colors[tool_name] = self._current_palette_color
            self.tools[tool_name].reset_color(self._current_palette_color)
        self._update_tool_button_styles()
        self._show_secondary_toolbar()

    def _update_tool_button_styles(self):
        for name, btn in self._tool_buttons.items():
            if name == self.current_tool:
                btn.config(bg='#1565C0')
            else:
                btn.config(bg='#444')
        if self._drag_btn:
            if self.current_tool is None:
                self._drag_btn.config(bg='#1565C0')
            else:
                self._drag_btn.config(bg='#444')

    def _copy_to_clipboard(self):
        try:
            output = io.BytesIO()
            self.image.convert("RGB").save(output, format='BMP')
            bmp_data = output.getvalue()
            dib_data = bmp_data[14:]

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            # 设置正确的返回值类型（64位修复）
            kernel32.GlobalAlloc.restype = ctypes.c_void_p
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
            user32.SetClipboardData.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
            user32.SetClipboardData.restype = ctypes.c_void_p

            if not user32.OpenClipboard(None):
                print("复制失败：OpenClipboard 返回 False")
                return

            try:
                user32.EmptyClipboard()

                GMEM_MOVEABLE = 0x0002
                h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(dib_data))
                if not h_mem:
                    print("复制失败：GlobalAlloc 返回 NULL")
                    return

                p_mem = kernel32.GlobalLock(h_mem)
                if not p_mem:
                    err = ctypes.get_last_error() if hasattr(ctypes, 'get_last_error') else 0
                    print(f"复制失败：GlobalLock 返回 NULL, err={err}")
                    kernel32.GlobalFree(h_mem)
                    return

                try:
                    ctypes.memmove(p_mem, dib_data, len(dib_data))
                finally:
                    kernel32.GlobalUnlock(h_mem)

                result = user32.SetClipboardData(8, h_mem)
                if not result:
                    print("复制失败：SetClipboardData 返回 NULL")
            finally:
                user32.CloseClipboard()

            print("贴图已复制到剪贴板")
        except Exception as e:
            print(f"复制到剪贴板失败：{e}")
            import traceback; traceback.print_exc()

    def _create_toolbar(self, x: int, y: int, win_w: int):
        try:
            if self.master is None:
                self.toolbar_window = tk.Tk()
            else:
                self.toolbar_window = tk.Toplevel(self.master)

            self.toolbar_window.overrideredirect(True)
            self.toolbar_window.attributes("-topmost", True)
            self.toolbar_window.attributes("-alpha", 0.92)

            toolbar = tk.Frame(self.toolbar_window, bg='#333', relief='flat', bd=0)
            toolbar.pack(fill=tk.X)

            btn_bg = '#444'
            btn_hover = '#555'
            btn_fg = '#eee'

            drag_btn = tk.Button(
                toolbar, text="✋", bg='#1565C0' if self.current_tool is None else btn_bg,
                fg=btn_fg, borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=lambda: self._set_tool_drag()
            )
            drag_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._drag_btn = drag_btn
            self._bind_tooltip(drag_btn, "拖动贴图")

            tool_btns = [
                ("↗", "arrow"),
                ("□", "rect"),
                ("○", "circle"),
                ("T", "text"),
                ("▣", "mosaic"),
                ("✎", "brush"),
            ]

            for label, tool in tool_btns:
                btn = tk.Button(
                    toolbar, text=label, bg=btn_bg, fg=btn_fg,
                    borderwidth=0, width=3, height=1,
                    font=('Segoe UI', 12),
                    activebackground=btn_hover, activeforeground='white',
                    command=lambda t=tool: self._set_tool(t)
                )
                btn.pack(side=tk.LEFT, padx=1, pady=2)
                self._tool_buttons[tool] = btn
                tip_texts = {
                    "arrow": "箭头", "rect": "矩形", "circle": "圆形",
                    "text": "文本", "mosaic": "马赛克", "brush": "画笔"
                }
                self._bind_tooltip(btn, tip_texts.get(tool, tool))

            sep2 = tk.Frame(toolbar, width=1, bg='#555')
            sep2.pack(side=tk.LEFT, fill=tk.Y, padx=4, pady=4)

            undo_btn = tk.Button(
                toolbar, text="↩", bg=btn_bg, fg=btn_fg,
                borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=self._undo
            )
            undo_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._bind_tooltip(undo_btn, "撤销")

            redo_btn = tk.Button(
                toolbar, text="↪", bg=btn_bg, fg=btn_fg,
                borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=self._redo
            )
            redo_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._bind_tooltip(redo_btn, "重做")

            sep3 = tk.Frame(toolbar, width=1, bg='#555')
            sep3.pack(side=tk.LEFT, fill=tk.Y, padx=4, pady=4)

            save_btn = tk.Button(
                toolbar, text="💾", bg=btn_bg, fg=btn_fg,
                borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=self._save
            )
            save_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._bind_tooltip(save_btn, "保存")

            copy_btn = tk.Button(
                toolbar, text="📋", bg=btn_bg, fg=btn_fg,
                borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=self._copy_to_clipboard
            )
            copy_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._bind_tooltip(copy_btn, "复制到剪贴板")

            close_btn = tk.Button(
                toolbar, text="✕", bg=btn_bg, fg='#e57373',
                borderwidth=0, width=3, height=1,
                font=('Segoe UI', 12),
                activebackground=btn_hover, activeforeground='white',
                command=self.close
            )
            close_btn.pack(side=tk.LEFT, padx=1, pady=2)
            self._bind_tooltip(close_btn, "关闭")

            # 自适应宽度
            self.toolbar_window.update_idletasks()
            tw = toolbar.winfo_reqwidth()
            self._toolbar_width = tw + 4
            tx = x + win_w - self._toolbar_width
            self.toolbar_window.geometry(f"{self._toolbar_width}x32+{tx}+{y}")

            toolbar_root = self.toolbar_window
            toolbar_root.bind("<Enter>", lambda e: self._on_toolbar_enter())
            toolbar_root.bind("<Leave>", lambda e: self._on_toolbar_leave())

        except Exception as e:
            print(f"创建工具栏失败：{e}")

    def _bind_tooltip(self, widget, text):
        tip_id = [None]
        tip_win = [None]

        def show():
            if tip_win[0]:
                return
            tip_win[0] = tk.Toplevel(widget)
            tip_win[0].overrideredirect(True)
            tip_win[0].attributes("-topmost", True)
            x = widget.winfo_rootx() + 10
            y = widget.winfo_rooty() + 26
            tip_win[0].geometry(f"+{x}+{y}")
            tk.Label(tip_win[0], text=text, bg='#222', fg='#eee',
                     font=('Segoe UI', 9), padx=6, pady=2).pack()

        def hide():
            if tip_id[0]:
                try: widget.after_cancel(tip_id[0])
                except: pass
                tip_id[0] = None
            if tip_win[0]:
                try: tip_win[0].destroy()
                except: pass
                tip_win[0] = None

        def on_enter(e):
            hide()
            tip_id[0] = widget.after(600, show)

        def on_leave(e):
            hide()

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def _set_tool_drag(self):
        if "text" in self.tools:
            self.tools["text"].cancel()
        self.current_tool = None
        self.canvas.config(cursor="arrow")
        self._update_tool_button_styles()
        self._destroy_secondary_toolbar()

    def _on_item_created(self, item_id):
        self._tool_items.append(item_id)
        if self._undo_batch_active:
            self._undo_batch.append(item_id)
        else:
            self._undo_stack.append([item_id])
            self._redo_stack.clear()

    def _start_undo_batch(self):
        self._undo_batch_active = True
        self._undo_batch = []

    def _end_undo_batch(self):
        self._undo_batch_active = False
        if self._undo_batch:
            self._undo_stack.append(list(self._undo_batch))
            self._redo_stack.clear()
        self._undo_batch = []

    def _undo(self):
        if not self._undo_stack:
            return
        action = self._undo_stack.pop()
        for item_id in action:
            self.canvas.itemconfigure(item_id, state='hidden')
        self._redo_stack.append([item_id for item_id in action if self.canvas.type(item_id)])

    def _redo(self):
        if not self._redo_stack:
            return
        action = self._redo_stack.pop()
        valid = []
        for item_id in action:
            try:
                self.canvas.itemconfigure(item_id, state='normal')
                valid.append(item_id)
            except:
                pass
        if valid:
            self._undo_stack.append(valid)

    def _update_glow(self, w, h):
        offsets = [1, 2, 3, 4, 5, 6, 7, 9]
        for i, item in enumerate(self._glow_items):
            o = offsets[i]
            self.canvas.coords(item,
                GLOW_PAD - o, GLOW_PAD - o,
                GLOW_PAD + w + o, GLOW_PAD + h + o)

    def _save(self):
        from datetime import datetime
        from PIL import ImageGrab
        import os

        if self.root is None or self.canvas is None:
            return

        self.root.update_idletasks()

        # 暂时隐藏光晕，只截取图片+标注区域
        glow_states = []
        for item in self._glow_items:
            try:
                glow_states.append(self.canvas.itemcget(item, 'state'))
                self.canvas.itemconfigure(item, state='hidden')
            except:
                glow_states.append('hidden')
        self.root.update_idletasks()

        try:
            # 获取画布上图片区域的屏幕坐标（排除 GLOW_PAD）
            cx = self.canvas.winfo_rootx() + GLOW_PAD
            cy = self.canvas.winfo_rooty() + GLOW_PAD
            if self._img_w > 0 and self._img_h > 0:
                img = ImageGrab.grab((cx, cy, cx + self._img_w, cy + self._img_h))
            else:
                img = self.image
        finally:
            # 恢复光晕
            for item, state in zip(self._glow_items, glow_states):
                try:
                    self.canvas.itemconfigure(item, state=state)
                except:
                    pass

        save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), self.save_dir)
        if not os.path.exists(save_path):
            try: os.makedirs(save_path)
            except: pass
        filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".png"
        full_path = os.path.join(save_path, filename)
        img.save(full_path)
        print(f"贴图已保存：{full_path}")

    def close(self):
        self._cancel_hide_timer()
        self._destroy_secondary_toolbar()
        if self.toolbar_window:
            try: self.toolbar_window.destroy()
            except: pass
            self.toolbar_window = None
        if self.root:
            try: self.root.destroy()
            except: pass
            self.root = None
        if self._temp_path:
            try:
                if os.path.exists(self._temp_path): os.remove(self._temp_path)
            except: pass
