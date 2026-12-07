"""Конкретные классы пользовательского интерфейса (<<UI>>) на tkinter (раздел 10 и A.3)."""

from datetime import date
import difflib
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Callable, Optional

from ..controller.controllers import (
    KontrollerDostupa,
    KontrollerIstorii,
    KontrollerKommentariev,
    KontrollerUchetnykhZapisey,
    KontrollerUvedomleniy,
    RedaktorDokumentov,
)
from ..domain.data import (
    Dokument,
    Fragment,
    IzmenenieDokumenta,
    IzmenenieTeksta,
    Kommentariy,
    Polzovatel,
    Priglashenie,
    RezultatOtkrytiya,
    RezultatPravki,
    Rol,
    SistemnayaRol,
    StatusPriglasheniya,
    TipUvedomleniya,
    Uvedomlenie,
    Versiya,
)
from ..domain.storage import KhranilishcheDokumentov
from .interfaces import (
    IPredstavlenieAdministrirovaniya,
    IPredstavlenieDostupa,
    IPredstavlenieIstorii,
    IPredstavlenieKommentariev,
    IPredstavlenieRedaktora,
    IPredstavlenieSpiskaDokumentov,
    IPredstavlenieUchetnoyZapisi,
    IPredstavlenieUvedomleniy,
    KontekstSeansa,
)
from .widgets import (
    AvatarCircle,
    RoundedButton,
    RoundedEntry,
    draw_vector_icon,
    enable_dpi_awareness,
    get_dpi_scale,
)

# Палитра «СоДок» по макетам из раздела 10 (Рисунки 18–27)
BG = "#F3F4F1"
SIDEBAR_BG = "#ECEEE8"
CARD_BG = "#FFFFFF"
ACCENT = "#2D4A43"
ACCENT_HOVER = "#233B35"
BORDER = "#E3E5DF"
DIVIDER = "#EFEFE9"
TEXT = "#1F2937"
MUTED = "#6B7280"
LIGHT_MUTED = "#9CA3AF"
DANGER = "#B91C1C"
DANGER_SOFT = "#C26D63"
DANGER_BG = "#FEE2E2"
SUCCESS = "#166534"
SUCCESS_BG = "#DCFCE7"
WARN = "#92400E"
WARN_BG = "#FEF3C7"
DIM_BG = "#B7B8B4"

ROLE_STYLES = {
    Rol.VLADELETS: ("#EAF4EE", "#2D6A4F", "#2D6A4F", "Владелец"),
    Rol.REDAKTOR: ("#EEF2FF", "#3730A3", "#4F46E5", "Редактор"),
    Rol.KOMMENTATOR: ("#FEF3C7", "#92400E", "#D97706", "Комментатор"),
    Rol.CHITATEL: ("#F3F4F6", "#4B5563", "#9CA3AF", "Читатель"),
}

AVATAR_PALETTE = [
    ("#2D4A43", "#FFFFFF"),
    ("#D4A373", "#FFFFFF"),
    ("#7F9A8A", "#FFFFFF"),
    ("#6B7280", "#FFFFFF"),
    ("#B56576", "#FFFFFF"),
    ("#5C6F84", "#FFFFFF"),
]


def _initials(fio: str) -> str:
    parts = [p for p in fio.split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def _avatar_colors(polz: Polzovatel) -> tuple[str, str]:
    idx = sum(ord(ch) for ch in polz.email) % len(AVATAR_PALETTE)
    return AVATAR_PALETTE[idx]


def _format_rel(dt) -> str:
    today = date.today()
    if dt.date() == today:
        diff_min = max(1, int((dt.now() - dt).total_seconds() // 60))
        if diff_min < 60:
            return f"{diff_min} мин назад"
        return dt.strftime("сегодня, %H:%M")
    if (today - dt.date()).days == 1:
        return dt.strftime("вчера, %H:%M")
    return dt.strftime("%d.%m.%Y")


class _ModalOverlay(tk.Frame):
    """Затемнённая подложка с центрированной белой карточкой (Рисунки 22, 27)."""

    def __init__(self, parent: tk.Misc, width: int, height: Optional[int] = None) -> None:
        super().__init__(parent, bg=DIM_BG)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.lift()

        self.card = tk.Frame(
            self,
            bg=CARD_BG,
            highlightbackground="#D1D5DB",
            highlightthickness=1,
        )
        if height is not None:
            self.card.place(relx=0.5, rely=0.5, anchor="center", width=width, height=height)
        else:
            self.card.place(relx=0.5, rely=0.5, anchor="center", width=width)


class UIOshibka(_ModalOverlay):
    """Модальное окно UI_Ошибка (диаграмма состояний, стр. 33)."""

    def __init__(
        self,
        app: "GlavnoeOknoUI",
        tekst: str,
        on_retry: Callable[[], None],
        on_close_app: Callable[[], None],
    ) -> None:
        s = app.s
        super().__init__(app, width=s(420))
        body = tk.Frame(self.card, bg=CARD_BG, padx=s(26), pady=s(24))
        body.pack(fill="both", expand=True)

        hdr = tk.Frame(body, bg=CARD_BG)
        hdr.pack(fill="x")
        icon = draw_vector_icon(
            hdr, "lock", size=s(34), color=DANGER, bg_color=CARD_BG, badge_bg=DANGER_BG
        )
        icon.pack(side="left", padx=(0, s(12)))
        tk.Label(
            hdr, text="Ошибка", font=("Segoe UI", 13, "bold"), bg=CARD_BG, fg=TEXT
        ).pack(side="left")

        tk.Label(
            body,
            text=tekst,
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=MUTED,
            wraplength=s(340),
            justify="left",
        ).pack(anchor="w", pady=(s(12), s(20)))

        btns = tk.Frame(body, bg=CARD_BG)
        btns.pack(fill="x")
        RoundedButton(
            btns,
            "Закрыть приложение",
            lambda: (self.destroy(), on_close_app()),
            bg_color="#FFFFFF",
            fg_color=TEXT,
            border_color=BORDER,
            hover_color="#F3F4F6",
            width=s(165),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 9),
        ).pack(side="left")
        RoundedButton(
            btns,
            "Повторить",
            lambda: (self.destroy(), on_retry()),
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(120),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 10, "bold"),
        ).pack(side="right")


class UIOtkazVDostupe(_ModalOverlay):
    """Экран UI_ОтказВДоступе (макет 10.10, Рисунок 27)."""

    def __init__(self, app: "GlavnoeOknoUI", tekst: str, on_ok: Callable[[], None]) -> None:
        s = app.s
        super().__init__(app, width=s(430))
        body = tk.Frame(self.card, bg=CARD_BG, padx=s(26), pady=s(24))
        body.pack(fill="both", expand=True)

        row = tk.Frame(body, bg=CARD_BG)
        row.pack(fill="x")
        icon = draw_vector_icon(
            row, "lock", size=s(36), color="#DC2626", bg_color=CARD_BG, badge_bg="#FCE7E7"
        )
        icon.pack(side="left", anchor="n", padx=(0, s(14)))

        txt_col = tk.Frame(row, bg=CARD_BG)
        txt_col.pack(side="left", fill="x", expand=True)
        tk.Label(
            txt_col, text="Нет доступа", font=("Segoe UI", 13, "bold"), bg=CARD_BG, fg=TEXT
        ).pack(anchor="w")
        tk.Label(
            txt_col,
            text=tekst,
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=MUTED,
            wraplength=s(310),
            justify="left",
        ).pack(anchor="w", pady=(s(6), 0))

        foot = tk.Frame(body, bg=CARD_BG)
        foot.pack(fill="x", pady=(s(18), 0))
        RoundedButton(
            foot,
            "Понятно",
            lambda: (self.destroy(), on_ok()),
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(105),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 10, "bold"),
        ).pack(side="right")


class UIDostup(_ModalOverlay, IPredstavlenieDostupa):
    """Окно управления доступом UI_Доступ (макет 10.5, Рисунок 22, A.3)."""

    def __init__(
        self,
        app: "GlavnoeOknoUI",
        dokument: Dokument,
        on_close: Callable[[], None],
    ) -> None:
        s = app.s
        super().__init__(app, width=s(580))
        self._app = app
        self._dokument = dokument
        self._on_close = on_close
        self._dostup = app.dostup

        self._build_ui()
        self.pokazat_uchastnikov(self._dostup.poluchit_uchastnikov(self._dokument))

    def _build_ui(self) -> None:
        s = self._app.s
        root = tk.Frame(self.card, bg=CARD_BG, padx=s(26), pady=s(22))
        root.pack(fill="both", expand=True)

        hdr = tk.Frame(root, bg=CARD_BG)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="Совместный доступ", font=("Segoe UI", 14, "bold"), bg=CARD_BG, fg=TEXT
        ).pack(side="left")
        close_lbl = tk.Label(
            hdr, text="✕", font=("Segoe UI", 12), bg=CARD_BG, fg=MUTED, cursor="hand2"
        )
        close_lbl.pack(side="right")
        close_lbl.bind("<Button-1>", lambda _e: self._close())

        tk.Label(
            root, text=self._dokument.nazvanie, font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
        ).pack(anchor="w", pady=(s(2), s(16)))

        tk.Label(
            root, text="Пригласить", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
        ).pack(anchor="w", pady=(0, s(6)))

        inv_row = tk.Frame(root, bg=CARD_BG)
        inv_row.pack(fill="x", pady=(0, s(18)))

        self._email_var = tk.StringVar(value="")
        self._email_entry = RoundedEntry(
            inv_row,
            self._email_var,
            placeholder="email@example.com",
            width=s(240),
            height=s(38),
        )
        self._email_entry.pack(side="left", fill="x", expand=True, padx=(0, s(8)))

        self._role_var = tk.StringVar(value="Редактор")
        ttk.Combobox(
            inv_row,
            textvariable=self._role_var,
            values=["Редактор", "Комментатор", "Читатель"],
            state="readonly",
            width=13,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, s(8)))

        RoundedButton(
            inv_row,
            "Пригласить",
            self._on_invite,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(110),
            height=s(38),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        tk.Label(
            root, text="Участники", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
        ).pack(anchor="w", pady=(0, s(6)))

        self._list_frame = tk.Frame(root, bg=CARD_BG)
        self._list_frame.pack(fill="both", expand=True)

        foot = tk.Frame(root, bg=CARD_BG)
        foot.pack(fill="x", pady=(s(16), 0))
        RoundedButton(
            foot,
            "Готово",
            self._close,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(95),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right")

    def _on_invite(self) -> None:
        email = self._email_entry.get_value().strip()
        if not email:
            self.pokazat_soobshchenie("Введите email участника.")
            return
        mapping = {
            "Редактор": Rol.REDAKTOR,
            "Комментатор": Rol.KOMMENTATOR,
            "Читатель": Rol.CHITATEL,
        }
        self.priglasit_uchastnika(email, mapping[self._role_var.get()])

    def _close(self) -> None:
        self.destroy()
        self._on_close()

    def pokazat_glavnoe_okno(self) -> None:
        self._close()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("Совместный доступ", tekst, parent=self._app)

    def priglasit_uchastnika(self, email: str, rol: Rol) -> None:
        polz = self._app.seans.tekushchiy_polzovatel
        if polz is None:
            return
        inv = self._dostup.priglasit_uchastnika(self._dokument, polz, email, rol)
        self._email_entry.clear_value()
        self.pokazat_uchastnikov(self._dostup.poluchit_uchastnikov(self._dokument))
        if inv is None:
            self.pokazat_soobshchenie(
                f"Участник {email} уже в документе — роль обновлена на «{ROLE_STYLES[rol][3]}»."
            )
        else:
            self.pokazat_soobshchenie(f"Приглашение отправлено на {email}.")

    def pokazat_priglasheniya(self, priglasheniya: list[Priglashenie]) -> None:
        pass

    def prinyat_priglashenie(self, priglashenie: Priglashenie) -> None:
        pass

    def otklonit_priglashenie(self, priglashenie: Priglashenie) -> None:
        pass

    def pokazat_uchastnikov(self, uchastniki: list[Polzovatel]) -> None:
        s = self._app.s
        for w in self._list_frame.winfo_children():
            w.destroy()
        tek = self._app.seans.tekushchiy_polzovatel
        tek_rol = self._dostup.proverit_dostup(tek, self._dokument) if tek else None
        is_owner = tek_rol == Rol.VLADELETS

        label_to_rol = {
            "Редактор": Rol.REDAKTOR,
            "Комментатор": Rol.KOMMENTATOR,
            "Читатель": Rol.CHITATEL,
        }

        for u in uchastniki:
            row = tk.Frame(self._list_frame, bg=CARD_BG, pady=s(6))
            row.pack(fill="x")

            av_bg, av_fg = _avatar_colors(u)
            AvatarCircle(row, _initials(u.fio), av_bg, av_fg, size=s(34), font_size=9).pack(
                side="left", padx=(0, s(12))
            )

            info = tk.Frame(row, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info, text=u.fio, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
            ).pack(anchor="w")
            tk.Label(
                info, text=u.email, font=("Segoe UI", 8), bg=CARD_BG, fg=MUTED
            ).pack(anchor="w")

            u_rol = self._dostup.proverit_dostup(u, self._dokument) or Rol.CHITATEL
            role_label = ROLE_STYLES[u_rol][3]
            if u_rol == Rol.VLADELETS or not is_owner:
                tk.Label(
                    row, text=role_label, font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
                ).pack(side="right", padx=s(6))
            else:
                var = tk.StringVar(value=role_label)
                cb = ttk.Combobox(
                    row,
                    textvariable=var,
                    values=["Редактор", "Комментатор", "Читатель"],
                    state="readonly",
                    width=13,
                    font=("Segoe UI", 9),
                )
                cb.pack(side="right")
                cb.bind(
                    "<<ComboboxSelected>>",
                    lambda _e, user=u, v=var: self.izmenit_rol(
                        user, label_to_rol[v.get()]
                    ),
                )

        # Ожидающие приглашения (как строка m.lebedev@mail.ru · Ожидает на макете 10.5)
        for inv in self._dostup.poluchit_priglasheniya_dokumenta(self._dokument):
            if inv.status != StatusPriglasheniya.OZHIDAET:
                continue
            row = tk.Frame(self._list_frame, bg=CARD_BG, pady=s(6))
            row.pack(fill="x")
            inits = inv.email[:2].upper()
            AvatarCircle(row, inits, "#E5E7EB", "#4B5563", size=s(34), font_size=9).pack(
                side="left", padx=(0, s(12))
            )
            info = tk.Frame(row, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info, text=inv.email, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
            ).pack(anchor="w")
            tk.Label(
                info,
                text="Приглашение отправлено",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=MUTED,
            ).pack(anchor="w")
            tk.Label(
                row,
                text="• Ожидает",
                font=("Segoe UI", 8, "bold"),
                bg=WARN_BG,
                fg=WARN,
                padx=s(10),
                pady=s(4),
            ).pack(side="right")

    def izmenit_rol(self, uchastnik: Polzovatel, rol: Rol) -> None:
        tek = self._app.seans.tekushchiy_polzovatel
        if tek is None:
            return
        try:
            self._dostup.izmenit_rol(self._dokument, tek, uchastnik, rol)
            self.pokazat_uchastnikov(
                self._dostup.poluchit_uchastnikov(self._dokument)
            )
        except PermissionError as exc:
            self.pokazat_soobshchenie(str(exc))


class UIIstoriyaVersiy(tk.Frame, IPredstavlenieIstorii):
    """Экран истории версий UI_ИсторияВерсий (макет 10.6, Рисунок 23, A.3)."""

    def __init__(
        self,
        parent: tk.Misc,
        app: "GlavnoeOknoUI",
        dokument: Dokument,
        on_back_to_editor: Callable[[], None],
    ) -> None:
        super().__init__(parent, bg=BG)
        self._app = app
        self._dokument = dokument
        self._on_back = on_back_to_editor
        self._versii: list[Versiya] = []
        self._vybrannaya: Optional[Versiya] = None

        self._build_ui()
        polz = app.seans.tekushchiy_polzovatel
        if polz is not None:
            self.pokazat_versii(app.redaktor.poluchit_versii(polz, dokument))

    def _build_ui(self) -> None:
        s = self._app.s
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)

        # Левая колонка версий
        self._left = tk.Frame(
            body,
            bg=CARD_BG,
            width=s(270),
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        self._left.pack(side="left", fill="y")
        self._left.pack_propagate(False)

        lhdr = tk.Frame(self._left, bg=CARD_BG, padx=s(18), pady=s(16))
        lhdr.pack(fill="x")
        tk.Label(
            lhdr, text="История версий", font=("Segoe UI", 11, "bold"), bg=CARD_BG, fg=TEXT
        ).pack(side="left")
        tk.Frame(self._left, bg=DIVIDER, height=1).pack(fill="x")

        self._list_box = tk.Frame(self._left, bg=CARD_BG, padx=s(10), pady=s(10))
        self._list_box.pack(fill="both", expand=True)

        # Правая часть: предпросмотр с diff
        right = tk.Frame(body, bg=BG, padx=s(28), pady=s(20))
        right.pack(side="left", fill="both", expand=True)

        rhdr = tk.Frame(right, bg=BG)
        rhdr.pack(fill="x", pady=(0, s(14)))
        meta_col = tk.Frame(rhdr, bg=BG)
        meta_col.pack(side="left")
        self._ver_title = tk.Label(
            meta_col, text="Версия", font=("Segoe UI", 12, "bold"), bg=BG, fg=TEXT
        )
        self._ver_title.pack(anchor="w")
        self._ver_meta = tk.Label(
            meta_col, text="", font=("Segoe UI", 9), bg=BG, fg=MUTED
        )
        self._ver_meta.pack(anchor="w")

        RoundedButton(
            rhdr,
            "↺  Восстановить",
            lambda: (
                self.vosstanovit_versiyu(self._vybrannaya)
                if self._vybrannaya is not None
                else None
            ),
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(145),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right")

        paper = tk.Frame(
            right,
            bg=CARD_BG,
            padx=s(32),
            pady=s(28),
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        paper.pack(fill="both", expand=True)

        tk.Label(
            paper,
            text=self._dokument.nazvanie,
            font=("Segoe UI", 16, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(anchor="w", pady=(0, s(14)))

        self._preview_text = tk.Text(
            paper,
            wrap="word",
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self._preview_text.pack(fill="both", expand=True)
        self._preview_text.tag_configure("added", background="#DCFCE7", foreground="#166534")
        self._preview_text.tag_configure(
            "deleted", background="#FEE2E2", foreground="#B91C1C", overstrike=True
        )
        self._preview_text.configure(state="disabled")

        legend = tk.Frame(paper, bg=CARD_BG)
        legend.pack(fill="x", pady=(s(14), 0))
        tk.Label(
            legend,
            text="• Добавлено",
            font=("Segoe UI", 8, "bold"),
            bg="#DCFCE7",
            fg="#166534",
            padx=s(8),
            pady=s(3),
        ).pack(side="left", padx=(0, s(8)))
        tk.Label(
            legend,
            text="• Удалено",
            font=("Segoe UI", 8, "bold"),
            bg="#FEE2E2",
            fg="#B91C1C",
            padx=s(8),
            pady=s(3),
        ).pack(side="left", padx=(0, s(10)))
        self._diff_lbl = tk.Label(
            legend, text="", font=("Segoe UI", 8), bg=CARD_BG, fg=MUTED
        )
        self._diff_lbl.pack(side="left")

    def _select_version(self, v: Versiya) -> None:
        self._vybrannaya = v
        self._ver_title.configure(text=f"Версия {v.nomer}")
        self._ver_meta.configure(text=f"{v.avtor.fio} · {_format_rel(v.data_sozdaniya)}")

        idx = self._versii.index(v)
        prev_v = self._versii[idx + 1] if idx + 1 < len(self._versii) else None

        self._preview_text.configure(state="normal")
        self._preview_text.delete("1.0", "end")
        if prev_v is None:
            self._preview_text.insert("1.0", v.soderzhimoe)
            self._diff_lbl.configure(text="первая зафиксированная версия")
        else:
            old_words = prev_v.soderzhimoe.split(" ")
            new_words = v.soderzhimoe.split(" ")
            sm = difflib.SequenceMatcher(None, old_words, new_words)
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    self._preview_text.insert("end", " ".join(new_words[j1:j2]) + " ")
                elif tag == "insert":
                    self._preview_text.insert(
                        "end", " ".join(new_words[j1:j2]) + " ", "added"
                    )
                elif tag == "delete":
                    self._preview_text.insert(
                        "end", " ".join(old_words[i1:i2]) + " ", "deleted"
                    )
                elif tag == "replace":
                    self._preview_text.insert(
                        "end", " ".join(old_words[i1:i2]) + " ", "deleted"
                    )
                    self._preview_text.insert(
                        "end", " ".join(new_words[j1:j2]) + " ", "added"
                    )
            self._diff_lbl.configure(text=f"по сравнению с версией {prev_v.nomer}")
        self._preview_text.configure(state="disabled")
        self._render_list()

    def _render_list(self) -> None:
        s = self._app.s
        for w in self._list_box.winfo_children():
            w.destroy()
        for idx, v in enumerate(self._versii):
            selected = (
                self._vybrannaya is not None
                and v.id_versii == self._vybrannaya.id_versii
            )
            bg_c = ACCENT if selected else CARD_BG
            fg_c = "#FFFFFF" if selected else TEXT
            sub_c = "#D1D5DB" if selected else MUTED

            card = tk.Frame(self._list_box, bg=bg_c, padx=s(12), pady=s(10), cursor="hand2")
            card.pack(fill="x", pady=s(2))

            top_row = tk.Frame(card, bg=bg_c)
            top_row.pack(fill="x")
            l1 = tk.Label(
                top_row, text=f"Версия {v.nomer}", font=("Segoe UI", 10, "bold"), bg=bg_c, fg=fg_c
            )
            l1.pack(side="left")

            if idx == 0:
                pill_bg = "#3E5D55" if selected else "#EAECE7"
                pill_fg = "#FFFFFF" if selected else ACCENT
                l_tag = tk.Label(
                    top_row,
                    text="• Текущая",
                    font=("Segoe UI", 8),
                    bg=pill_bg,
                    fg=pill_fg,
                    padx=s(7),
                    pady=s(1),
                )
                l_tag.pack(side="right")

            l2 = tk.Label(
                card,
                text=f"{v.avtor.fio} · {_format_rel(v.data_sozdaniya)}",
                font=("Segoe UI", 8),
                bg=bg_c,
                fg=sub_c,
            )
            l2.pack(anchor="w", pady=(s(2), 0))

            for w in (card, top_row, l1, l2):
                w.bind("<Button-1>", lambda _e, ver=v: self._select_version(ver))

    def pokazat_glavnoe_okno(self) -> None:
        self._app.pokazat_glavnoe_okno()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("История версий", tekst, parent=self._app)

    def pokazat_versii(self, versii: list[Versiya]) -> None:
        self._versii = versii
        if versii:
            self._select_version(versii[0])
        else:
            self._render_list()

    def vosstanovit_versiyu(self, versiya: Versiya) -> None:
        polz = self._app.seans.tekushchiy_polzovatel
        if polz is None:
            return
        res = self._app.redaktor.vosstanovit_versiyu(polz, self._dokument, versiya)
        if res.prinyata:
            self.pokazat_soobshchenie(
                f"Восстановлена версия {versiya.nomer} (новая версия {res.obnovlennaya_versiya.nomer})."
            )
            self._on_back()
        else:
            self.pokazat_soobshchenie(res.soobshchenie_ob_otkaze)


class GlavnoeOknoUI(
    tk.Tk,
    IPredstavlenieUchetnoyZapisi,
    IPredstavlenieSpiskaDokumentov,
    IPredstavlenieRedaktora,
    IPredstavlenieKommentariev,
    IPredstavlenieUvedomleniy,
    IPredstavlenieAdministrirovaniya,
):
    """Главное окно приложения <<UI>>, реализующее интерфейсы представления A.3."""

    def __init__(
        self,
        seans: KontekstSeansa,
        redaktor: RedaktorDokumentov,
        dostup: KontrollerDostupa,
        istoriya: KontrollerIstorii,
        kommentarii: KontrollerKommentariev,
        uvedomleniya: KontrollerUvedomleniy,
        uchetnye_zapisi: KontrollerUchetnykhZapisey,
        khranilishche_dokumentov: KhranilishcheDokumentov,
    ) -> None:
        enable_dpi_awareness()
        super().__init__()
        self._scale = get_dpi_scale(self)

        self.seans = seans
        self.redaktor = redaktor
        self.dostup = dostup
        self.istoriya = istoriya
        self.kommentarii = kommentarii
        self.uvedomleniya = uvedomleniya
        self.uchetnye_zapisi = uchetnye_zapisi
        self._khranilishche_dokumentov = khranilishche_dokumentov

        self.title("СоДок — Платформа для совместного редактирования документов")
        self.geometry(f"{self.s(1140)}x{self.s(740)}")
        self.minsize(self.s(940), self.s(620))
        self.configure(bg=BG)

        self._container = tk.Frame(self, bg=BG)
        self._container.pack(fill="both", expand=True)

        self._tekushchiy_razdel = "docs"
        self._uved_filter = "all"
        self._poisk_var = tk.StringVar()
        self._admin_poisk_var = tk.StringVar()
        self._sort_by_name = False
        self._comments_visible = True
        self._history_mode = False
        self._reply_to: Optional[Kommentariy] = None
        self._tekushchiy_rezultat: Optional[RezultatOtkrytiya] = None
        self._editor_text: Optional[tk.Text] = None

        self.pokazat_vkhod()

    def s(self, px: float) -> int:
        return int(round(px * self._scale))

    def _clear(self) -> None:
        for w in self._container.winfo_children():
            w.destroy()

    # ------------------------------------------------------------------
    # IПредставление
    # ------------------------------------------------------------------
    def pokazat_glavnoe_okno(self) -> None:
        self._history_mode = False
        self._tekushchiy_razdel = "docs"
        self._render_main_shell()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("СоДок", tekst, parent=self)

    # ------------------------------------------------------------------
    # UI_Вход и UI_Регистрация (макеты 10.1, 10.2 — Рисунки 18, 19)
    # ------------------------------------------------------------------
    def _build_auth_header(self, parent: tk.Misc, title: str, subtitle: str, active_tab: str) -> None:
        s = self.s
        logo = draw_vector_icon(
            parent, "doc", size=s(46), color="#FFFFFF", bg_color=BG, badge_bg=ACCENT
        )
        logo.pack(pady=(0, s(12)))
        tk.Label(parent, text=title, font=("Segoe UI", 22, "bold"), bg=BG, fg=TEXT).pack()
        tk.Label(
            parent, text=subtitle, font=("Segoe UI", 9), bg=BG, fg=MUTED
        ).pack(pady=(s(2), s(18)))

        tabs = tk.Frame(parent, bg=BG)
        tabs.pack(pady=(0, s(18)))

        for key, lbl_txt, cmd in [
            ("login", "Вход", self.pokazat_vkhod),
            ("reg", "Регистрация", self.pokazat_registratsiyu),
        ]:
            col = tk.Frame(tabs, bg=BG)
            col.pack(side="left", padx=s(12))
            is_act = active_tab == key
            lbl = tk.Label(
                col,
                text=lbl_txt,
                font=("Segoe UI", 10, "bold" if is_act else "normal"),
                bg=BG,
                fg=TEXT if is_act else LIGHT_MUTED,
                cursor="hand2" if not is_act else "arrow",
            )
            lbl.pack(pady=(0, s(4)))
            tk.Frame(col, bg=ACCENT if is_act else BG, height=s(2), width=s(44)).pack(fill="x")
            if not is_act:
                lbl.bind("<Button-1>", lambda _e, fn=cmd: fn())

    def pokazat_vkhod(self) -> None:
        s = self.s
        self._clear()
        outer = tk.Frame(self._container, bg=BG)
        outer.pack(fill="both", expand=True)

        box = tk.Frame(outer, bg=BG)
        box.place(relx=0.5, rely=0.48, anchor="center", width=s(350))

        self._build_auth_header(
            box, "Вход", "Совместная работа над документами", active_tab="login"
        )

        email_var = tk.StringVar(value="anna.ivanova@mail.ru")
        pass_var = tk.StringVar(value="12345678")

        e_email = RoundedEntry(
            box, email_var, placeholder="email@example.com", width=s(340), height=s(42)
        )
        e_email.pack(fill="x", pady=(0, s(10)))
        e_pass = RoundedEntry(
            box,
            pass_var,
            placeholder="Пароль",
            show="•",
            width=s(340),
            height=s(42),
            on_submit=lambda: self.voyti(e_email.get_value(), e_pass.get_value()),
        )
        e_pass.pack(fill="x", pady=(0, s(14)))

        RoundedButton(
            box,
            "Войти",
            lambda: self.voyti(e_email.get_value(), e_pass.get_value()),
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(340),
            height=s(42),
            radius=s(10),
            font=("Segoe UI", 10, "bold"),
        ).pack(fill="x")

        forgot = tk.Label(
            box,
            text="Забыли пароль?",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
            cursor="hand2",
        )
        forgot.pack(pady=(s(12), 0))
        forgot.bind(
            "<Button-1>",
            lambda _e: self.pokazat_soobshchenie(
                "Инструкция по восстановлению пароля отправлена через SMTPОтправитель."
            ),
        )

    def pokazat_registratsiyu(self) -> None:
        s = self.s
        self._clear()
        outer = tk.Frame(self._container, bg=BG)
        outer.pack(fill="both", expand=True)

        box = tk.Frame(outer, bg=BG)
        box.place(relx=0.5, rely=0.48, anchor="center", width=s(350))

        self._build_auth_header(
            box,
            "Регистрация",
            "Создайте аккаунт, чтобы начать работу",
            active_tab="reg",
        )

        fio_var = tk.StringVar()
        email_var = tk.StringVar()
        pass_var = tk.StringVar()

        e_fio = RoundedEntry(
            box, fio_var, placeholder="Иванова Анна Сергеевна", width=s(340), height=s(42)
        )
        e_fio.pack(fill="x", pady=(0, s(10)))
        e_email = RoundedEntry(
            box, email_var, placeholder="anna.ivanova@mail.ru", width=s(340), height=s(42)
        )
        e_email.pack(fill="x", pady=(0, s(10)))
        e_pass = RoundedEntry(
            box,
            pass_var,
            placeholder="Пароль (не менее 8 символов)",
            show="•",
            width=s(340),
            height=s(42),
            on_submit=lambda: self.zaregistrirovatsya(
                e_email.get_value(), e_fio.get_value(), e_pass.get_value()
            ),
        )
        e_pass.pack(fill="x", pady=(0, s(14)))

        RoundedButton(
            box,
            "Создать аккаунт",
            lambda: self.zaregistrirovatsya(
                e_email.get_value(), e_fio.get_value(), e_pass.get_value()
            ),
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(340),
            height=s(42),
            radius=s(10),
            font=("Segoe UI", 10, "bold"),
        ).pack(fill="x")

        back_row = tk.Frame(box, bg=BG)
        back_row.pack(pady=(s(12), 0))
        tk.Label(
            back_row, text="Уже есть аккаунт? ", font=("Segoe UI", 9), bg=BG, fg=MUTED
        ).pack(side="left")
        login_link = tk.Label(
            back_row,
            text="Войти",
            font=("Segoe UI", 9, "bold"),
            bg=BG,
            fg=ACCENT,
            cursor="hand2",
        )
        login_link.pack(side="left")
        login_link.bind("<Button-1>", lambda _e: self.pokazat_vkhod())

    # ------------------------------------------------------------------
    # IПредставлениеУчётнойЗаписи
    # ------------------------------------------------------------------
    def zaregistrirovatsya(self, email: str, fio: str, parol: str) -> None:
        try:
            polz = self.uchetnye_zapisi.zaregistrirovat(email, fio, parol)
        except (ValueError, PermissionError) as exc:
            UIOshibka(
                self,
                str(exc),
                on_retry=self.pokazat_registratsiyu,
                on_close_app=self.destroy,
            )
            return
        self.seans.tekushchiy_polzovatel = polz
        self.uvedomleniya.podpisat(polz, self)
        self.pokazat_glavnoe_okno()

    def voyti(self, email: str, parol: str) -> None:
        try:
            polz = self.uchetnye_zapisi.avtorizovat(email, parol)
        except (ValueError, PermissionError) as exc:
            UIOshibka(
                self,
                str(exc),
                on_retry=self.pokazat_vkhod,
                on_close_app=self.destroy,
            )
            return
        self.seans.tekushchiy_polzovatel = polz
        self.uvedomleniya.podpisat(polz, self)
        self.pokazat_glavnoe_okno()

    def vyyti(self) -> None:
        if self.seans.tekushchiy_polzovatel is not None:
            self.uvedomleniya.otpisat(self.seans.tekushchiy_polzovatel)
        self.seans.tekushchiy_polzovatel = None
        self.seans.otkrytyy_dokument = None
        self.pokazat_vkhod()

    # ------------------------------------------------------------------
    # Оболочка UI_ГлавноеМеню (макеты 10.3, 10.7, 10.8, 10.9)
    # ------------------------------------------------------------------
    def _render_main_shell(self) -> None:
        s = self.s
        self._clear()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            self.pokazat_vkhod()
            return

        # Верхняя панель
        topbar = tk.Frame(self._container, bg=BG, height=s(58))
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tk.Frame(self._container, bg=BORDER, height=1).pack(fill="x")

        brand = tk.Frame(topbar, bg=BG)
        brand.pack(side="left", padx=s(20))
        draw_vector_icon(
            brand, "doc", size=s(28), color="#FFFFFF", bg_color=BG, badge_bg=ACCENT
        ).pack(side="left", padx=(0, s(8)))
        tk.Label(
            brand, text="СоДок", font=("Segoe UI", 12, "bold"), bg=BG, fg=TEXT
        ).pack(side="left")

        search = RoundedEntry(
            topbar,
            self._poisk_var,
            placeholder="Поиск",
            left_icon="search",
            bg_color="#EAECE7",
            border_color="#EAECE7",
            width=s(270),
            height=s(34),
            on_submit=self._refresh_current_tab,
        )
        search.pack(side="left", padx=(s(36), 0))
        self._poisk_var.trace_add("write", lambda *_a: self._on_search_change())

        unread_cnt = sum(
            1 for u in self.uvedomleniya.poluchit_uvedomleniya(polz) if not u.prochitano
        )
        pending_inv = sum(
            1
            for p in self.dostup.poluchit_priglasheniya(polz)
            if p.status == StatusPriglasheniya.OZHIDAET
        )

        right_bar = tk.Frame(topbar, bg=BG)
        right_bar.pack(side="right", padx=s(20))

        av_bg, av_fg = _avatar_colors(polz)
        AvatarCircle(
            right_bar, _initials(polz.fio), av_bg, av_fg, size=s(30), font_size=9
        ).pack(side="right")

        bell_btn = draw_vector_icon(
            right_bar,
            "bell",
            size=s(26),
            color=MUTED,
            bg_color=BG,
            dot_color="#2D6A4F" if unread_cnt else None,
        )
        bell_btn.configure(cursor="hand2")
        bell_btn.pack(side="right", padx=s(10))
        bell_btn.bind("<Button-1>", lambda _e: self._switch_tab("notifications"))

        mail_btn = draw_vector_icon(
            right_bar,
            "mail",
            size=s(26),
            color=MUTED,
            bg_color=BG,
            dot_color="#2D6A4F" if pending_inv else None,
        )
        mail_btn.configure(cursor="hand2")
        mail_btn.pack(side="right", padx=s(4))
        mail_btn.bind("<Button-1>", lambda _e: self._switch_tab("invites"))

        # Боковая панель + область контента
        body = tk.Frame(self._container, bg=BG)
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=BG, width=s(215), padx=s(14), pady=s(18))
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")

        docs_cnt = len(self.redaktor.poluchit_dokumenty(polz))
        nav_items = [
            ("docs", "doc", "Мои документы", docs_cnt),
            ("invites", "mail", "Приглашения", pending_inv),
            ("notifications", "bell", "Уведомления", unread_cnt),
        ]

        for key, icon_name, title, cnt in nav_items:
            self._build_sidebar_item(sidebar, key, icon_name, title, cnt)

        if polz.sistemnaya_rol == SistemnayaRol.ADMINISTRATOR:
            tk.Label(
                sidebar,
                text="Администрирование",
                font=("Segoe UI", 8),
                bg=BG,
                fg=LIGHT_MUTED,
            ).pack(anchor="w", padx=s(10), pady=(s(18), s(4)))
            self._build_sidebar_item(sidebar, "admin", "users", "Учётные записи", None)

        # Кнопка «Выйти» со значком двери (Рисунок 20)
        exit_row = tk.Frame(sidebar, bg=BG, padx=s(10), pady=s(8), cursor="hand2")
        exit_row.pack(side="bottom", fill="x")
        ex_icon = draw_vector_icon(exit_row, "exit", size=s(18), color=DANGER_SOFT, bg_color=BG)
        ex_icon.pack(side="left", padx=(0, s(8)))
        ex_lbl = tk.Label(
            exit_row, text="Выйти", font=("Segoe UI", 9), bg=BG, fg=DANGER_SOFT
        )
        ex_lbl.pack(side="left")
        for w in (exit_row, ex_icon, ex_lbl):
            w.bind("<Button-1>", lambda _e: self.vyyti())

        self._content = tk.Frame(body, bg=BG, padx=s(34), pady=s(24))
        self._content.pack(side="left", fill="both", expand=True)

        self._refresh_current_tab()

    def _build_sidebar_item(
        self,
        parent: tk.Misc,
        key: str,
        icon_name: str,
        title: str,
        count: Optional[int],
    ) -> None:
        s = self.s
        active = self._tekushchiy_razdel == key
        row_bg = "#E5E7E1" if active else BG
        fg = TEXT if active else MUTED

        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="x", pady=s(2))

        bar = tk.Frame(wrap, bg=ACCENT if active else BG, width=s(3))
        bar.pack(side="left", fill="y", pady=s(4))

        row = tk.Frame(wrap, bg=row_bg, padx=s(10), pady=s(8), cursor="hand2")
        row.pack(side="left", fill="x", expand=True)

        ic = draw_vector_icon(row, icon_name, size=s(18), color=fg, bg_color=row_bg)
        ic.pack(side="left", padx=(0, s(8)))
        lbl = tk.Label(
            row,
            text=title,
            font=("Segoe UI", 9, "bold" if active else "normal"),
            bg=row_bg,
            fg=fg,
        )
        lbl.pack(side="left")

        widgets = [row, ic, lbl]
        if count is not None and count > 0:
            c_lbl = tk.Label(
                row,
                text=str(count),
                font=("Segoe UI", 8, "bold" if active else "normal"),
                bg=row_bg,
                fg=MUTED,
            )
            c_lbl.pack(side="right")
            widgets.append(c_lbl)

        for w in widgets:
            w.bind("<Button-1>", lambda _e, k=key: self._switch_tab(k))

    def _on_search_change(self) -> None:
        if (
            self._tekushchiy_razdel == "docs"
            and hasattr(self, "_content")
            and self._content.winfo_exists()
        ):
            self._refresh_current_tab()

    def _switch_tab(self, key: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if key == "admin" and (
            polz is None or polz.sistemnaya_rol != SistemnayaRol.ADMINISTRATOR
        ):
            UIOtkazVDostupe(
                self,
                "Доступ к панели администрирования разрешён только администратору.",
                on_ok=self.pokazat_glavnoe_okno,
            )
            return
        self._tekushchiy_razdel = key
        self._render_main_shell()

    def _refresh_current_tab(self) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        if self._tekushchiy_razdel == "docs":
            self.pokazat_moi_dokumenty(self.redaktor.poluchit_dokumenty(polz))
        elif self._tekushchiy_razdel == "invites":
            self._render_invites_tab(self.dostup.poluchit_priglasheniya(polz))
        elif self._tekushchiy_razdel == "notifications":
            self.pokazat_uvedomleniya(self.uvedomleniya.poluchit_uvedomleniya(polz))
        elif self._tekushchiy_razdel == "admin":
            self._render_admin_tab()

    # ------------------------------------------------------------------
    # UI_МоиДокументы (макет 10.3 — Рисунок 20)
    # ------------------------------------------------------------------
    def pokazat_moi_dokumenty(self, dokumenty: list[Dokument]) -> None:
        s = self.s
        for w in self._content.winfo_children():
            w.destroy()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return

        hdr = tk.Frame(self._content, bg=BG)
        hdr.pack(fill="x", pady=(0, s(14)))
        title_col = tk.Frame(hdr, bg=BG)
        title_col.pack(side="left")
        tk.Label(
            title_col, text="Мои документы", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text=f"{len(dokumenty)} документов",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w")

        RoundedButton(
            hdr,
            "+  Новый документ",
            self._prompt_new_document,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(155),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right")

        sort_lbl = "⇅  По названию" if self._sort_by_name else "⇅  По дате"
        RoundedButton(
            hdr,
            sort_lbl,
            self._toggle_sort,
            bg_color=CARD_BG,
            fg_color=TEXT,
            border_color=BORDER,
            hover_color="#F8F8F6",
            width=s(118),
            height=s(36),
            radius=s(8),
            font=("Segoe UI", 9),
        ).pack(side="right", padx=(0, s(8)))

        # Баннер приглашений (Рисунок 20)
        pending = [
            p
            for p in self.dostup.poluchit_priglasheniya(polz)
            if p.status == StatusPriglasheniya.OZHIDAET
        ]
        if pending:
            banner = tk.Frame(
                self._content,
                bg="#F8F8F6",
                padx=s(14),
                pady=s(11),
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            banner.pack(fill="x", pady=(0, s(14)))
            draw_vector_icon(
                banner, "mail", size=s(28), color=MUTED, bg_color="#F8F8F6", badge_bg="#ECEEE8"
            ).pack(side="left", padx=(0, s(12)))
            b_txt = tk.Frame(banner, bg="#F8F8F6")
            b_txt.pack(side="left", fill="x", expand=True)
            tk.Label(
                b_txt,
                text=f"{len(pending)} новых приглашения" if len(pending) > 1 else "1 новое приглашение",
                font=("Segoe UI", 9, "bold"),
                bg="#F8F8F6",
                fg=TEXT,
            ).pack(anchor="w")
            tk.Label(
                b_txt,
                text=f"{pending[0].otpravitel.fio} приглашает вас в «{pending[0].dokument.nazvanie}»",
                font=("Segoe UI", 8),
                bg="#F8F8F6",
                fg=MUTED,
            ).pack(anchor="w")
            open_lbl = tk.Label(
                banner,
                text="Открыть",
                font=("Segoe UI", 9, "bold"),
                bg="#F8F8F6",
                fg=ACCENT,
                cursor="hand2",
            )
            open_lbl.pack(side="right", padx=s(6))
            open_lbl.bind("<Button-1>", lambda _e: self._switch_tab("invites"))

        tk.Label(
            self._content, text="Недавние", font=("Segoe UI", 8), bg=BG, fg=LIGHT_MUTED
        ).pack(anchor="w", pady=(0, s(6)))

        query = self._poisk_var.get().strip().lower()
        if query == "поиск":
            query = ""

        items = [d for d in dokumenty if query in d.nazvanie.lower()]
        # Если в поиске введён закрытый документ (например «Бюджет»), показать его для демонстрации 403
        if query:
            for d in self._khranilishche_dokumentov.poluchit_vse_dokumenty():
                if d not in items and query in d.nazvanie.lower():
                    items.append(d)

        if self._sort_by_name:
            items.sort(key=lambda d: d.nazvanie.lower())
        else:
            items.sort(key=lambda d: d.data_sozdaniya, reverse=True)

        list_card = tk.Frame(
            self._content,
            bg=CARD_BG,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        list_card.pack(fill="x")

        for idx, dok in enumerate(items):
            if idx > 0:
                tk.Frame(list_card, bg=DIVIDER, height=1).pack(fill="x")
            rol = self.dostup.proverit_dostup(polz, dok)
            row = tk.Frame(list_card, bg=CARD_BG, padx=s(16), pady=s(12), cursor="hand2")
            row.pack(fill="x")

            ic = draw_vector_icon(
                row, "doc", size=s(32), color=MUTED, bg_color=CARD_BG, badge_bg="#F3F4F1"
            )
            ic.pack(side="left", padx=(0, s(12)))

            info = tk.Frame(row, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            t_lbl = tk.Label(
                info, text=dok.nazvanie, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
            )
            t_lbl.pack(anchor="w")
            m_lbl = tk.Label(
                info,
                text=f"Изменён {_format_rel(dok.data_sozdaniya)}",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=LIGHT_MUTED,
            )
            m_lbl.pack(anchor="w")

            # Правый блок: бейдж роли, стек аватаров участников, кнопка Удалить или >
            if rol == Rol.VLADELETS:
                RoundedButton(
                    row,
                    "Удалить",
                    lambda doc_id=dok.id_dokumenta: self.udalit_dokument(doc_id),
                    bg_color=CARD_BG,
                    fg_color=DANGER_SOFT,
                    border_color="#F1D5D2",
                    hover_color="#FEF2F2",
                    width=s(88),
                    height=s(28),
                    radius=s(7),
                    font=("Segoe UI", 8, "bold"),
                    icon="🗑",
                ).pack(side="right", padx=(s(14), 0))
            else:
                chev = tk.Label(
                    row, text="›", font=("Segoe UI", 14), bg=CARD_BG, fg=LIGHT_MUTED
                )
                chev.pack(side="right", padx=(s(14), s(4)))
                chev.bind(
                    "<Button-1>", lambda _e, doc_id=dok.id_dokumenta: self.otkryt_dokument(doc_id)
                )

            # Аватары участников документа
            av_box = tk.Frame(row, bg=CARD_BG)
            av_box.pack(side="right", padx=s(12))
            for u in self.dostup.poluchit_uchastnikov(dok)[:4]:
                c_bg, c_fg = _avatar_colors(u)
                AvatarCircle(
                    av_box,
                    _initials(u.fio),
                    c_bg,
                    c_fg,
                    size=s(24),
                    font_size=7,
                    outline_color=CARD_BG,
                ).pack(side="left", padx=1)

            if rol is not None:
                pill_bg, pill_fg, _dot, r_txt = ROLE_STYLES[rol]
                tk.Label(
                    row,
                    text=f"• {r_txt}",
                    font=("Segoe UI", 8, "bold"),
                    bg=pill_bg,
                    fg=pill_fg,
                    padx=s(10),
                    pady=s(3),
                ).pack(side="right", padx=(s(10), s(6)))
            else:
                tk.Label(
                    row,
                    text="🔒 Нет доступа",
                    font=("Segoe UI", 8),
                    bg=DANGER_BG,
                    fg=DANGER,
                    padx=s(8),
                    pady=s(3),
                ).pack(side="right", padx=(s(10), s(6)))

            for w in (row, ic, info, t_lbl, m_lbl):
                w.bind(
                    "<Button-1>",
                    lambda _e, doc_id=dok.id_dokumenta: self.otkryt_dokument(doc_id),
                )

    def _toggle_sort(self) -> None:
        self._sort_by_name = not self._sort_by_name
        self._refresh_current_tab()

    def _prompt_new_document(self) -> None:
        title = simpledialog.askstring(
            "Новый документ", "Введите название документа:", parent=self
        )
        if title and title.strip():
            self.sozdat_dokument(title.strip())

    def sozdat_dokument(self, nazvanie: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        dok = self.redaktor.sozdat_dokument(polz, nazvanie)
        self.otkryt_dokument(dok.id_dokumenta)

    def udalit_dokument(self, id_dokumenta: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        res = self.redaktor.otkryt_dokument(polz, id_dokumenta)
        if res.dokument is None:
            return
        if not messagebox.askyesno(
            "Удаление", f"Удалить документ «{res.dokument.nazvanie}»?", parent=self
        ):
            return
        del_res = self.redaktor.udalit_dokument(polz, res.dokument)
        if not del_res.prinyata:
            self.pokazat_soobshchenie(del_res.soobshchenie_ob_otkaze)
        self._render_main_shell()

    def otkryt_dokument(self, id_dokumenta: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        rezultat = self.redaktor.otkryt_dokument(polz, id_dokumenta)
        if not rezultat.dostup_razreshen:
            UIOtkazVDostupe(
                self,
                rezultat.soobshchenie_ob_otkaze,
                on_ok=self.pokazat_glavnoe_okno,
            )
            return
        self._history_mode = False
        self.seans.otkrytyy_dokument = rezultat.dokument
        self.pokazat_dokument(rezultat)

    # ------------------------------------------------------------------
    # UI_Редактор + UI_Комментарии + UI_ИсторияВерсий (Рисунки 21, 23)
    # ------------------------------------------------------------------
    def _build_editor_topbar(self, dok: Dokument, ver_num: int) -> None:
        s = self.s
        top = tk.Frame(self._container, bg="#F8F8F6", height=s(56))
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Frame(self._container, bg=BORDER, height=1).pack(fill="x")

        back_lbl = tk.Label(
            top,
            text="‹  Документы",
            font=("Segoe UI", 10),
            bg="#F8F8F6",
            fg=MUTED,
            cursor="hand2",
        )
        back_lbl.pack(side="left", padx=s(18))
        back_lbl.bind("<Button-1>", lambda _e: self.pokazat_glavnoe_okno())

        center = tk.Frame(top, bg="#F8F8F6")
        center.place(relx=0.45, rely=0.5, anchor="center")
        tk.Label(
            center, text=dok.nazvanie, font=("Segoe UI", 10, "bold"), bg="#F8F8F6", fg=TEXT
        ).pack()
        tk.Label(
            center,
            text=f"Сохранено · версия {ver_num}",
            font=("Segoe UI", 8),
            bg="#F8F8F6",
            fg=LIGHT_MUTED,
        ).pack()

        right = tk.Frame(top, bg="#F8F8F6")
        right.pack(side="right", padx=s(16))

        RoundedButton(
            right,
            "Доступ",
            self._open_access_dialog,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(88),
            height=s(32),
            radius=s(8),
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right", padx=(s(8), 0))

        cmt_btn = draw_vector_icon(
            right,
            "chat",
            size=s(30),
            color=ACCENT if (self._comments_visible and not self._history_mode) else MUTED,
            bg_color="#F8F8F6",
            badge_bg="#E5E7E1" if (self._comments_visible and not self._history_mode) else "#FFFFFF",
        )
        cmt_btn.configure(cursor="hand2")
        cmt_btn.pack(side="right", padx=s(4))
        cmt_btn.bind("<Button-1>", lambda _e: self._toggle_comments_panel())

        hist_btn = draw_vector_icon(
            right,
            "clock",
            size=s(30),
            color=ACCENT if self._history_mode else MUTED,
            bg_color="#F8F8F6",
            badge_bg="#E5E7E1" if self._history_mode else "#FFFFFF",
        )
        hist_btn.configure(cursor="hand2")
        hist_btn.pack(side="right", padx=s(4))
        hist_btn.bind("<Button-1>", lambda _e: self._toggle_history_mode())

        av_box = tk.Frame(right, bg="#F8F8F6")
        av_box.pack(side="right", padx=s(10))
        for u in self.dostup.poluchit_uchastnikov(dok)[:3]:
            c_bg, c_fg = _avatar_colors(u)
            AvatarCircle(
                av_box, _initials(u.fio), c_bg, c_fg, size=s(26), font_size=8, outline_color="#F8F8F6"
            ).pack(side="left", padx=1)

    def pokazat_dokument(self, rezultat: RezultatOtkrytiya) -> None:
        s = self.s
        self._clear()
        self._tekushchiy_rezultat = rezultat
        dok = rezultat.dokument
        if dok is None:
            self.pokazat_glavnoe_okno()
            return

        polz = self.seans.tekushchiy_polzovatel
        versii = self.redaktor.poluchit_versii(polz, dok) if polz else []
        ver_num = versii[0].nomer if versii else 1

        self._build_editor_topbar(dok, ver_num)

        if self._history_mode:
            hist_view = UIIstoriyaVersiy(
                self._container,
                self,
                dok,
                on_back_to_editor=self._exit_history_mode,
            )
            hist_view.pack(fill="both", expand=True)
            return

        # Центрированная панель форматирования (Рисунок 21)
        tb_wrap = tk.Frame(self._container, bg=BG, pady=s(10))
        tb_wrap.pack(fill="x")
        tb = tk.Frame(
            tb_wrap,
            bg=CARD_BG,
            padx=s(14),
            pady=s(6),
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        tb.pack()

        tk.Label(
            tb, text="Основной текст", font=("Segoe UI", 9), bg=CARD_BG, fg=TEXT
        ).pack(side="left", padx=(0, s(10)))
        tk.Frame(tb, bg=BORDER, width=1, height=s(16)).pack(side="left", padx=s(4))
        for fmt, tag_name in [("B", "bold"), ("I", "italic"), ("U", "underline"), ("S", "overstrike")]:
            f_lbl = tk.Label(
                tb,
                text=fmt,
                font=("Segoe UI", 9, "bold" if fmt == "B" else "normal"),
                bg=CARD_BG,
                fg=TEXT,
                padx=s(7),
                cursor="hand2",
            )
            f_lbl.pack(side="left")
            f_lbl.bind("<Button-1>", lambda _e, t=tag_name: self._apply_format(t))

        tk.Frame(tb, bg=BORDER, width=1, height=s(16)).pack(side="left", padx=s(6))
        tk.Label(
            tb, text="• Список   1. Список", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
        ).pack(side="left", padx=s(4))
        tk.Frame(tb, bg=BORDER, width=1, height=s(16)).pack(side="left", padx=s(6))

        cmt_act = tk.Label(
            tb,
            text="💬 Комментарий",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=TEXT,
            padx=s(6),
            cursor="hand2",
        )
        cmt_act.pack(side="left")
        cmt_act.bind("<Button-1>", lambda _e: self._focus_comment_input())

        RoundedButton(
            tb,
            "Сохранить правку",
            self._save_editor_changes,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(128),
            height=s(28),
            radius=s(6),
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(s(10), 0))

        # Тело редактора + правая панель комментариев
        body = tk.Frame(self._container, bg=BG, padx=s(20), pady=s(4))
        body.pack(fill="both", expand=True)

        paper_outer = tk.Frame(body, bg=BG)
        paper_outer.pack(side="left", fill="both", expand=True)

        paper = tk.Frame(
            paper_outer,
            bg=CARD_BG,
            padx=s(40),
            pady=s(34),
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        paper.pack(fill="both", expand=True, padx=(s(18), s(14)), pady=(0, s(12)))

        tk.Label(
            paper,
            text=dok.nazvanie,
            font=("Segoe UI", 18, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(anchor="w", pady=(0, s(14)))

        self._editor_text = tk.Text(
            paper,
            wrap="word",
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=0,
            spacing1=3,
            spacing2=2,
            undo=True,
        )
        self._editor_text.pack(fill="both", expand=True)
        self._editor_text.insert("1.0", dok.soderzhimoe)
        self._editor_text.tag_configure("bold", font=("Segoe UI", 10, "bold"))
        self._editor_text.tag_configure("italic", font=("Segoe UI", 10, "italic"))
        self._editor_text.tag_configure("underline", underline=True)
        self._editor_text.tag_configure("overstrike", overstrike=True)
        self._editor_text.tag_configure("highlight", background="#F4EDE1", underline=True)

        # Подсветка комментируемого фрагмента (как на макете 10.4)
        idx = dok.soderzhimoe.find("Сроки второго этапа")
        if idx != -1:
            start_pos = f"1.0+{idx}c"
            end_pos = f"1.0+{idx + 49}c"
            self._editor_text.tag_add("highlight", start_pos, end_pos)

        if self._comments_visible:
            self._comments_panel = tk.Frame(
                body,
                bg="#F8F8F6",
                width=s(330),
                padx=s(14),
                pady=s(14),
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            self._comments_panel.pack(side="right", fill="y", pady=(0, s(12)))
            self._comments_panel.pack_propagate(False)
            self._render_comments_panel(dok, rezultat.kommentarii)

    def _apply_format(self, tag_name: str) -> None:
        if self._editor_text is None:
            return
        try:
            start, end = self._editor_text.index("sel.first"), self._editor_text.index("sel.last")
        except tk.TclError:
            return
        if tag_name in self._editor_text.tag_names(start):
            self._editor_text.tag_remove(tag_name, start, end)
        else:
            self._editor_text.tag_add(tag_name, start, end)

    def _focus_comment_input(self) -> None:
        if not self._comments_visible:
            self._comments_visible = True
            if self._tekushchiy_rezultat is not None:
                self.pokazat_dokument(self._tekushchiy_rezultat)
        if hasattr(self, "_comment_entry"):
            self._comment_entry.entry.focus_set()

    def _toggle_comments_panel(self) -> None:
        self._history_mode = False
        self._comments_visible = not self._comments_visible
        if self._tekushchiy_rezultat is not None:
            self.pokazat_dokument(self._tekushchiy_rezultat)

    def _toggle_history_mode(self) -> None:
        self._history_mode = not self._history_mode
        if self._tekushchiy_rezultat is not None:
            self.pokazat_dokument(self._tekushchiy_rezultat)

    def _exit_history_mode(self) -> None:
        self._history_mode = False
        if self.seans.tekushchiy_polzovatel and self.seans.otkrytyy_dokument:
            res = self.redaktor.otkryt_dokument(
                self.seans.tekushchiy_polzovatel,
                self.seans.otkrytyy_dokument.id_dokumenta,
            )
            self.pokazat_dokument(res)

    def _save_editor_changes(self) -> None:
        dok = self.seans.otkrytyy_dokument
        if dok is None or self._editor_text is None:
            return
        new_text = self._editor_text.get("1.0", "end-1c")
        izmenenie = IzmenenieTeksta(
            pozitsiya=0,
            vstavlennyy_tekst=new_text,
            udaleno_simvolov=len(dok.soderzhimoe),
        )
        self.vnesti_pravku(izmenenie)

    def vnesti_pravku(self, izmenenie: IzmenenieDokumenta) -> None:
        polz = self.seans.tekushchiy_polzovatel
        dok = self.seans.otkrytyy_dokument
        if polz is None or dok is None:
            return
        rezultat = self.redaktor.sokhranit_izmenenie(polz, dok, izmenenie)
        self.pokazat_rezultat_pravki(rezultat)

    def pokazat_rezultat_pravki(self, rezultat: RezultatPravki) -> None:
        if not rezultat.prinyata:
            self.pokazat_soobshchenie(rezultat.soobshchenie_ob_otkaze)
            return
        if self._tekushchiy_rezultat is not None and self.seans.tekushchiy_polzovatel:
            updated = self.redaktor.otkryt_dokument(
                self.seans.tekushchiy_polzovatel,
                self._tekushchiy_rezultat.dokument.id_dokumenta,
            )
            self.pokazat_dokument(updated)
        self.pokazat_soobshchenie(
            f"Правка сохранена (версия {rezultat.obnovlennaya_versiya.nomer})."
        )

    def _render_comments_panel(
        self, dok: Dokument, kommentarii: list[Kommentariy]
    ) -> None:
        s = self.s
        for w in self._comments_panel.winfo_children():
            w.destroy()

        roots = [k for k in kommentarii if k.roditel is None]
        replies_map: dict[str, list[Kommentariy]] = {}
        for k in kommentarii:
            if k.roditel is not None:
                replies_map.setdefault(k.roditel.id_kommentariya, []).append(k)

        hdr = tk.Frame(self._comments_panel, bg="#F8F8F6")
        hdr.pack(fill="x", pady=(0, s(10)))
        tk.Label(
            hdr, text="Комментарии", font=("Segoe UI", 11, "bold"), bg="#F8F8F6", fg=TEXT
        ).pack(side="left")
        tk.Label(
            hdr, text=str(len(roots)), font=("Segoe UI", 9), bg="#F8F8F6", fg=MUTED
        ).pack(side="right")

        list_area = tk.Frame(self._comments_panel, bg="#F8F8F6")
        list_area.pack(fill="both", expand=True)

        for k in roots:
            card = tk.Frame(
                list_area,
                bg=CARD_BG,
                padx=s(12),
                pady=s(10),
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=s(5))

            # Цитируемый фрагмент сверху карточки (как на Рисунке 21)
            frag_txt = dok.soderzhimoe[k.fragment.nachalo : k.fragment.konets].strip()
            if frag_txt:
                quote_box = tk.Frame(card, bg="#F4F4F0", padx=s(8), pady=s(5))
                quote_box.pack(fill="x", pady=(0, s(8)))
                snippet = frag_txt[:52] + ("..." if len(frag_txt) > 52 else "")
                tk.Label(
                    quote_box,
                    text=snippet,
                    font=("Segoe UI", 8),
                    bg="#F4F4F0",
                    fg=MUTED,
                    wraplength=s(250),
                    justify="left",
                ).pack(anchor="w")

            a_row = tk.Frame(card, bg=CARD_BG)
            a_row.pack(fill="x")
            av_bg, av_fg = _avatar_colors(k.avtor)
            AvatarCircle(a_row, _initials(k.avtor.fio), av_bg, av_fg, size=s(22), font_size=7).pack(
                side="left", padx=(0, s(7))
            )
            tk.Label(
                a_row, text=k.avtor.fio, font=("Segoe UI", 9, "bold"), bg=CARD_BG, fg=TEXT
            ).pack(side="left")
            tk.Label(
                a_row,
                text=_format_rel(k.data_sozdaniya).split(", ")[-1],
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=LIGHT_MUTED,
            ).pack(side="right")

            tk.Label(
                card,
                text=k.tekst,
                font=("Segoe UI", 9),
                bg=CARD_BG,
                fg=TEXT,
                wraplength=s(265),
                justify="left",
            ).pack(anchor="w", pady=(s(5), s(4)))

            for rep in replies_map.get(k.id_kommentariya, []):
                rb = tk.Frame(card, bg=CARD_BG, padx=s(12), pady=s(4))
                rb.pack(fill="x")
                r_top = tk.Frame(rb, bg=CARD_BG)
                r_top.pack(fill="x")
                r_bg, r_fg = _avatar_colors(rep.avtor)
                AvatarCircle(
                    r_top, _initials(rep.avtor.fio), r_bg, r_fg, size=s(20), font_size=7
                ).pack(side="left", padx=(0, s(6)))
                tk.Label(
                    r_top, text=rep.avtor.fio, font=("Segoe UI", 8, "bold"), bg=CARD_BG, fg=TEXT
                ).pack(side="left")
                tk.Label(
                    r_top,
                    text=_format_rel(rep.data_sozdaniya).split(", ")[-1],
                    font=("Segoe UI", 7),
                    bg=CARD_BG,
                    fg=LIGHT_MUTED,
                ).pack(side="right")
                tk.Label(
                    rb,
                    text=rep.tekst,
                    font=("Segoe UI", 8),
                    bg=CARD_BG,
                    fg=TEXT,
                    wraplength=s(235),
                    justify="left",
                ).pack(anchor="w", pady=(s(2), 0))

            RoundedButton(
                card,
                "Ответить",
                lambda parent_c=k: self._set_reply_target(parent_c),
                bg_color="#F8F8F6",
                fg_color=MUTED,
                border_color=BORDER,
                hover_color="#ECEEE8",
                width=s(78),
                height=s(24),
                radius=s(6),
                font=("Segoe UI", 8),
            ).pack(anchor="w", pady=(s(6), 0))

        # Поле ввода комментария снизу
        bottom = tk.Frame(self._comments_panel, bg="#F8F8F6")
        bottom.pack(fill="x", side="bottom", pady=(s(10), 0))

        self._reply_lbl = tk.Label(
            bottom,
            text=(
                f"Ответ для: {self._reply_to.avtor.fio}"
                if self._reply_to is not None
                else ""
            ),
            font=("Segoe UI", 8),
            bg="#F8F8F6",
            fg=ACCENT,
        )
        if self._reply_to is not None:
            self._reply_lbl.pack(anchor="w", pady=(0, s(3)))

        inp_row = tk.Frame(bottom, bg="#F8F8F6")
        inp_row.pack(fill="x")
        self._comment_var = tk.StringVar()
        self._comment_entry = RoundedEntry(
            inp_row,
            self._comment_var,
            placeholder="Комментарий к фрагменту",
            width=s(245),
            height=s(36),
            on_submit=self._submit_comment,
        )
        self._comment_entry.pack(side="left", fill="x", expand=True, padx=(0, s(6)))
        RoundedButton(
            inp_row,
            "↑",
            self._submit_comment,
            bg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=s(36),
            height=s(36),
            radius=s(18),
            font=("Segoe UI", 11, "bold"),
        ).pack(side="right")

    def _set_reply_target(self, k: Kommentariy) -> None:
        self._reply_to = k
        if hasattr(self, "_reply_lbl"):
            self._reply_lbl.configure(text=f"Ответ для: {k.avtor.fio}")
            self._reply_lbl.pack(anchor="w", pady=(0, self.s(3)))
        if hasattr(self, "_comment_entry"):
            self._comment_entry.entry.focus_set()

    def _submit_comment(self) -> None:
        txt = self._comment_entry.get_value().strip()
        if not txt:
            return
        frag = Fragment(0, min(50, len(txt)))
        if self._editor_text is not None:
            try:
                start_i = self._editor_text.count("1.0", "sel.first", "chars")[0]
                end_i = self._editor_text.count("1.0", "sel.last", "chars")[0]
                frag = Fragment(start_i, end_i)
            except (tk.TclError, TypeError):
                pass
        self.ostavit_kommentariy(txt, frag, self._reply_to)
        self._reply_to = None

    def ostavit_kommentariy(
        self,
        tekst: str,
        fragment: Fragment,
        roditel: Optional[Kommentariy] = None,
    ) -> None:
        polz = self.seans.tekushchiy_polzovatel
        dok = self.seans.otkrytyy_dokument
        if polz is None or dok is None:
            return
        komment = self.redaktor.dobavit_kommentariy(
            polz, dok, tekst, fragment, roditel
        )
        self.pokazat_rezultat_kommentariya(komment)

    def pokazat_rezultat_kommentariya(
        self, kommentariy: Optional[Kommentariy]
    ) -> None:
        if kommentariy is None:
            self.pokazat_soobshchenie(
                "Недостаточно прав для добавления комментария (роль ЧИТАТЕЛЬ)."
            )
            return
        if self.seans.tekushchiy_polzovatel and self.seans.otkrytyy_dokument:
            res = self.redaktor.otkryt_dokument(
                self.seans.tekushchiy_polzovatel,
                self.seans.otkrytyy_dokument.id_dokumenta,
            )
            self.pokazat_dokument(res)

    def _open_access_dialog(self) -> None:
        dok = self.seans.otkrytyy_dokument
        if dok is not None:
            UIDostup(
                self,
                dok,
                on_close=lambda: (
                    self.pokazat_dokument(
                        self.redaktor.otkryt_dokument(
                            self.seans.tekushchiy_polzovatel, dok.id_dokumenta
                        )
                    )
                    if self.seans.tekushchiy_polzovatel and not self._history_mode
                    else None
                ),
            )

    # ------------------------------------------------------------------
    # UI_Приглашения (макет 10.7 — Рисунок 24)
    # ------------------------------------------------------------------
    def _render_invites_tab(self, priglasheniya: list[Priglashenie]) -> None:
        s = self.s
        for w in self._content.winfo_children():
            w.destroy()

        tk.Label(
            self._content, text="Приглашения", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT
        ).pack(anchor="w")
        tk.Label(
            self._content,
            text="Принятые документы появятся в разделе «Мои документы»",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(s(2), s(16)))

        novye = [p for p in priglasheniya if p.status == StatusPriglasheniya.OZHIDAET]
        obrabotannye = [
            p for p in priglasheniya if p.status != StatusPriglasheniya.OZHIDAET
        ]

        tk.Label(
            self._content, text="Новые", font=("Segoe UI", 8), bg=BG, fg=LIGHT_MUTED
        ).pack(anchor="w", pady=(0, s(6)))

        if not novye:
            tk.Label(
                self._content, text="Новых приглашений нет.", font=("Segoe UI", 9), bg=BG, fg=MUTED
            ).pack(anchor="w", pady=(0, s(12)))

        for p in novye:
            card = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=s(18),
                pady=s(14),
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=s(4))

            av_bg, av_fg = _avatar_colors(p.otpravitel)
            AvatarCircle(
                card, _initials(p.otpravitel.fio), av_bg, av_fg, size=s(36), font_size=9
            ).pack(side="left", anchor="n", padx=(0, s(14)))

            info = tk.Frame(card, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info, text=p.dokument.nazvanie, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
            ).pack(anchor="w")
            tk.Label(
                info,
                text=f"{p.otpravitel.fio} · {_format_rel(p.data_sozdaniya)}",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=MUTED,
            ).pack(anchor="w", pady=(0, s(6)))

            pill_bg, pill_fg, _d, r_txt = ROLE_STYLES[p.rol]
            tk.Label(
                info,
                text=f"• {r_txt}",
                font=("Segoe UI", 8, "bold"),
                bg=pill_bg,
                fg=pill_fg,
                padx=s(9),
                pady=s(2),
            ).pack(anchor="w")

            RoundedButton(
                card,
                "Принять",
                lambda inv=p: self._accept_invite(inv),
                bg_color=ACCENT,
                hover_color=ACCENT_HOVER,
                width=s(96),
                height=s(34),
                radius=s(8),
                font=("Segoe UI", 9, "bold"),
            ).pack(side="right", padx=(s(8), 0))
            RoundedButton(
                card,
                "Отклонить",
                lambda inv=p: self._decline_invite(inv),
                bg_color=CARD_BG,
                fg_color=TEXT,
                border_color=BORDER,
                hover_color="#F8F8F6",
                width=s(96),
                height=s(34),
                radius=s(8),
                font=("Segoe UI", 9),
            ).pack(side="right")

        tk.Label(
            self._content, text="Обработанные", font=("Segoe UI", 8), bg=BG, fg=LIGHT_MUTED
        ).pack(anchor="w", pady=(s(16), s(6)))

        if obrabotannye:
            proc_card = tk.Frame(
                self._content, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1
            )
            proc_card.pack(fill="x")
            for idx, p in enumerate(obrabotannye):
                if idx > 0:
                    tk.Frame(proc_card, bg=DIVIDER, height=1).pack(fill="x")
                row = tk.Frame(proc_card, bg=CARD_BG, padx=s(16), pady=s(11))
                row.pack(fill="x")
                av_bg, av_fg = _avatar_colors(p.otpravitel)
                AvatarCircle(
                    row, _initials(p.otpravitel.fio), av_bg, av_fg, size=s(28), font_size=8
                ).pack(side="left", padx=(0, s(12)))
                info = tk.Frame(row, bg=CARD_BG)
                info.pack(side="left", fill="x", expand=True)
                tk.Label(
                    info, text=p.dokument.nazvanie, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
                ).pack(anchor="w")
                tk.Label(
                    info,
                    text=f"{p.otpravitel.fio} · {ROLE_STYLES[p.rol][3]}",
                    font=("Segoe UI", 8),
                    bg=CARD_BG,
                    fg=MUTED,
                ).pack(anchor="w")
                is_acc = p.status == StatusPriglasheniya.PRINYATO
                tk.Label(
                    row,
                    text="✓ Принято" if is_acc else "Отклонено",
                    font=("Segoe UI", 8, "bold"),
                    bg=CARD_BG,
                    fg=SUCCESS if is_acc else DANGER_SOFT,
                ).pack(side="right")

    def _accept_invite(self, p: Priglashenie) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        self.dostup.prinyat_priglashenie(p, polz)
        self._render_main_shell()

    def _decline_invite(self, p: Priglashenie) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        self.dostup.otklonit_priglashenie(p, polz)
        self._render_main_shell()

    # ------------------------------------------------------------------
    # UI_Уведомления (макет 10.8 — Рисунок 25) и IПолучательУведомлений
    # ------------------------------------------------------------------
    def dostavit_uvedomlenie(self, uvedomlenie: Uvedomlenie) -> None:
        print(f"[Уведомление для {uvedomlenie.poluchatel.email}] {uvedomlenie.tekst}")

    def pokazat_uvedomleniya(self, uvedomleniya: list[Uvedomlenie]) -> None:
        s = self.s
        for w in self._content.winfo_children():
            w.destroy()

        unread_cnt = sum(1 for u in uvedomleniya if not u.prochitano)
        hdr = tk.Frame(self._content, bg=BG)
        hdr.pack(fill="x", pady=(0, s(10)))
        t_col = tk.Frame(hdr, bg=BG)
        t_col.pack(side="left")
        tk.Label(
            t_col, text="Уведомления", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT
        ).pack(anchor="w")
        tk.Label(
            t_col,
            text=f"{unread_cnt} непрочитанных",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w")

        mark_all = tk.Label(
            hdr, text="Прочитать все", font=("Segoe UI", 9), bg=BG, fg=MUTED, cursor="hand2"
        )
        mark_all.pack(side="right", anchor="s")
        mark_all.bind("<Button-1>", lambda _e: self._mark_all_read(uvedomleniya))

        tabs = tk.Frame(self._content, bg=BG)
        tabs.pack(fill="x")
        for key, lbl_txt in [
            ("all", "Все"),
            ("unread", "Непрочитанные"),
            ("comments", "Комментарии"),
            ("edits", "Правки"),
        ]:
            active = self._uved_filter == key
            col = tk.Frame(tabs, bg=BG)
            col.pack(side="left", padx=(0, s(18)))
            t = tk.Label(
                col,
                text=lbl_txt,
                font=("Segoe UI", 9, "bold" if active else "normal"),
                bg=BG,
                fg=TEXT if active else MUTED,
                cursor="hand2",
            )
            t.pack(pady=(0, s(4)))
            tk.Frame(col, bg=ACCENT if active else BG, height=2).pack(fill="x")
            t.bind("<Button-1>", lambda _e, k=key: self._set_uved_filter(k))
        tk.Frame(self._content, bg=BORDER, height=1).pack(fill="x", pady=(0, s(14)))

        items = uvedomleniya
        if self._uved_filter == "unread":
            items = [u for u in items if not u.prochitano]
        elif self._uved_filter == "comments":
            items = [u for u in items if u.tip == TipUvedomleniya.NOVYY_KOMMENTARIY]
        elif self._uved_filter == "edits":
            items = [u for u in items if u.tip == TipUvedomleniya.IZMENENIE_DOKUMENTA]

        today = date.today()
        groups = [
            ("Сегодня", [u for u in items if u.data_sozdaniya.date() == today]),
            ("Ранее", [u for u in items if u.data_sozdaniya.date() != today]),
        ]

        for group_title, group_items in groups:
            if not group_items:
                continue
            tk.Label(
                self._content, text=group_title, font=("Segoe UI", 8), bg=BG, fg=LIGHT_MUTED
            ).pack(anchor="w", pady=(s(4), s(6)))
            box = tk.Frame(
                self._content, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1
            )
            box.pack(fill="x", pady=(0, s(10)))

            for idx, u in enumerate(group_items):
                if idx > 0:
                    tk.Frame(box, bg=DIVIDER, height=1).pack(fill="x")
                row = tk.Frame(box, bg=CARD_BG, padx=s(14), pady=s(12), cursor="hand2")
                row.pack(fill="x")

                dot = tk.Label(
                    row,
                    text="•" if not u.prochitano else " ",
                    font=("Segoe UI", 12, "bold"),
                    bg=CARD_BG,
                    fg=ACCENT,
                    width=2,
                )
                dot.pack(side="left")

                ic_kind = (
                    "chat"
                    if u.tip == TipUvedomleniya.NOVYY_KOMMENTARIY
                    else ("pencil" if u.tip == TipUvedomleniya.IZMENENIE_DOKUMENTA else "mail")
                )
                ic = draw_vector_icon(
                    row, ic_kind, size=s(30), color=MUTED, bg_color=CARD_BG, badge_bg="#F3F4F1"
                )
                ic.pack(side="left", padx=(0, s(12)))

                info = tk.Frame(row, bg=CARD_BG)
                info.pack(side="left", fill="x", expand=True)
                parts = u.tekst.split(" — ", 1)
                main_txt = parts[0]
                sub_txt = (
                    f"{parts[1]} · {_format_rel(u.data_sozdaniya)}"
                    if len(parts) > 1
                    else _format_rel(u.data_sozdaniya)
                )
                t_lbl = tk.Label(
                    info,
                    text=main_txt,
                    font=("Segoe UI", 9, "bold" if not u.prochitano else "normal"),
                    bg=CARD_BG,
                    fg=TEXT,
                )
                t_lbl.pack(anchor="w")
                s_lbl = tk.Label(
                    info, text=sub_txt, font=("Segoe UI", 8), bg=CARD_BG, fg=LIGHT_MUTED
                )
                s_lbl.pack(anchor="w")

                if not u.prochitano:
                    read_lbl = tk.Label(
                        row, text="Прочитано", font=("Segoe UI", 8), bg=CARD_BG, fg=MUTED, cursor="hand2"
                    )
                    read_lbl.pack(side="right", padx=s(6))
                    read_lbl.bind(
                        "<Button-1>",
                        lambda _e, notif=u: self.otmetit_prochitannym(notif),
                    )

                for w in (row, dot, ic, info, t_lbl, s_lbl):
                    w.bind("<Button-1>", lambda _e, notif=u: self._open_notification(notif))

    def _open_notification(self, u: Uvedomlenie) -> None:
        if not u.prochitano:
            self.uvedomleniya.otmetit_prochitannym(u)
        if u.tip == TipUvedomleniya.PRIGLASHENIE and u.priglashenie is not None:
            self._switch_tab("invites")
            return
        if u.dokument is not None:
            self.otkryt_dokument(u.dokument.id_dokumenta)
        elif u.kommentariy is not None:
            self.otkryt_dokument(u.kommentariy.dokument.id_dokumenta)

    def _set_uved_filter(self, key: str) -> None:
        self._uved_filter = key
        self._refresh_current_tab()

    def _mark_all_read(self, uvedomleniya: list[Uvedomlenie]) -> None:
        for u in uvedomleniya:
            if not u.prochitano:
                self.uvedomleniya.otmetit_prochitannym(u)
        self._render_main_shell()

    def otmetit_prochitannym(self, uvedomlenie: Uvedomlenie) -> None:
        self.uvedomleniya.otmetit_prochitannym(uvedomlenie)
        self._render_main_shell()

    # ------------------------------------------------------------------
    # UI_Администрирование (макет 10.9 — Рисунок 26)
    # ------------------------------------------------------------------
    def _render_admin_tab(self) -> None:
        s = self.s
        for w in self._content.winfo_children():
            w.destroy()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        try:
            users = self.uchetnye_zapisi.poluchit_vsekh_polzovateley(polz)
        except PermissionError as exc:
            UIOtkazVDostupe(self, str(exc), on_ok=self.pokazat_glavnoe_okno)
            return

        hdr = tk.Frame(self._content, bg=BG)
        hdr.pack(fill="x", pady=(0, s(14)))
        t_col = tk.Frame(hdr, bg=BG)
        t_col.pack(side="left")
        tk.Label(
            t_col, text="Учётные записи", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT
        ).pack(anchor="w")
        tk.Label(
            t_col, text="Доступно только администратору", font=("Segoe UI", 9), bg=BG, fg=MUTED
        ).pack(anchor="w")

        email_search = RoundedEntry(
            hdr,
            self._admin_poisk_var,
            placeholder="Поиск по email",
            left_icon="search",
            bg_color="#EAECE7",
            border_color="#EAECE7",
            width=s(210),
            height=s(34),
            on_submit=self._render_admin_tab,
        )
        email_search.pack(side="right", anchor="s")

        stats = tk.Frame(self._content, bg=BG)
        stats.pack(fill="x", pady=(0, s(16)))
        blocked_cnt = sum(1 for u in users if u.zablokirovan)
        active_cnt = len(users) - blocked_cnt
        for idx, (title, val, color) in enumerate([
            ("Всего", len(users), TEXT),
            ("Активны сегодня", active_cnt, TEXT),
            ("Заблокированы", blocked_cnt, DANGER),
        ]):
            box = tk.Frame(
                stats,
                bg=CARD_BG,
                padx=s(18),
                pady=s(14),
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            box.pack(side="left", fill="x", expand=True, padx=(0, s(10) if idx < 2 else 0))
            tk.Label(box, text=title, font=("Segoe UI", 8), bg=CARD_BG, fg=MUTED).pack(
                anchor="w"
            )
            tk.Label(
                box, text=str(val), font=("Segoe UI", 18, "bold"), bg=CARD_BG, fg=color
            ).pack(anchor="w", pady=(s(2), 0))

        tk.Label(
            self._content, text="Пользователи", font=("Segoe UI", 8), bg=BG, fg=LIGHT_MUTED
        ).pack(anchor="w", pady=(0, s(6)))

        q = email_search.get_value().strip().lower()
        filtered_users = [
            u for u in users if not q or q in u.email.lower() or q in u.fio.lower()
        ]

        table = tk.Frame(
            self._content, bg=CARD_BG, highlightbackground=BORDER, highlightthickness=1
        )
        table.pack(fill="x")

        for idx, u in enumerate(filtered_users):
            if idx > 0:
                tk.Frame(table, bg=DIVIDER, height=1).pack(fill="x")
            row = tk.Frame(table, bg=CARD_BG, padx=s(16), pady=s(11))
            row.pack(fill="x")

            av_bg, av_fg = _avatar_colors(u)
            AvatarCircle(
                row, _initials(u.fio), av_bg, av_fg, size=s(34), font_size=9
            ).pack(side="left", padx=(0, s(12)))

            info = tk.Frame(row, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info, text=u.fio, font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT
            ).pack(anchor="w")
            tk.Label(
                info, text=u.email, font=("Segoe UI", 8), bg=CARD_BG, fg=MUTED
            ).pack(anchor="w")

            if u.id_polzovatelya == polz.id_polzovatelya:
                tk.Label(
                    row, text="—", font=("Segoe UI", 10), bg=CARD_BG, fg=LIGHT_MUTED, width=12
                ).pack(side="right")
            elif u.zablokirovan:
                RoundedButton(
                    row,
                    "Разблокировать",
                    lambda mail=u.email: self._unblock_user(mail),
                    bg_color=CARD_BG,
                    fg_color=TEXT,
                    border_color=BORDER,
                    hover_color="#F8F8F6",
                    width=s(120),
                    height=s(28),
                    radius=s(7),
                    font=("Segoe UI", 8, "bold"),
                ).pack(side="right")
            else:
                RoundedButton(
                    row,
                    "Заблокировать",
                    lambda mail=u.email: self.zablokirovat_polzovatelya(mail),
                    bg_color=CARD_BG,
                    fg_color=DANGER_SOFT,
                    border_color="#F1D5D2",
                    hover_color="#FEF2F2",
                    width=s(120),
                    height=s(28),
                    radius=s(7),
                    font=("Segoe UI", 8, "bold"),
                ).pack(side="right")

            tk.Label(
                row,
                text="• Заблокирован" if u.zablokirovan else "• Активен",
                font=("Segoe UI", 8, "bold"),
                bg=DANGER_BG if u.zablokirovan else "#EEF2FF",
                fg=DANGER if u.zablokirovan else "#3730A3",
                padx=s(10),
                pady=s(3),
            ).pack(side="right", padx=s(18))

            s_rol = (
                "Администратор"
                if u.sistemnaya_rol == SistemnayaRol.ADMINISTRATOR
                else "Пользователь"
            )
            tk.Label(
                row, text=s_rol, font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED, width=15
            ).pack(side="right")

    def zablokirovat_polzovatelya(self, email: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        self.uchetnye_zapisi.zablokirovat_uchetnuyu_zapis(polz, email)
        if hasattr(self, "_content") and self._content.winfo_exists():
            self._render_admin_tab()

    def _unblock_user(self, email: str) -> None:
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        self.uchetnye_zapisi.razblokirovat_uchetnuyu_zapis(polz, email)
        if hasattr(self, "_content") and self._content.winfo_exists():
            self._render_admin_tab()
