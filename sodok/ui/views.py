"""Конкретные классы пользовательского интерфейса (<<UI>>) на tkinter (раздел 10 и A.3)."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Callable, Optional

from ..controllers import (
    KontrollerDostupa,
    KontrollerIstorii,
    KontrollerKommentariev,
    KontrollerUchetnykhZapisey,
    KontrollerUvedomleniy,
    RedaktorDokumentov,
)
from ..model.data import (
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
from ..model.storage import KhranilishcheDokumentov
from .interfaces import (
    IPredstavlenie,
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

# Палитра «СоДок» по макетам из раздела 10
BG = "#F3F4F1"
SIDEBAR_BG = "#ECEEE8"
CARD_BG = "#FFFFFF"
ACCENT = "#2D4A43"
ACCENT_HOVER = "#233B35"
BORDER = "#DCDFD7"
TEXT = "#1F2937"
MUTED = "#6B7280"
DANGER = "#B91C1C"
DANGER_BG = "#FEE2E2"
SUCCESS = "#166534"
SUCCESS_BG = "#DCFCE7"
WARN = "#92400E"
WARN_BG = "#FEF3C7"

ROLE_COLORS = {
    Rol.VLADELETS: ("#DCFCE7", "#166534"),
    Rol.REDAKTOR: ("#DBEAFE", "#1E40AF"),
    Rol.KOMMENTATOR: ("#FEF3C7", "#92400E"),
    Rol.CHITATEL: ("#F3F4F6", "#4B5563"),
}


def _initials(fio: str) -> str:
    parts = [p for p in fio.split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def _format_dt(dt) -> str:
    return dt.strftime("%d.%m.%Y %H:%M")


class UIOshibka(tk.Toplevel):
    """Модальное окно UI_Ошибка (диаграмма состояний, стр. 20)."""

    def __init__(
        self,
        parent: tk.Misc,
        tekst: str,
        on_retry: Callable[[], None],
        on_close_app: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.title("Ошибка — СоДок")
        self.geometry("420x210")
        self.configure(bg=CARD_BG)
        self.resizable(False, False)
        self.transient(parent)

        body = tk.Frame(self, bg=CARD_BG, padx=24, pady=20)
        body.pack(fill="both", expand=True)

        tk.Label(
            body,
            text="Ошибка входа / регистрации",
            font=("Segoe UI", 13, "bold"),
            bg=CARD_BG,
            fg=DANGER,
        ).pack(anchor="w")

        tk.Label(
            body,
            text=tekst,
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=TEXT,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(10, 18))

        btns = tk.Frame(body, bg=CARD_BG)
        btns.pack(fill="x", side="bottom")
        tk.Button(
            btns,
            text="Закрыть приложение",
            font=("Segoe UI", 9),
            bg="#E5E7EB",
            fg=TEXT,
            relief="flat",
            padx=12,
            pady=6,
            cursor="hand2",
            command=lambda: (self.destroy(), on_close_app()),
        ).pack(side="left")
        tk.Button(
            btns,
            text="Повторить",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=18,
            pady=6,
            cursor="hand2",
            command=lambda: (self.destroy(), on_retry()),
        ).pack(side="right")

        self.grab_set()


class UIOtkazVDostupe(tk.Toplevel):
    """Экран UI_ОтказВДоступе (макет 10.10, диаграмма состояний)."""

    def __init__(self, parent: tk.Misc, tekst: str, on_ok: Callable[[], None]) -> None:
        super().__init__(parent)
        self.title("Нет доступа — СоДок")
        self.geometry("430x200")
        self.configure(bg=CARD_BG)
        self.resizable(False, False)
        self.transient(parent)

        body = tk.Frame(self, bg=CARD_BG, padx=24, pady=22)
        body.pack(fill="both", expand=True)

        hdr = tk.Frame(body, bg=CARD_BG)
        hdr.pack(fill="x")
        badge = tk.Label(
            hdr,
            text="!",
            width=3,
            font=("Segoe UI", 11, "bold"),
            bg=DANGER_BG,
            fg=DANGER,
        )
        badge.pack(side="left", padx=(0, 10))
        tk.Label(
            hdr,
            text="Нет доступа",
            font=("Segoe UI", 13, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(side="left")

        tk.Label(
            body,
            text=tekst,
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=MUTED,
            wraplength=370,
            justify="left",
        ).pack(anchor="w", pady=(12, 18))

        tk.Button(
            body,
            text="Понятно",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=lambda: (self.destroy(), on_ok()),
        ).pack(side="right")

        self.grab_set()


class UIDostup(tk.Toplevel, IPredstavlenieDostupa):
    """Окно управления доступом UI_Доступ (макет 10.5, A.3)."""

    def __init__(
        self,
        app: "GlavnoeOknoUI",
        dokument: Dokument,
        on_close: Callable[[], None],
    ) -> None:
        super().__init__(app)
        self._app = app
        self._dokument = dokument
        self._on_close = on_close
        self._dostup = app.dostup

        self.title("Совместный доступ — СоДок")
        self.geometry("560x500")
        self.configure(bg=CARD_BG)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self._close)

        self._build_ui()
        self.pokazat_uchastnikov(self._dostup.poluchit_uchastnikov(self._dokument))
        self.grab_set()

    def _build_ui(self) -> None:
        root = tk.Frame(self, bg=CARD_BG, padx=22, pady=18)
        root.pack(fill="both", expand=True)

        tk.Label(
            root,
            text="Совместный доступ",
            font=("Segoe UI", 14, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(anchor="w")
        tk.Label(
            root,
            text=self._dokument.nazvanie,
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(2, 14))

        # Блок приглашения
        tk.Label(
            root,
            text="Пригласить по email",
            font=("Segoe UI", 9, "bold"),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(anchor="w")
        invite_row = tk.Frame(root, bg=CARD_BG)
        invite_row.pack(fill="x", pady=(4, 14))

        self._email_var = tk.StringVar(value="m.lebedev@mail.ru")
        tk.Entry(
            invite_row,
            textvariable=self._email_var,
            font=("Segoe UI", 10),
            relief="solid",
            bd=1,
        ).pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))

        self._role_var = tk.StringVar(value=Rol.REDAKTOR.value)
        ttk.Combobox(
            invite_row,
            textvariable=self._role_var,
            values=[Rol.REDAKTOR.value, Rol.KOMMENTATOR.value, Rol.CHITATEL.value],
            state="readonly",
            width=14,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            invite_row,
            text="Пригласить",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._on_invite,
        ).pack(side="left")

        tk.Label(
            root,
            text="Участники",
            font=("Segoe UI", 9, "bold"),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(0, 6))

        self._list_frame = tk.Frame(root, bg=CARD_BG)
        self._list_frame.pack(fill="both", expand=True)

        bottom = tk.Frame(root, bg=CARD_BG)
        bottom.pack(fill="x", pady=(12, 0))
        tk.Button(
            bottom,
            text="Готово",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=20,
            pady=6,
            cursor="hand2",
            command=self._close,
        ).pack(side="right")

    def _on_invite(self) -> None:
        email = self._email_var.get().strip()
        if not email:
            self.pokazat_soobshchenie("Введите email участника.")
            return
        rol = Rol(self._role_var.get())
        self.priglasit_uchastnika(email, rol)

    def _close(self) -> None:
        self.destroy()
        self._on_close()

    def pokazat_glavnoe_okno(self) -> None:
        self._close()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("Совместный доступ", tekst, parent=self)

    def priglasit_uchastnika(self, email: str, rol: Rol) -> None:
        polz = self._app.seans.tekushchiy_polzovatel
        if polz is None:
            return
        self._dostup.priglasit_uchastnika(self._dokument, polz, email, rol)
        self._email_var.set("")
        self.pokazat_uchastnikov(self._dostup.poluchit_uchastnikov(self._dokument))
        self.pokazat_soobshchenie(f"Приглашение отправлено на {email} ({rol.value}).")

    def pokazat_priglasheniya(self, priglasheniya: list[Priglashenie]) -> None:
        pass

    def prinyat_priglashenie(self, priglashenie: Priglashenie) -> None:
        pass

    def otklonit_priglashenie(self, priglashenie: Priglashenie) -> None:
        pass

    def pokazat_uchastnikov(self, uchastniki: list[Polzovatel]) -> None:
        for w in self._list_frame.winfo_children():
            w.destroy()
        tek = self._app.seans.tekushchiy_polzovatel
        tek_rol = self._dostup.proverit_dostup(tek, self._dokument) if tek else None
        is_owner = tek_rol == Rol.VLADELETS

        for u in uchastniki:
            row = tk.Frame(self._list_frame, bg=BG, padx=10, pady=8)
            row.pack(fill="x", pady=3)

            tk.Label(
                row,
                text=_initials(u.fio),
                width=3,
                font=("Segoe UI", 9, "bold"),
                bg=ACCENT,
                fg="#FFFFFF",
            ).pack(side="left", padx=(0, 10))

            info = tk.Frame(row, bg=BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info, text=u.fio, font=("Segoe UI", 10, "bold"), bg=BG, fg=TEXT
            ).pack(anchor="w")
            tk.Label(
                info, text=u.email, font=("Segoe UI", 8), bg=BG, fg=MUTED
            ).pack(anchor="w")

            u_rol = self._dostup.proverit_dostup(u, self._dokument) or Rol.CHITATEL
            if u_rol == Rol.VLADELETS or not is_owner:
                bg_c, fg_c = ROLE_COLORS[u_rol]
                tk.Label(
                    row,
                    text=u_rol.value,
                    font=("Segoe UI", 8, "bold"),
                    bg=bg_c,
                    fg=fg_c,
                    padx=8,
                    pady=3,
                ).pack(side="right")
            else:
                var = tk.StringVar(value=u_rol.value)
                cb = ttk.Combobox(
                    row,
                    textvariable=var,
                    values=[Rol.REDAKTOR.value, Rol.KOMMENTATOR.value, Rol.CHITATEL.value],
                    state="readonly",
                    width=14,
                )
                cb.pack(side="right")
                cb.bind(
                    "<<ComboboxSelected>>",
                    lambda _e, user=u, v=var: self.izmenit_rol(user, Rol(v.get())),
                )

        # Ожидающие приглашения по документу
        for inv in self._dostup.poluchit_priglasheniya_dokumenta(self._dokument):
            if inv.status != StatusPriglasheniya.OZHIDAET:
                continue
            row = tk.Frame(self._list_frame, bg="#F9FAFB", padx=10, pady=7)
            row.pack(fill="x", pady=3)
            tk.Label(
                row,
                text=f"{inv.email} · {inv.rol.value}",
                font=("Segoe UI", 9),
                bg="#F9FAFB",
                fg=MUTED,
            ).pack(side="left")
            tk.Label(
                row,
                text="Ожидает",
                font=("Segoe UI", 8, "bold"),
                bg=WARN_BG,
                fg=WARN,
                padx=8,
                pady=2,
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


class UIIstoriyaVersiy(tk.Toplevel, IPredstavlenieIstorii):
    """Окно истории версий UI_ИсторияВерсий (макет 10.6, A.3)."""

    def __init__(
        self,
        app: "GlavnoeOknoUI",
        dokument: Dokument,
        on_restored: Callable[[], None],
    ) -> None:
        super().__init__(app)
        self._app = app
        self._dokument = dokument
        self._on_restored = on_restored
        self._versii: list[Versiya] = []
        self._vybrannaya: Optional[Versiya] = None

        self.title(f"История версий — {dokument.nazvanie}")
        self.geometry("760x480")
        self.configure(bg=BG)
        self.transient(app)

        self._build_ui()
        polz = app.seans.tekushchiy_polzovatel
        if polz is not None:
            self.pokazat_versii(app.redaktor.poluchit_versii(polz, dokument))
        self.grab_set()

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=CARD_BG, padx=16, pady=12)
        top.pack(fill="x")
        tk.Label(
            top,
            text=f"История версий · {self._dokument.nazvanie}",
            font=("Segoe UI", 12, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(side="left")

        tk.Button(
            top,
            text="Назад",
            font=("Segoe UI", 9),
            bg="#E5E7EB",
            fg=TEXT,
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        self._restore_btn = tk.Button(
            top,
            text="Восстановить",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=14,
            pady=5,
            cursor="hand2",
            command=lambda: (
                self.vosstanovit_versiyu(self._vybrannaya)
                if self._vybrannaya is not None
                else None
            ),
        )
        self._restore_btn.pack(side="right")

        body = tk.Frame(self, bg=BG, padx=14, pady=14)
        body.pack(fill="both", expand=True)

        self._left = tk.Frame(body, bg=CARD_BG, width=250)
        self._left.pack(side="left", fill="y", padx=(0, 12))
        self._left.pack_propagate(False)

        right = tk.Frame(body, bg=CARD_BG, padx=18, pady=16)
        right.pack(side="left", fill="both", expand=True)

        self._preview_header = tk.Label(
            right,
            text="Выберите версию",
            font=("Segoe UI", 11, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        )
        self._preview_header.pack(anchor="w")

        self._preview_meta = tk.Label(
            right, text="", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED
        )
        self._preview_meta.pack(anchor="w", pady=(2, 10))

        self._preview_text = tk.Text(
            right,
            wrap="word",
            font=("Segoe UI", 10),
            bg="#FAFBF9",
            fg=TEXT,
            relief="flat",
            padx=12,
            pady=12,
        )
        self._preview_text.pack(fill="both", expand=True)
        self._preview_text.configure(state="disabled")

    def _select_version(self, v: Versiya) -> None:
        self._vybrannaya = v
        self._preview_header.configure(text=f"Версия {v.nomer}")
        self._preview_meta.configure(
            text=f"{v.avtor.fio} · {_format_dt(v.data_sozdaniya)}"
        )
        self._preview_text.configure(state="normal")
        self._preview_text.delete("1.0", "end")
        self._preview_text.insert("1.0", v.soderzhimoe)
        self._preview_text.configure(state="disabled")
        self._render_list()

    def _render_list(self) -> None:
        for w in self._left.winfo_children():
            w.destroy()
        for idx, v in enumerate(self._versii):
            selected = (
                self._vybrannaya is not None
                and v.id_versii == self._vybrannaya.id_versii
            )
            bg_c = ACCENT if selected else CARD_BG
            fg_c = "#FFFFFF" if selected else TEXT
            sub_c = "#D1D5DB" if selected else MUTED

            card = tk.Frame(self._left, bg=bg_c, padx=12, pady=10, cursor="hand2")
            card.pack(fill="x", pady=1)
            tag = " · Текущая" if idx == 0 else ""
            lbl1 = tk.Label(
                card,
                text=f"Версия {v.nomer}{tag}",
                font=("Segoe UI", 10, "bold"),
                bg=bg_c,
                fg=fg_c,
            )
            lbl1.pack(anchor="w")
            lbl2 = tk.Label(
                card,
                text=f"{v.avtor.fio} · {_format_dt(v.data_sozdaniya)}",
                font=("Segoe UI", 8),
                bg=bg_c,
                fg=sub_c,
            )
            lbl2.pack(anchor="w")
            for w in (card, lbl1, lbl2):
                w.bind("<Button-1>", lambda _e, ver=v: self._select_version(ver))

    def pokazat_glavnoe_okno(self) -> None:
        self.destroy()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("История версий", tekst, parent=self)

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
                f"Восстановлена версия {versiya.nomer} (создана новая версия {res.obnovlennaya_versiya.nomer})."
            )
            self._on_restored()
            self.destroy()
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
        super().__init__()
        self.seans = seans
        self.redaktor = redaktor
        self.dostup = dostup
        self.istoriya = istoriya
        self.kommentarii = kommentarii
        self.uvedomleniya = uvedomleniya
        self.uchetnye_zapisi = uchetnye_zapisi
        self._khranilishche_dokumentov = khranilishche_dokumentov

        self.title("СоДок — Платформа совместного редактирования документов")
        self.geometry("1120x720")
        self.minsize(920, 600)
        self.configure(bg=BG)

        self._container = tk.Frame(self, bg=BG)
        self._container.pack(fill="both", expand=True)

        self._tekushchiy_razdel = "docs"
        self._uved_filter = "all"
        self._poisk_var = tk.StringVar()
        self._sort_by_name = False
        self._comments_visible = True
        self._reply_to: Optional[Kommentariy] = None
        self._tekushchiy_rezultat: Optional[RezultatOtkrytiya] = None
        self._editor_text: Optional[tk.Text] = None

        self.pokazat_vkhod()

    def _clear(self) -> None:
        for w in self._container.winfo_children():
            w.destroy()

    # ------------------------------------------------------------------
    # Базовый интерфейс IПредставление
    # ------------------------------------------------------------------
    def pokazat_glavnoe_okno(self) -> None:
        self._tekushchiy_razdel = "docs"
        self._render_main_shell()

    def pokazat_soobshchenie(self, tekst: str) -> None:
        messagebox.showinfo("СоДок", tekst, parent=self)

    # ------------------------------------------------------------------
    # UI_Вход и UI_Регистрация (макеты 10.1, 10.2)
    # ------------------------------------------------------------------
    def pokazat_vkhod(self) -> None:
        self._clear()
        outer = tk.Frame(self._container, bg=BG)
        outer.pack(fill="both", expand=True)

        card = tk.Frame(
            outer,
            bg=CARD_BG,
            padx=36,
            pady=32,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=400)

        tk.Label(
            card, text="СоДок", font=("Segoe UI", 11, "bold"), bg=ACCENT, fg="#FFFFFF", padx=10, pady=4
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Вход", font=("Segoe UI", 20, "bold"), bg=CARD_BG, fg=TEXT
        ).pack()
        tk.Label(
            card,
            text="Совместная работа над документами",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(pady=(2, 16))

        tabs = tk.Frame(card, bg=CARD_BG)
        tabs.pack(pady=(0, 14))
        tk.Label(
            tabs,
            text="Вход",
            font=("Segoe UI", 10, "bold"),
            bg=CARD_BG,
            fg=TEXT,
            padx=12,
        ).pack(side="left")
        reg_lbl = tk.Label(
            tabs,
            text="Регистрация",
            font=("Segoe UI", 10),
            bg=CARD_BG,
            fg=MUTED,
            padx=12,
            cursor="hand2",
        )
        reg_lbl.pack(side="left")
        reg_lbl.bind("<Button-1>", lambda _e: self.pokazat_registratsiyu())

        email_var = tk.StringVar(value="anna.ivanova@mail.ru")
        pass_var = tk.StringVar(value="12345678")

        tk.Label(card, text="Email", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(
            anchor="w"
        )
        tk.Entry(card, textvariable=email_var, font=("Segoe UI", 10), relief="solid", bd=1).pack(
            fill="x", ipady=6, pady=(2, 10)
        )
        tk.Label(card, text="Пароль", font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(
            anchor="w"
        )
        tk.Entry(
            card, textvariable=pass_var, show="•", font=("Segoe UI", 10), relief="solid", bd=1
        ).pack(fill="x", ipady=6, pady=(2, 14))

        tk.Button(
            card,
            text="Войти",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            pady=8,
            cursor="hand2",
            command=lambda: self.voyti(email_var.get(), pass_var.get()),
        ).pack(fill="x")

        forgot = tk.Label(
            card,
            text="Забыли пароль?",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=MUTED,
            cursor="hand2",
        )
        forgot.pack(pady=(10, 8))
        forgot.bind(
            "<Button-1>",
            lambda _e: self.pokazat_soobshchenie(
                "Инструкция по сбросу пароля отправлена через SMTPОтправитель (демо-пароль: 12345678)."
            ),
        )

        # Быстрый выбор демо-аккаунта для проверки ролей
        demo_box = tk.Frame(card, bg="#F9FAFB", padx=10, pady=8)
        demo_box.pack(fill="x", pady=(6, 0))
        tk.Label(
            demo_box,
            text="Демо-вход (пароль 12345678):",
            font=("Segoe UI", 8, "bold"),
            bg="#F9FAFB",
            fg=MUTED,
        ).pack(anchor="w")
        for label, mail in [
            ("Админ (Анна Иванова)", "anna.ivanova@mail.ru"),
            ("Соавтор (Пётр Козлов)", "p.kozlov@mail.ru"),
            ("Заблокирован (Игорь Орлов)", "spam.orlov@mail.ru"),
        ]:
            link = tk.Label(
                demo_box,
                text=f"• {label}",
                font=("Segoe UI", 8),
                bg="#F9FAFB",
                fg=ACCENT,
                cursor="hand2",
            )
            link.pack(anchor="w")
            link.bind("<Button-1>", lambda _e, m=mail: email_var.set(m))

    def pokazat_registratsiyu(self) -> None:
        self._clear()
        outer = tk.Frame(self._container, bg=BG)
        outer.pack(fill="both", expand=True)

        card = tk.Frame(
            outer,
            bg=CARD_BG,
            padx=36,
            pady=30,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=400)

        tk.Label(
            card, text="СоДок", font=("Segoe UI", 11, "bold"), bg=ACCENT, fg="#FFFFFF", padx=10, pady=4
        ).pack(pady=(0, 8))
        tk.Label(
            card, text="Регистрация", font=("Segoe UI", 20, "bold"), bg=CARD_BG, fg=TEXT
        ).pack()
        tk.Label(
            card,
            text="Создайте аккаунт, чтобы начать работу",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=MUTED,
        ).pack(pady=(2, 16))

        tabs = tk.Frame(card, bg=CARD_BG)
        tabs.pack(pady=(0, 14))
        login_lbl = tk.Label(
            tabs, text="Вход", font=("Segoe UI", 10), bg=CARD_BG, fg=MUTED, padx=12, cursor="hand2"
        )
        login_lbl.pack(side="left")
        login_lbl.bind("<Button-1>", lambda _e: self.pokazat_vkhod())
        tk.Label(
            tabs, text="Регистрация", font=("Segoe UI", 10, "bold"), bg=CARD_BG, fg=TEXT, padx=12
        ).pack(side="left")

        fio_var = tk.StringVar()
        email_var = tk.StringVar()
        pass_var = tk.StringVar()

        for lbl, var, hide in [
            ("ФИО", fio_var, False),
            ("Email", email_var, False),
            ("Пароль (не менее 4 символов)", pass_var, True),
        ]:
            tk.Label(card, text=lbl, font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(
                anchor="w"
            )
            tk.Entry(
                card,
                textvariable=var,
                show="•" if hide else "",
                font=("Segoe UI", 10),
                relief="solid",
                bd=1,
            ).pack(fill="x", ipady=6, pady=(2, 10))

        tk.Button(
            card,
            text="Создать аккаунт",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            pady=8,
            cursor="hand2",
            command=lambda: self.zaregistrirovatsya(
                email_var.get(), fio_var.get(), pass_var.get()
            ),
        ).pack(fill="x", pady=(4, 10))

        back_lbl = tk.Label(
            card,
            text="Уже есть аккаунт? Войти",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=ACCENT,
            cursor="hand2",
        )
        back_lbl.pack()
        back_lbl.bind("<Button-1>", lambda _e: self.pokazat_vkhod())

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
    # Оболочка UI_ГлавноеМеню
    # ------------------------------------------------------------------
    def _render_main_shell(self) -> None:
        self._clear()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            self.pokazat_vkhod()
            return

        # Верхняя панель
        topbar = tk.Frame(
            self._container,
            bg=CARD_BG,
            height=54,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        tk.Label(
            topbar,
            text="СоДок",
            font=("Segoe UI", 12, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            padx=12,
            pady=4,
        ).pack(side="left", padx=18)

        search_entry = tk.Entry(
            topbar,
            textvariable=self._poisk_var,
            font=("Segoe UI", 10),
            bg=BG,
            fg=TEXT,
            relief="flat",
            width=36,
        )
        search_entry.pack(side="left", ipady=5, padx=(12, 6))
        tk.Button(
            topbar,
            text="Найти",
            font=("Segoe UI", 9),
            bg="#E5E7EB",
            fg=TEXT,
            relief="flat",
            padx=10,
            pady=4,
            cursor="hand2",
            command=self._refresh_current_tab,
        ).pack(side="left")

        tk.Label(
            topbar,
            text=f"{_initials(polz.fio)} · {polz.fio}",
            font=("Segoe UI", 9, "bold"),
            bg=SIDEBAR_BG,
            fg=TEXT,
            padx=10,
            pady=4,
        ).pack(side="right", padx=16)

        unread_cnt = sum(
            1 for u in self.uvedomleniya.poluchit_uvedomleniya(polz) if not u.prochitano
        )
        pending_inv = sum(
            1
            for p in self.dostup.poluchit_priglasheniya(polz)
            if p.status == StatusPriglasheniya.OZHIDAET
        )

        # Основная область: боковая панель + контент
        body = tk.Frame(self._container, bg=BG)
        body.pack(fill="both", expand=True)

        sidebar = tk.Frame(body, bg=SIDEBAR_BG, width=220, padx=12, pady=16)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        docs_cnt = len(self.redaktor.poluchit_dokumenty(polz))
        nav_items = [
            ("docs", f"Мои документы ({docs_cnt})"),
            ("invites", f"Приглашения ({pending_inv})"),
            ("notifications", f"Уведомления ({unread_cnt})"),
        ]
        if polz.sistemnaya_rol == SistemnayaRol.ADMINISTRATOR:
            nav_items.append(("admin", "Учётные записи"))

        for key, title in nav_items:
            active = self._tekushchiy_razdel == key
            btn = tk.Button(
                sidebar,
                text=title,
                anchor="w",
                font=("Segoe UI", 10, "bold" if active else "normal"),
                bg=CARD_BG if active else SIDEBAR_BG,
                fg=ACCENT if active else TEXT,
                relief="flat",
                padx=12,
                pady=8,
                cursor="hand2",
                command=lambda k=key: self._switch_tab(k),
            )
            btn.pack(fill="x", pady=2)

        tk.Button(
            sidebar,
            text="Выйти",
            anchor="w",
            font=("Segoe UI", 10),
            bg=SIDEBAR_BG,
            fg=DANGER,
            relief="flat",
            padx=12,
            pady=8,
            cursor="hand2",
            command=self.vyyti,
        ).pack(side="bottom", fill="x")

        self._content = tk.Frame(body, bg=BG, padx=26, pady=22)
        self._content.pack(side="left", fill="both", expand=True)

        self._refresh_current_tab()

    def _switch_tab(self, key: str) -> None:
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
    # UI_МоиДокументы (макет 10.3)
    # ------------------------------------------------------------------
    def pokazat_moi_dokumenty(self, dokumenty: list[Dokument]) -> None:
        for w in self._content.winfo_children():
            w.destroy()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return

        hdr = tk.Frame(self._content, bg=BG)
        hdr.pack(fill="x", pady=(0, 12))
        tk.Label(
            hdr, text="Мои документы", font=("Segoe UI", 18, "bold"), bg=BG, fg=TEXT
        ).pack(side="left")

        tk.Button(
            hdr,
            text="+ Новый документ",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self._prompt_new_document,
        ).pack(side="right")

        sort_lbl = "По названию" if self._sort_by_name else "По дате"
        tk.Button(
            hdr,
            text=f"Сортировка: {sort_lbl}",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=TEXT,
            relief="solid",
            bd=1,
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._toggle_sort,
        ).pack(side="right", padx=(0, 10))

        # Баннер о новых приглашениях (как на макете 10.3)
        pending = [
            p
            for p in self.dostup.poluchit_priglasheniya(polz)
            if p.status == StatusPriglasheniya.OZHIDAET
        ]
        if pending:
            banner = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=14,
                pady=10,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            banner.pack(fill="x", pady=(0, 12))
            tk.Label(
                banner,
                text=(
                    f"Новых приглашений: {len(pending)} · "
                    f"{pending[0].otpravitel.fio} приглашает в «{pending[0].dokument.nazvanie}»"
                ),
                font=("Segoe UI", 9),
                bg=CARD_BG,
                fg=TEXT,
            ).pack(side="left")
            tk.Button(
                banner,
                text="Открыть",
                font=("Segoe UI", 9, "bold"),
                bg="#E5E7EB",
                fg=TEXT,
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
                command=lambda: self._switch_tab("invites"),
            ).pack(side="right")

        query = self._poisk_var.get().strip().lower()
        filtered = [d for d in dokumenty if query in d.nazvanie.lower()]
        if self._sort_by_name:
            filtered.sort(key=lambda d: d.nazvanie.lower())
        else:
            filtered.sort(key=lambda d: d.data_sozdaniya, reverse=True)

        list_box = tk.Frame(self._content, bg=BG)
        list_box.pack(fill="both", expand=True)

        for dok in filtered:
            rol = self.dostup.proverit_dostup(polz, dok) or Rol.CHITATEL
            card = tk.Frame(
                list_box,
                bg=CARD_BG,
                padx=16,
                pady=12,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=4)

            left = tk.Frame(card, bg=CARD_BG, cursor="hand2")
            left.pack(side="left", fill="x", expand=True)
            t_lbl = tk.Label(
                left,
                text=dok.nazvanie,
                font=("Segoe UI", 11, "bold"),
                bg=CARD_BG,
                fg=TEXT,
            )
            t_lbl.pack(anchor="w")
            m_lbl = tk.Label(
                left,
                text=f"Создан {_format_dt(dok.data_sozdaniya)} · Автор: {dok.avtor.fio}",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=MUTED,
            )
            m_lbl.pack(anchor="w")
            for w in (left, t_lbl, m_lbl):
                w.bind("<Button-1>", lambda _e, doc_id=dok.id_dokumenta: self.otkryt_dokument(doc_id))

            if rol == Rol.VLADELETS:
                tk.Button(
                    card,
                    text="Удалить",
                    font=("Segoe UI", 9),
                    bg=DANGER_BG,
                    fg=DANGER,
                    relief="flat",
                    padx=10,
                    pady=4,
                    cursor="hand2",
                    command=lambda doc_id=dok.id_dokumenta: self.udalit_dokument(doc_id),
                ).pack(side="right", padx=(8, 0))

            tk.Button(
                card,
                text="Открыть",
                font=("Segoe UI", 9, "bold"),
                bg=ACCENT,
                fg="#FFFFFF",
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
                command=lambda doc_id=dok.id_dokumenta: self.otkryt_dokument(doc_id),
            ).pack(side="right", padx=(8, 0))

            bg_c, fg_c = ROLE_COLORS[rol]
            tk.Label(
                card,
                text=rol.value,
                font=("Segoe UI", 8, "bold"),
                bg=bg_c,
                fg=fg_c,
                padx=10,
                pady=3,
            ).pack(side="right", padx=8)

        # Демонстрация закрытого документа для проверки UI_ОтказВДоступе (макет 10.10)
        restricted = [
            d
            for d in self._khranilishche_dokumentov.poluchit_vse_dokumenty()
            if self.dostup.proverit_dostup(polz, d) is None and d.id_dokumenta == "doc-6"
        ]
        if restricted:
            d6 = restricted[0]
            ref_card = tk.Frame(
                list_box,
                bg="#F8F8F6",
                padx=16,
                pady=10,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            ref_card.pack(fill="x", pady=(10, 0))
            tk.Label(
                ref_card,
                text=f"Закрытый документ для проверки 403: «{d6.nazvanie}»",
                font=("Segoe UI", 9),
                bg="#F8F8F6",
                fg=MUTED,
            ).pack(side="left")
            tk.Button(
                ref_card,
                text="Попытаться открыть",
                font=("Segoe UI", 9),
                bg="#E5E7EB",
                fg=TEXT,
                relief="flat",
                padx=10,
                pady=4,
                cursor="hand2",
                command=lambda doc_id=d6.id_dokumenta: self.otkryt_dokument(doc_id),
            ).pack(side="right")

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
        self.seans.otkrytyy_dokument = rezultat.dokument
        self.pokazat_dokument(rezultat)

    # ------------------------------------------------------------------
    # UI_Редактор + UI_Комментарии (макет 10.4)
    # ------------------------------------------------------------------
    def pokazat_dokument(self, rezultat: RezultatOtkrytiya) -> None:
        self._clear()
        self._tekushchiy_rezultat = rezultat
        dok = rezultat.dokument
        if dok is None:
            self.pokazat_glavnoe_okno()
            return

        polz = self.seans.tekushchiy_polzovatel
        versii = self.redaktor.poluchit_versii(polz, dok) if polz else []
        ver_num = versii[0].nomer if versii else 1

        # Верхняя панель редактора
        top = tk.Frame(
            self._container,
            bg=CARD_BG,
            height=54,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        top.pack(fill="x")
        top.pack_propagate(False)

        tk.Button(
            top,
            text="< Документы",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=TEXT,
            relief="flat",
            padx=10,
            cursor="hand2",
            command=self.pokazat_glavnoe_okno,
        ).pack(side="left", padx=12)

        title_box = tk.Frame(top, bg=CARD_BG)
        title_box.pack(side="left", expand=True)
        tk.Label(
            title_box,
            text=dok.nazvanie,
            font=("Segoe UI", 11, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack()
        rol_txt = rezultat.rol.value if rezultat.rol else ""
        tk.Label(
            title_box,
            text=f"Сохранено · версия {ver_num} · ваша роль: {rol_txt}",
            font=("Segoe UI", 8),
            bg=CARD_BG,
            fg=MUTED,
        ).pack()

        tk.Button(
            top,
            text="Доступ",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            command=self._open_access_dialog,
        ).pack(side="right", padx=(6, 14))

        tk.Button(
            top,
            text="Комментарии",
            font=("Segoe UI", 9),
            bg="#E5E7EB",
            fg=TEXT,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._toggle_comments_panel,
        ).pack(side="right", padx=4)

        tk.Button(
            top,
            text="История версий",
            font=("Segoe UI", 9),
            bg="#E5E7EB",
            fg=TEXT,
            relief="flat",
            padx=10,
            pady=5,
            cursor="hand2",
            command=self._open_history_dialog,
        ).pack(side="right", padx=4)

        # Панель инструментов форматирования
        toolbar = tk.Frame(self._container, bg=BG, pady=8)
        toolbar.pack(fill="x")
        tb_inner = tk.Frame(
            toolbar,
            bg=CARD_BG,
            padx=10,
            pady=4,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        tb_inner.pack()
        for item in ("Основной текст", "B", "I", "U", "S", "• Список", "1. Список"):
            tk.Label(
                tb_inner,
                text=item,
                font=("Segoe UI", 9),
                bg=CARD_BG,
                fg=TEXT,
                padx=6,
            ).pack(side="left")

        tk.Button(
            tb_inner,
            text="Сохранить правку",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=12,
            pady=3,
            cursor="hand2",
            command=self._save_editor_changes,
        ).pack(side="left", padx=(10, 0))

        # Тело редактора + правая панель комментариев
        body = tk.Frame(self._container, bg=BG, padx=18, pady=6)
        body.pack(fill="both", expand=True)

        paper_wrap = tk.Frame(
            body,
            bg=CARD_BG,
            padx=28,
            pady=24,
            highlightbackground=BORDER,
            highlightthickness=1,
        )
        paper_wrap.pack(side="left", fill="both", expand=True)

        tk.Label(
            paper_wrap,
            text=dok.nazvanie,
            font=("Segoe UI", 16, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(anchor="w", pady=(0, 12))

        self._editor_text = tk.Text(
            paper_wrap,
            wrap="word",
            font=("Segoe UI", 11),
            bg=CARD_BG,
            fg=TEXT,
            relief="flat",
            undo=True,
        )
        self._editor_text.pack(fill="both", expand=True)
        self._editor_text.insert("1.0", dok.soderzhimoe)

        if self._comments_visible:
            self._comments_panel = tk.Frame(
                body,
                bg=CARD_BG,
                width=320,
                padx=14,
                pady=14,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            self._comments_panel.pack(side="right", fill="y", padx=(14, 0))
            self._comments_panel.pack_propagate(False)
            self._render_comments_panel(rezultat.kommentarii)

    def _toggle_comments_panel(self) -> None:
        self._comments_visible = not self._comments_visible
        if self._tekushchiy_rezultat is not None:
            self.pokazat_dokument(self._tekushchiy_rezultat)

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

    def _render_comments_panel(self, kommentarii: list[Kommentariy]) -> None:
        for w in self._comments_panel.winfo_children():
            w.destroy()

        tk.Label(
            self._comments_panel,
            text=f"Комментарии ({len(kommentarii)})",
            font=("Segoe UI", 11, "bold"),
            bg=CARD_BG,
            fg=TEXT,
        ).pack(anchor="w", pady=(0, 8))

        scroll_area = tk.Frame(self._comments_panel, bg=CARD_BG)
        scroll_area.pack(fill="both", expand=True)

        roots = [k for k in kommentarii if k.roditel is None]
        replies_map: dict[str, list[Kommentariy]] = {}
        for k in kommentarii:
            if k.roditel is not None:
                replies_map.setdefault(k.roditel.id_kommentariya, []).append(k)

        for k in roots:
            card = tk.Frame(
                scroll_area,
                bg=BG,
                padx=10,
                pady=8,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=4)
            tk.Label(
                card,
                text=f"{k.avtor.fio} · {_format_dt(k.data_sozdaniya)}",
                font=("Segoe UI", 8, "bold"),
                bg=BG,
                fg=TEXT,
            ).pack(anchor="w")
            tk.Label(
                card,
                text=k.tekst,
                font=("Segoe UI", 9),
                bg=BG,
                fg=TEXT,
                wraplength=260,
                justify="left",
            ).pack(anchor="w", pady=(2, 4))

            for rep in replies_map.get(k.id_kommentariya, []):
                rb = tk.Frame(card, bg=CARD_BG, padx=8, pady=5)
                rb.pack(fill="x", padx=(10, 0), pady=2)
                tk.Label(
                    rb,
                    text=rep.avtor.fio,
                    font=("Segoe UI", 8, "bold"),
                    bg=CARD_BG,
                    fg=ACCENT,
                ).pack(anchor="w")
                tk.Label(
                    rb,
                    text=rep.tekst,
                    font=("Segoe UI", 8),
                    bg=CARD_BG,
                    fg=TEXT,
                    wraplength=235,
                    justify="left",
                ).pack(anchor="w")

            tk.Button(
                card,
                text="Ответить",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=ACCENT,
                relief="flat",
                cursor="hand2",
                command=lambda parent_c=k: self._set_reply_target(parent_c),
            ).pack(anchor="w", pady=(4, 0))

        bottom = tk.Frame(self._comments_panel, bg=CARD_BG)
        bottom.pack(fill="x", side="bottom", pady=(8, 0))

        self._reply_lbl = tk.Label(
            bottom,
            text=(
                f"Ответ для: {self._reply_to.avtor.fio}"
                if self._reply_to is not None
                else "Новый комментарий к фрагменту"
            ),
            font=("Segoe UI", 8),
            bg=CARD_BG,
            fg=MUTED,
        )
        self._reply_lbl.pack(anchor="w")

        row = tk.Frame(bottom, bg=CARD_BG)
        row.pack(fill="x", pady=(4, 0))
        self._comment_var = tk.StringVar()
        tk.Entry(
            row, textvariable=self._comment_var, font=("Segoe UI", 9), relief="solid", bd=1
        ).pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))
        tk.Button(
            row,
            text="↑",
            font=("Segoe UI", 10, "bold"),
            bg=ACCENT,
            fg="#FFFFFF",
            relief="flat",
            padx=10,
            pady=3,
            cursor="hand2",
            command=self._submit_comment,
        ).pack(side="right")

    def _set_reply_target(self, k: Kommentariy) -> None:
        self._reply_to = k
        if hasattr(self, "_reply_lbl"):
            self._reply_lbl.configure(text=f"Ответ для: {k.avtor.fio} (сброс после отправки)")

    def _submit_comment(self) -> None:
        txt = self._comment_var.get().strip()
        if not txt:
            return
        self.ostavit_kommentariy(txt, Fragment(0, max(1, len(txt))), self._reply_to)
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
            UIDostup(self, dok, on_close=lambda: None)

    def _open_history_dialog(self) -> None:
        dok = self.seans.otkrytyy_dokument
        if dok is None:
            return
        UIIstoriyaVersiy(
            self,
            dok,
            on_restored=lambda: (
                self.pokazat_dokument(
                    self.redaktor.otkryt_dokument(
                        self.seans.tekushchiy_polzovatel, dok.id_dokumenta
                    )
                )
                if self.seans.tekushchiy_polzovatel
                else None
            ),
        )

    # ------------------------------------------------------------------
    # UI_Приглашения (макет 10.7)
    # ------------------------------------------------------------------
    def _render_invites_tab(self, priglasheniya: list[Priglashenie]) -> None:
        for w in self._content.winfo_children():
            w.destroy()

        tk.Label(
            self._content,
            text="Приглашения",
            font=("Segoe UI", 18, "bold"),
            bg=BG,
            fg=TEXT,
        ).pack(anchor="w")
        tk.Label(
            self._content,
            text="Принятые документы появятся в разделе «Мои документы»",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(2, 14))

        novye = [p for p in priglasheniya if p.status == StatusPriglasheniya.OZHIDAET]
        obrabotannye = [
            p for p in priglasheniya if p.status != StatusPriglasheniya.OZHIDAET
        ]

        tk.Label(
            self._content, text="Новые", font=("Segoe UI", 9, "bold"), bg=BG, fg=MUTED
        ).pack(anchor="w", pady=(0, 4))

        if not novye:
            tk.Label(
                self._content,
                text="Новых приглашений нет.",
                font=("Segoe UI", 9),
                bg=BG,
                fg=MUTED,
            ).pack(anchor="w", pady=(0, 10))

        for p in novye:
            card = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=16,
                pady=12,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=4)
            info = tk.Frame(card, bg=CARD_BG)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(
                info,
                text=p.dokument.nazvanie,
                font=("Segoe UI", 11, "bold"),
                bg=CARD_BG,
                fg=TEXT,
            ).pack(anchor="w")
            tk.Label(
                info,
                text=f"{p.otpravitel.fio} · роль: {p.rol.value} · {_format_dt(p.data_sozdaniya)}",
                font=("Segoe UI", 8),
                bg=CARD_BG,
                fg=MUTED,
            ).pack(anchor="w")

            tk.Button(
                card,
                text="Принять",
                font=("Segoe UI", 9, "bold"),
                bg=ACCENT,
                fg="#FFFFFF",
                relief="flat",
                padx=14,
                pady=5,
                cursor="hand2",
                command=lambda inv=p: self._accept_invite(inv),
            ).pack(side="right", padx=(8, 0))
            tk.Button(
                card,
                text="Отклонить",
                font=("Segoe UI", 9),
                bg="#E5E7EB",
                fg=TEXT,
                relief="flat",
                padx=12,
                pady=5,
                cursor="hand2",
                command=lambda inv=p: self._decline_invite(inv),
            ).pack(side="right")

        tk.Label(
            self._content,
            text="Обработанные",
            font=("Segoe UI", 9, "bold"),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(14, 4))

        for p in obrabotannye:
            card = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=16,
                pady=10,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=3)
            tk.Label(
                card,
                text=f"{p.dokument.nazvanie} · {p.otpravitel.fio} ({p.rol.value})",
                font=("Segoe UI", 9),
                bg=CARD_BG,
                fg=TEXT,
            ).pack(side="left")
            is_acc = p.status == StatusPriglasheniya.PRINYATO
            tk.Label(
                card,
                text="Принято" if is_acc else "Отклонено",
                font=("Segoe UI", 8, "bold"),
                bg=SUCCESS_BG if is_acc else DANGER_BG,
                fg=SUCCESS if is_acc else DANGER,
                padx=8,
                pady=2,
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
    # UI_Уведомления (макет 10.8) и IПолучательУведомлений
    # ------------------------------------------------------------------
    def dostavit_uvedomlenie(self, uvedomlenie: Uvedomlenie) -> None:
        print(f"[Уведомление для {uvedomlenie.poluchatel.email}] {uvedomlenie.tekst}")

    def pokazat_uvedomleniya(self, uvedomleniya: list[Uvedomlenie]) -> None:
        for w in self._content.winfo_children():
            w.destroy()

        unread_cnt = sum(1 for u in uvedomleniya if not u.prochitano)
        hdr = tk.Frame(self._content, bg=BG)
        hdr.pack(fill="x", pady=(0, 10))
        tk.Label(
            hdr,
            text=f"Уведомления ({unread_cnt} непрочитанных)",
            font=("Segoe UI", 18, "bold"),
            bg=BG,
            fg=TEXT,
        ).pack(side="left")
        tk.Button(
            hdr,
            text="Прочитать все",
            font=("Segoe UI", 9),
            bg=CARD_BG,
            fg=ACCENT,
            relief="solid",
            bd=1,
            padx=12,
            pady=4,
            cursor="hand2",
            command=lambda: self._mark_all_read(uvedomleniya),
        ).pack(side="right")

        tabs = tk.Frame(self._content, bg=BG)
        tabs.pack(fill="x", pady=(0, 10))
        for key, lbl in [
            ("all", "Все"),
            ("unread", "Непрочитанные"),
            ("comments", "Комментарии"),
            ("edits", "Правки"),
        ]:
            active = self._uved_filter == key
            tk.Button(
                tabs,
                text=lbl,
                font=("Segoe UI", 9, "bold" if active else "normal"),
                bg=ACCENT if active else CARD_BG,
                fg="#FFFFFF" if active else TEXT,
                relief="flat",
                padx=12,
                pady=4,
                cursor="hand2",
                command=lambda k=key: self._set_uved_filter(k),
            ).pack(side="left", padx=(0, 6))

        items = uvedomleniya
        if self._uved_filter == "unread":
            items = [u for u in items if not u.prochitano]
        elif self._uved_filter == "comments":
            items = [u for u in items if u.tip == TipUvedomleniya.NOVYY_KOMMENTARIY]
        elif self._uved_filter == "edits":
            items = [u for u in items if u.tip == TipUvedomleniya.IZMENENIE_DOKUMENTA]

        for u in items:
            card = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=16,
                pady=12,
                highlightbackground=ACCENT if not u.prochitano else BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=4)
            tk.Label(
                card,
                text=f"{'● ' if not u.prochitano else ''}{u.tekst}",
                font=("Segoe UI", 10, "bold" if not u.prochitano else "normal"),
                bg=CARD_BG,
                fg=TEXT,
            ).pack(side="left")

            if not u.prochitano:
                tk.Button(
                    card,
                    text="Прочитано",
                    font=("Segoe UI", 8),
                    bg="#E5E7EB",
                    fg=TEXT,
                    relief="flat",
                    padx=10,
                    pady=3,
                    cursor="hand2",
                    command=lambda notif=u: self.otmetit_prochitannym(notif),
                ).pack(side="right")

            if u.kommentariy is not None:
                tk.Button(
                    card,
                    text="Открыть документ",
                    font=("Segoe UI", 8, "bold"),
                    bg=ACCENT,
                    fg="#FFFFFF",
                    relief="flat",
                    padx=10,
                    pady=3,
                    cursor="hand2",
                    command=lambda doc_id=u.kommentariy.dokument.id_dokumenta: self.otkryt_dokument(doc_id),
                ).pack(side="right", padx=(0, 6))
            elif u.priglashenie is not None:
                tk.Button(
                    card,
                    text="К приглашениям",
                    font=("Segoe UI", 8, "bold"),
                    bg=ACCENT,
                    fg="#FFFFFF",
                    relief="flat",
                    padx=10,
                    pady=3,
                    cursor="hand2",
                    command=lambda: self._switch_tab("invites"),
                ).pack(side="right", padx=(0, 6))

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
    # UI_Администрирование (макет 10.9)
    # ------------------------------------------------------------------
    def _render_admin_tab(self) -> None:
        for w in self._content.winfo_children():
            w.destroy()
        polz = self.seans.tekushchiy_polzovatel
        if polz is None:
            return
        try:
            users = self.uchetnye_zapisi.poluchit_vsekh_polzovateley(polz)
        except PermissionError as exc:
            self.pokazat_soobshchenie(str(exc))
            self._switch_tab("docs")
            return

        tk.Label(
            self._content,
            text="Учётные записи",
            font=("Segoe UI", 18, "bold"),
            bg=BG,
            fg=TEXT,
        ).pack(anchor="w")
        tk.Label(
            self._content,
            text="Доступно только администратору",
            font=("Segoe UI", 9),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", pady=(2, 12))

        stats = tk.Frame(self._content, bg=BG)
        stats.pack(fill="x", pady=(0, 12))
        blocked_cnt = sum(1 for u in users if u.zablokirovan)
        active_cnt = len(users) - blocked_cnt
        for title, val, color in [
            ("Всего", len(users), TEXT),
            ("Активны", active_cnt, SUCCESS),
            ("Заблокированы", blocked_cnt, DANGER),
        ]:
            box = tk.Frame(
                stats,
                bg=CARD_BG,
                padx=16,
                pady=12,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            box.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Label(box, text=title, font=("Segoe UI", 9), bg=CARD_BG, fg=MUTED).pack(
                anchor="w"
            )
            tk.Label(
                box, text=str(val), font=("Segoe UI", 18, "bold"), bg=CARD_BG, fg=color
            ).pack(anchor="w")

        q = self._poisk_var.get().strip().lower()
        for u in users:
            if q and q not in u.email.lower() and q not in u.fio.lower():
                continue
            card = tk.Frame(
                self._content,
                bg=CARD_BG,
                padx=14,
                pady=10,
                highlightbackground=BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", pady=3)
            tk.Label(
                card,
                text=f"{u.fio} ({u.email}) · {u.sistemnaya_rol.value}",
                font=("Segoe UI", 10),
                bg=CARD_BG,
                fg=TEXT,
            ).pack(side="left")

            if u.id_polzovatelya != polz.id_polzovatelya:
                if u.zablokirovan:
                    tk.Button(
                        card,
                        text="Разблокировать",
                        font=("Segoe UI", 9),
                        bg=SUCCESS_BG,
                        fg=SUCCESS,
                        relief="flat",
                        padx=12,
                        pady=4,
                        cursor="hand2",
                        command=lambda mail=u.email: self._unblock_user(mail),
                    ).pack(side="right")
                else:
                    tk.Button(
                        card,
                        text="Заблокировать",
                        font=("Segoe UI", 9),
                        bg=DANGER_BG,
                        fg=DANGER,
                        relief="flat",
                        padx=12,
                        pady=4,
                        cursor="hand2",
                        command=lambda mail=u.email: self.zablokirovat_polzovatelya(mail),
                    ).pack(side="right")

            tk.Label(
                card,
                text="Заблокирован" if u.zablokirovan else "Активен",
                font=("Segoe UI", 8, "bold"),
                bg=DANGER_BG if u.zablokirovan else SUCCESS_BG,
                fg=DANGER if u.zablokirovan else SUCCESS,
                padx=8,
                pady=2,
            ).pack(side="right", padx=10)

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
