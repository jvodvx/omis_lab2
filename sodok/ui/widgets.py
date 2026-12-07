"""Переиспользуемые векторные виджеты tkinter с поддержкой DPI-масштабирования."""

import ctypes
import tkinter as tk
from typing import Callable, Optional


def enable_dpi_awareness() -> None:
    """Включает нативное DPI-масштабирование в Windows до создания окна Tk."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def get_dpi_scale(widget: tk.Misc) -> float:
    try:
        return max(1.0, float(widget.winfo_fpixels("1i")) / 96.0)
    except Exception:
        return 1.0


def _round_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    r: float,
    **kwargs,
) -> int:
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class RoundedButton(tk.Canvas):
    """Кнопка со скруглёнными углами и опциональной иконкой."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
        bg_color: str = "#2D4A43",
        fg_color: str = "#FFFFFF",
        border_color: Optional[str] = None,
        hover_color: Optional[str] = None,
        width: int = 120,
        height: int = 36,
        radius: int = 10,
        font: tuple = ("Segoe UI", 10, "bold"),
        icon: Optional[str] = None,
        **kwargs,
    ) -> None:
        parent_bg = kwargs.pop("canvas_bg", None) or parent.cget("bg")
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            cursor="hand2",
            **kwargs,
        )
        self._text = text
        self._command = command
        self._bg_color = bg_color
        self._fg_color = fg_color
        self._border_color = border_color or bg_color
        self._hover_color = hover_color or bg_color
        self._radius = radius
        self._font = font
        self._icon = icon
        self._hovered = False

        self.bind("<Button-1>", lambda _e: self._command())
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<Configure>", lambda _e: self._draw())
        self._draw()

    def _set_hover(self, val: bool) -> None:
        self._hovered = val
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        w = max(20, self.winfo_width() or int(self["width"]))
        h = max(20, self.winfo_height() or int(self["height"]))
        fill = self._hover_color if self._hovered else self._bg_color
        r = min(self._radius, h / 2, w / 2)
        _round_rect(
            self, 1, 1, w - 1, h - 1, r, fill=fill, outline=self._border_color, width=1
        )
        label = f"{self._icon}  {self._text}" if self._icon else self._text
        self.create_text(
            w / 2, h / 2, text=label, fill=self._fg_color, font=self._font
        )


class RoundedEntry(tk.Canvas):
    """Поле ввода со скруглённой рамкой и опциональным плейсхолдером."""

    def __init__(
        self,
        parent: tk.Misc,
        textvariable: tk.StringVar,
        placeholder: str = "",
        show: str = "",
        width: int = 340,
        height: int = 42,
        bg_color: str = "#FFFFFF",
        border_color: str = "#E2E4DE",
        focus_color: str = "#2D4A43",
        font: tuple = ("Segoe UI", 10),
        left_icon: Optional[str] = None,
        on_submit: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent.cget("bg"),
            highlightthickness=0,
        )
        self._var = textvariable
        self._placeholder = placeholder
        self._show = show
        self._bg_color = bg_color
        self._border_color = border_color
        self._focus_color = focus_color
        self._focused = False
        self._left_icon = left_icon
        self._showing_ph = False

        self.entry = tk.Entry(
            self,
            textvariable=self._var,
            font=font,
            bg=bg_color,
            fg="#1F2937",
            insertbackground="#1F2937",
            relief="flat",
            bd=0,
            highlightthickness=0,
            show=show,
        )
        pad_x = 32 if left_icon else 14
        self._win_id = self.create_window(
            pad_x, height / 2, window=self.entry, anchor="w", width=max(40, width - pad_x - 14)
        )

        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        if on_submit is not None:
            self.entry.bind("<Return>", lambda _e: on_submit())
        self.bind("<Configure>", lambda _e: self._draw())
        self._apply_placeholder()
        self._draw()

    def _apply_placeholder(self) -> None:
        if self._placeholder and not self._var.get() and not self._focused:
            self._showing_ph = True
            self.entry.configure(show="", fg="#9CA3AF")
            self._var.set(self._placeholder)

    def _on_focus_in(self, _e) -> None:
        self._focused = True
        if self._showing_ph:
            self._showing_ph = False
            self._var.set("")
            self.entry.configure(show=self._show, fg="#1F2937")
        self._draw()

    def _on_focus_out(self, _e) -> None:
        self._focused = False
        self._apply_placeholder()
        self._draw()

    def get_value(self) -> str:
        if self._showing_ph:
            return ""
        return self._var.get()

    def clear_value(self) -> None:
        self._showing_ph = False
        self._var.set("")
        self.entry.configure(show=self._show, fg="#1F2937")
        if not self._focused:
            self._apply_placeholder()

    def _draw(self) -> None:
        self.delete("bg_shape")
        w = max(40, self.winfo_width() or int(self["width"]))
        h = max(28, self.winfo_height() or int(self["height"]))
        outline = self._focus_color if self._focused else self._border_color
        _round_rect(
            self,
            1,
            1,
            w - 1,
            h - 1,
            min(10, h / 2),
            fill=self._bg_color,
            outline=outline,
            width=1.5 if self._focused else 1,
            tags="bg_shape",
        )
        pad_x = 30 if self._left_icon else 14
        if self._left_icon == "search":
            cx, cy = 15, h / 2 - 1
            self.create_oval(
                cx - 4, cy - 4, cx + 4, cy + 4, outline="#9CA3AF", width=1.4, tags="bg_shape"
            )
            self.create_line(
                cx + 3, cy + 3, cx + 6, cy + 6, fill="#9CA3AF", width=1.5, tags="bg_shape"
            )
        self.coords(self._win_id, pad_x, h / 2)
        self.itemconfigure(self._win_id, width=max(40, w - pad_x - 14))
        self.tag_lower("bg_shape")


class AvatarCircle(tk.Canvas):
    """Круглый цветной аватар с инициалами."""

    def __init__(
        self,
        parent: tk.Misc,
        initials: str,
        bg_color: str = "#2D4A43",
        fg_color: str = "#FFFFFF",
        size: int = 30,
        font_size: int = 9,
        outline_color: Optional[str] = None,
    ) -> None:
        super().__init__(
            parent,
            width=size,
            height=size,
            bg=parent.cget("bg"),
            highlightthickness=0,
        )
        self.create_oval(
            1,
            1,
            size - 1,
            size - 1,
            fill=bg_color,
            outline=outline_color or bg_color,
            width=1.5 if outline_color else 0,
        )
        self.create_text(
            size / 2,
            size / 2,
            text=initials,
            fill=fg_color,
            font=("Segoe UI", font_size, "bold"),
        )


def draw_vector_icon(
    parent: tk.Misc,
    kind: str,
    size: int = 20,
    color: str = "#4B5563",
    bg_color: Optional[str] = None,
    badge_bg: Optional[str] = None,
    dot_color: Optional[str] = None,
) -> tk.Canvas:
    """Рисует чёткие векторные иконки (документ, конверт, колокольчик, выход, часы, чат, замок, поиск, корзина)."""
    c = tk.Canvas(
        parent,
        width=size,
        height=size,
        bg=bg_color or parent.cget("bg"),
        highlightthickness=0,
    )
    if badge_bg:
        _round_rect(c, 0, 0, size, size, size * 0.25, fill=badge_bg, outline=badge_bg)
    m = size * 0.24
    x1, y1, x2, y2 = m, m, size - m, size - m
    if kind == "doc":
        _round_rect(c, x1 + 1, y1, x2 - 1, y2, 2, fill="", outline=color, width=1.5)
        c.create_line(x1 + 4, y1 + size * 0.18, x2 - 4, y1 + size * 0.18, fill=color, width=1.4)
        c.create_line(x1 + 4, y1 + size * 0.30, x2 - 4, y1 + size * 0.30, fill=color, width=1.4)
        c.create_line(x1 + 4, y1 + size * 0.42, x2 - 6, y1 + size * 0.42, fill=color, width=1.4)
    elif kind == "mail":
        c.create_rectangle(x1, y1 + 2, x2, y2 - 2, outline=color, width=1.5)
        c.create_line(x1, y1 + 2, size / 2, size / 2 + 1, x2, y1 + 2, fill=color, width=1.5)
    elif kind == "bell":
        c.create_arc(x1 + 1, y1 + 1, x2 - 1, y2 - 2, start=0, extent=180, style="arc", outline=color, width=1.5)
        c.create_line(x1 + 1, size / 2 + 1, x1, y2 - 3, x2, y2 - 3, x2 - 1, size / 2 + 1, fill=color, width=1.5)
        c.create_oval(size / 2 - 2, y2 - 3, size / 2 + 2, y2, fill=color, outline=color)
    elif kind == "users":
        c.create_oval(size * 0.30, y1 + 1, size * 0.56, y1 + size * 0.27, outline=color, width=1.5)
        c.create_arc(size * 0.20, size * 0.52, size * 0.66, y2 + 2, start=0, extent=180, style="arc", outline=color, width=1.5)
        c.create_oval(size * 0.55, y1 + 2, size * 0.74, y1 + size * 0.22, outline=color, width=1.3)
    elif kind == "exit":
        c.create_line(x1 + 5, y1, x1, y1, x1, y2, x1 + 5, y2, fill=color, width=1.6)
        c.create_line(x1 + 4, size / 2, x2, size / 2, fill=color, width=1.6)
        c.create_line(x2 - 3, size / 2 - 3, x2, size / 2, x2 - 3, size / 2 + 3, fill=color, width=1.6)
    elif kind == "clock":
        c.create_oval(x1, y1, x2, y2, outline=color, width=1.5)
        c.create_line(size / 2, size / 2, size / 2, y1 + 3, fill=color, width=1.5)
        c.create_line(size / 2, size / 2, x2 - 3, size / 2 + 2, fill=color, width=1.5)
    elif kind == "chat":
        _round_rect(c, x1, y1 + 1, x2, y2 - 2, 3, fill="", outline=color, width=1.5)
        c.create_line(x1 + 3, y2 - 2, x1 + 2, y2 + 1, x1 + 6, y2 - 2, fill=color, width=1.4)
    elif kind == "lock":
        c.create_arc(size * 0.34, y1, size * 0.66, size * 0.52, start=0, extent=180, style="arc", outline=color, width=1.8)
        _round_rect(c, size * 0.27, size * 0.44, size * 0.73, y2, 3, fill="", outline=color, width=1.8)
    elif kind == "trash":
        c.create_line(x1 + 1, y1 + 3, x2 - 1, y1 + 3, fill=color, width=1.4)
        c.create_line(size * 0.40, y1 + 1, size * 0.60, y1 + 1, fill=color, width=1.4)
        c.create_rectangle(x1 + 2, y1 + 3, x2 - 2, y2, outline=color, width=1.4)
    elif kind == "pencil":
        c.create_line(x1 + 1, y2 - 1, x2 - 2, y1 + 2, fill=color, width=1.7)
        c.create_line(x2 - 4, y1 + 1, x2 - 1, y1 + 4, fill=color, width=1.7)

    if dot_color:
        r = max(3, size * 0.14)
        c.create_oval(size - r * 2.2, 2, size - 2, 2 + r * 2.2, fill=dot_color, outline="#FFFFFF", width=1)
    return c
