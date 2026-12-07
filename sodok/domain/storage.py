"""Интерфейсы и реализации хранилищ (диаграмма A.1: Модуль «Модель :: Хранилища»)."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import hashlib
from typing import Optional

from .data import (
    Dokument,
    Fragment,
    IzmenenieDokumenta,
    IzmenenieTeksta,
    Kommentariy,
    Polzovatel,
    PravoDostupa,
    Priglashenie,
    Rol,
    SistemnayaRol,
    StatusPriglasheniya,
    TipUvedomleniya,
    Uvedomlenie,
    Versiya,
)


def _hash_password(parol: str) -> str:
    return hashlib.sha256(parol.encode("utf-8")).hexdigest()


class IKhranilishcheUvedomleniy(ABC):
    """Интерфейс IХранилищеУведомлений (A.1)."""

    @abstractmethod
    def zapisat_uvedomlenie(self, uvedomlenie: Uvedomlenie) -> None: ...

    @abstractmethod
    def nayti_uvedomleniya(self, poluchatel: Polzovatel) -> list[Uvedomlenie]: ...

    @abstractmethod
    def otmetit_prochitannym(self, uvedomlenie: Uvedomlenie) -> None: ...


class IKhranilishchePolzovateley(ABC):
    """Интерфейс IХранилищеПользователей (A.1)."""

    @abstractmethod
    def nayti_po_email(self, email: str) -> Optional[Polzovatel]: ...

    @abstractmethod
    def zapisat_polzovatelya(self, polzovatel: Polzovatel) -> None: ...

    @abstractmethod
    def poluchit_vsekh(self) -> list[Polzovatel]: ...


class IKhranilishchePriglasheniy(ABC):
    """Интерфейс IХранилищеПриглашений (A.1)."""

    @abstractmethod
    def zapisat_priglashenie(self, priglashenie: Priglashenie) -> None: ...

    @abstractmethod
    def nayti_priglashenie(
        self, email: str, dokument: Dokument
    ) -> Optional[Priglashenie]: ...

    @abstractmethod
    def nayti_priglasheniya_po_email(self, email: str) -> list[Priglashenie]: ...

    @abstractmethod
    def nayti_priglasheniya_po_dokumentu(
        self, dokument: Dokument
    ) -> list[Priglashenie]: ...


class IKhranilishchePravDostupa(ABC):
    """Интерфейс IХранилищеПравДоступа (A.1)."""

    @abstractmethod
    def nayti_pravo(
        self, polzovatel: Polzovatel, dokument: Dokument
    ) -> Optional[PravoDostupa]: ...

    @abstractmethod
    def nayti_uchastnikov(self, dokument: Dokument) -> list[Polzovatel]: ...

    @abstractmethod
    def zapisat_pravo(self, pravo: PravoDostupa) -> None: ...


class IKhranilishcheKommentariev(ABC):
    """Интерфейс IХранилищеКомментариев (A.1)."""

    @abstractmethod
    def nayti_kommentarii(self, dokument: Dokument) -> list[Kommentariy]: ...

    @abstractmethod
    def zapisat_kommentariy(self, kommentariy: Kommentariy) -> None: ...


class IKhranilishcheIstorii(ABC):
    """Интерфейс IХранилищеИстории (A.1)."""

    @abstractmethod
    def zapisat_versiyu(self, versiya: Versiya) -> None: ...

    @abstractmethod
    def nayti_versii(self, dokument: Dokument) -> list[Versiya]: ...


class IKhranilishcheDokumentov(ABC):
    """Интерфейс IХранилищеДокументов (A.1)."""

    @abstractmethod
    def zagruzit_dokument(self, id_dokumenta: str) -> Optional[Dokument]: ...

    @abstractmethod
    def nayti_dostupnye_dokumenty(self, polzovatel: Polzovatel) -> list[Dokument]: ...

    @abstractmethod
    def zapisat_soderzhimoe(
        self, dokument: Dokument, izmenenie: IzmenenieDokumenta
    ) -> None: ...

    @abstractmethod
    def sokhranit_dokument(self, dokument: Dokument) -> None: ...

    @abstractmethod
    def udalit_dokument(self, id_dokumenta: str) -> None: ...


class KhranilishchePolzovateley(IKhranilishchePolzovateley):
    """Реализация ХранилищеПользователей (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://users") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._polzovateli: dict[str, Polzovatel] = {}

    def nayti_po_email(self, email: str) -> Optional[Polzovatel]:
        return self._polzovateli.get(email.strip().lower())

    def zapisat_polzovatelya(self, polzovatel: Polzovatel) -> None:
        self._polzovateli[polzovatel.email.strip().lower()] = polzovatel

    def poluchit_vsekh(self) -> list[Polzovatel]:
        return list(self._polzovateli.values())


class KhranilishchePravDostupa(IKhranilishchePravDostupa):
    """Реализация ХранилищеПравДоступа (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://acl") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._prava: list[PravoDostupa] = []

    def nayti_pravo(
        self, polzovatel: Polzovatel, dokument: Dokument
    ) -> Optional[PravoDostupa]:
        for pravo in self._prava:
            if (
                pravo.polzovatel.id_polzovatelya == polzovatel.id_polzovatelya
                and pravo.dokument.id_dokumenta == dokument.id_dokumenta
            ):
                return pravo
        return None

    def nayti_uchastnikov(self, dokument: Dokument) -> list[Polzovatel]:
        return [
            pravo.polzovatel
            for pravo in self._prava
            if pravo.dokument.id_dokumenta == dokument.id_dokumenta
        ]

    def zapisat_pravo(self, pravo: PravoDostupa) -> None:
        for i, existing in enumerate(self._prava):
            if (
                existing.polzovatel.id_polzovatelya == pravo.polzovatel.id_polzovatelya
                and existing.dokument.id_dokumenta == pravo.dokument.id_dokumenta
            ):
                self._prava[i] = pravo
                return
        self._prava.append(pravo)


class KhranilishcheDokumentov(IKhranilishcheDokumentov):
    """Реализация ХранилищеДокументов (в памяти)."""

    def __init__(
        self,
        khranilishche_prav: Optional[IKhranilishchePravDostupa] = None,
        stroka_podklyucheniya: str = "memory://docs",
    ) -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._khranilishche_prav = khranilishche_prav
        self._dokumenty: dict[str, Dokument] = {}

    def zagruzit_dokument(self, id_dokumenta: str) -> Optional[Dokument]:
        return self._dokumenty.get(id_dokumenta)

    def nayti_dostupnye_dokumenty(self, polzovatel: Polzovatel) -> list[Dokument]:
        if self._khranilishche_prav is None:
            return list(self._dokumenty.values())
        result: list[Dokument] = []
        for dok in self._dokumenty.values():
            if self._khranilishche_prav.nayti_pravo(polzovatel, dok) is not None:
                result.append(dok)
        return result

    def poluchit_vse_dokumenty(self) -> list[Dokument]:
        return list(self._dokumenty.values())

    def zapisat_soderzhimoe(
        self, dokument: Dokument, izmenenie: IzmenenieDokumenta
    ) -> None:
        if isinstance(izmenenie, IzmenenieTeksta):
            pos = max(0, min(izmenenie.pozitsiya, len(dokument.soderzhimoe)))
            end = min(len(dokument.soderzhimoe), pos + izmenenie.udaleno_simvolov)
            dokument.soderzhimoe = (
                dokument.soderzhimoe[:pos]
                + izmenenie.vstavlennyy_tekst
                + dokument.soderzhimoe[end:]
            )
        self._dokumenty[dokument.id_dokumenta] = dokument

    def sokhranit_dokument(self, dokument: Dokument) -> None:
        self._dokumenty[dokument.id_dokumenta] = dokument

    def udalit_dokument(self, id_dokumenta: str) -> None:
        self._dokumenty.pop(id_dokumenta, None)


class KhranilishcheIstorii(IKhranilishcheIstorii):
    """Реализация ХранилищеИстории (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://history") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._versii: list[Versiya] = []

    def zapisat_versiyu(self, versiya: Versiya) -> None:
        self._versii.append(versiya)

    def nayti_versii(self, dokument: Dokument) -> list[Versiya]:
        versii = [
            v
            for v in self._versii
            if v.dokument.id_dokumenta == dokument.id_dokumenta
        ]
        return sorted(versii, key=lambda v: v.nomer, reverse=True)


class KhranilishcheKommentariev(IKhranilishcheKommentariev):
    """Реализация ХранилищеКомментариев (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://comments") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._kommentarii: list[Kommentariy] = []

    def nayti_kommentarii(self, dokument: Dokument) -> list[Kommentariy]:
        return [
            k
            for k in self._kommentarii
            if k.dokument.id_dokumenta == dokument.id_dokumenta
        ]

    def zapisat_kommentariy(self, kommentariy: Kommentariy) -> None:
        self._kommentarii.append(kommentariy)


class KhranilishchePriglasheniy(IKhranilishchePriglasheniy):
    """Реализация ХранилищеПриглашений (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://invites") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._priglasheniya: list[Priglashenie] = []

    def zapisat_priglashenie(self, priglashenie: Priglashenie) -> None:
        for i, existing in enumerate(self._priglasheniya):
            if existing.id_priglasheniya == priglashenie.id_priglasheniya:
                self._priglasheniya[i] = priglashenie
                return
        self._priglasheniya.append(priglashenie)

    def nayti_priglashenie(
        self, email: str, dokument: Dokument
    ) -> Optional[Priglashenie]:
        target = email.strip().lower()
        for p in self._priglasheniya:
            if (
                p.email.strip().lower() == target
                and p.dokument.id_dokumenta == dokument.id_dokumenta
            ):
                return p
        return None

    def nayti_priglasheniya_po_email(self, email: str) -> list[Priglashenie]:
        target = email.strip().lower()
        return [p for p in self._priglasheniya if p.email.strip().lower() == target]

    def nayti_priglasheniya_po_dokumentu(
        self, dokument: Dokument
    ) -> list[Priglashenie]:
        return [
            p
            for p in self._priglasheniya
            if p.dokument.id_dokumenta == dokument.id_dokumenta
        ]


class KhranilishcheUvedomleniy(IKhranilishcheUvedomleniy):
    """Реализация ХранилищеУведомлений (в памяти)."""

    def __init__(self, stroka_podklyucheniya: str = "memory://notifications") -> None:
        self._stroka_podklyucheniya = stroka_podklyucheniya
        self._uvedomleniya: list[Uvedomlenie] = []

    def zapisat_uvedomlenie(self, uvedomlenie: Uvedomlenie) -> None:
        self._uvedomleniya.append(uvedomlenie)

    def nayti_uvedomleniya(self, poluchatel: Polzovatel) -> list[Uvedomlenie]:
        items = [
            u
            for u in self._uvedomleniya
            if u.poluchatel.id_polzovatelya == poluchatel.id_polzovatelya
        ]
        return sorted(items, key=lambda u: u.data_sozdaniya, reverse=True)

    def otmetit_prochitannym(self, uvedomlenie: Uvedomlenie) -> None:
        uvedomlenie.prochitano = True


def zapolnit_demo_dannymi(
    polzovateli: KhranilishchePolzovateley,
    dokumenty: KhranilishcheDokumentov,
    prava: KhranilishchePravDostupa,
    istoriya: KhranilishcheIstorii,
    kommentarii: KhranilishcheKommentariev,
    priglasheniya: KhranilishchePriglasheniy,
    uvedomleniya: KhranilishcheUvedomleniy,
) -> None:
    """Начальное наполнение хранилищ демонстрационными данными из макетов «СоДок»."""
    now = datetime.now()
    pwd = _hash_password("12345678")

    anna = Polzovatel(
        "u-1", "Анна Иванова", "anna.ivanova@mail.ru", pwd, SistemnayaRol.ADMINISTRATOR
    )
    petr = Polzovatel(
        "u-2", "Пётр Козлов", "p.kozlov@mail.ru", pwd, SistemnayaRol.POLZOVATEL
    )
    darya = Polzovatel(
        "u-3", "Дарья Смирнова", "d.smirnova@mail.ru", pwd, SistemnayaRol.POLZOVATEL
    )
    elena = Polzovatel(
        "u-4", "Елена Волкова", "e.volkova@mail.ru", pwd, SistemnayaRol.POLZOVATEL
    )
    igor = Polzovatel(
        "u-5",
        "Игорь Орлов",
        "spam.orlov@mail.ru",
        pwd,
        SistemnayaRol.POLZOVATEL,
        zablokirovan=True,
    )
    mariya = Polzovatel(
        "u-6", "Мария Лебедева", "m.lebedev@mail.ru", pwd, SistemnayaRol.POLZOVATEL
    )
    for u in (anna, petr, darya, elena, igor, mariya):
        polzovateli.zapisat_polzovatelya(u)

    alpha_text = (
        "1. Цели этапа\n"
        "На первом этапе команда подготовила прототип платформы и провела тестирование с пользователями. "
        "Основное внимание уделялось скорости работы редактора.\n\n"
        "Сроки второго этапа предлагается сократить до трёх недель, так как часть задач уже выполнена в рамках первого.\n\n"
        "2. Результаты\n"
        "Время отклика при совместном редактировании снизилось на 35%. "
        "Пользователи отметили удобство комментариев."
    )
    doc_alpha = Dokument(
        "doc-1",
        "Отчёт по проекту «Альфа»",
        alpha_text,
        now - timedelta(minutes=5),
        anna,
    )
    doc_tz = Dokument(
        "doc-2",
        "Техническое задание v2",
        "Архитектура веб-платформы совместного редактирования документов в реальном времени.",
        now - timedelta(hours=1),
        petr,
    )
    doc_article = Dokument(
        "doc-3",
        "Статья для конференции",
        "Методы синхронизации изменений текста при одновременной работе нескольких соавторов.",
        now - timedelta(days=1),
        anna,
    )
    doc_protocol = Dokument(
        "doc-4",
        "Протокол встречи 12.11",
        "Повестка: согласование ролевой модели (ВЛАДЕЛЕЦ, РЕДАКТОР, КОММЕНТАТОР, ЧИТАТЕЛЬ).",
        now - timedelta(days=2),
        elena,
    )
    doc_reglament = Dokument(
        "doc-5",
        "Регламент отдела",
        "Правила ревью документации и утверждения версий перед публикацией.",
        now - timedelta(days=4),
        darya,
    )
    doc_budget = Dokument(
        "doc-6",
        "Бюджет 2027",
        "Конфиденциальная финансовая смета на 2027 год.",
        now - timedelta(days=2),
        darya,
    )
    doc_release = Dokument(
        "doc-7",
        "План релиза 3.0",
        "Дорожная карта выпуска версии 3.0: офлайн-режим, проверка стиля, таблицы.",
        now - timedelta(hours=2),
        petr,
    )
    doc_research = Dokument(
        "doc-8",
        "Исследование рынка 2026",
        "Сравнительный обзор коллаборативных редакторов и сценариев командной работы.",
        now - timedelta(days=1),
        mariya,
    )
    doc_draft = Dokument(
        "doc-9",
        "Черновик презентации",
        "Тезисы доклада для демонстрации платформы.",
        now - timedelta(days=4),
        darya,
    )
    for d in (
        doc_alpha,
        doc_tz,
        doc_article,
        doc_protocol,
        doc_reglament,
        doc_budget,
        doc_release,
        doc_research,
        doc_draft,
    ):
        dokumenty.sokhranit_dokument(d)

    acls = [
        PravoDostupa("acl-1", Rol.VLADELETS, anna, doc_alpha),
        PravoDostupa("acl-2", Rol.REDAKTOR, petr, doc_alpha),
        PravoDostupa("acl-3", Rol.KOMMENTATOR, darya, doc_alpha),
        PravoDostupa("acl-4", Rol.CHITATEL, elena, doc_alpha),
        PravoDostupa("acl-5", Rol.VLADELETS, petr, doc_tz),
        PravoDostupa("acl-6", Rol.REDAKTOR, anna, doc_tz),
        PravoDostupa("acl-7", Rol.VLADELETS, anna, doc_article),
        PravoDostupa("acl-8", Rol.REDAKTOR, elena, doc_article),
        PravoDostupa("acl-9", Rol.CHITATEL, darya, doc_article),
        PravoDostupa("acl-10", Rol.VLADELETS, elena, doc_protocol),
        PravoDostupa("acl-11", Rol.KOMMENTATOR, anna, doc_protocol),
        PravoDostupa("acl-12", Rol.VLADELETS, darya, doc_reglament),
        PravoDostupa("acl-13", Rol.CHITATEL, anna, doc_reglament),
        PravoDostupa("acl-14", Rol.VLADELETS, darya, doc_budget),
        PravoDostupa("acl-15", Rol.VLADELETS, petr, doc_release),
        PravoDostupa("acl-16", Rol.VLADELETS, mariya, doc_research),
        PravoDostupa("acl-17", Rol.VLADELETS, darya, doc_draft),
    ]
    for a in acls:
        prava.zapisat_pravo(a)

    # Версии для doc_alpha (соответствуют макету 10.6, Рисунок 23)
    alpha_v11 = (
        "1. Цели этапа\n"
        "На первом этапе команда подготовила прототип платформы и провела тестирование с пользователями.\n\n"
        "Сроки второго этапа остаются прежними — шесть недель.\n\n"
        "Время отклика при совместном редактировании снизилось на 35%."
    )
    alpha_v12 = (
        "1. Цели этапа\n"
        "На первом этапе команда подготовила прототип платформы и провела тестирование с пользователями.\n\n"
        "Сроки второго этапа предлагается сократить до трёх недель, так как часть задач уже выполнена.\n\n"
        "Время отклика при совместном редактировании снизилось на 35%."
    )
    for num, author, dt, text in [
        (9, anna, now - timedelta(days=5), "На первом этапе команда подготовила прототип платформы."),
        (10, petr, now - timedelta(days=4), alpha_v11),
        (11, anna, now - timedelta(days=1, hours=2), alpha_v11),
        (12, darya, now - timedelta(days=1), alpha_v12),
        (13, petr, now - timedelta(hours=3), alpha_text),
        (14, anna, now - timedelta(minutes=5), alpha_text),
    ]:
        istoriya.zapisat_versiyu(
            Versiya(f"v-alpha-{num}", num, text, dt, doc_alpha, author)
        )
    istoriya.zapisat_versiyu(
        Versiya("v-tz-1", 1, doc_tz.soderzhimoe, now - timedelta(hours=1), doc_tz, petr)
    )

    # Комментарии для doc_alpha (соответствуют макету 10.4, Рисунок 21)
    c1 = Kommentariy(
        "c-1",
        "Три недели — слишком мало, предлагаю четыре.",
        now - timedelta(minutes=25),
        doc_alpha,
        petr,
        Fragment(120, 175),
    )
    c2 = Kommentariy(
        "c-2",
        "Согласна, поправлю формулировку.",
        now - timedelta(minutes=20),
        doc_alpha,
        anna,
        Fragment(120, 175),
        roditel=c1,
    )
    c3 = Kommentariy(
        "c-3",
        "Добавить ссылку на результаты опроса?",
        now - timedelta(days=1),
        doc_alpha,
        darya,
        Fragment(215, 290),
    )
    for c in (c1, c2, c3):
        kommentarii.zapisat_kommentariy(c)

    # Приглашения (соответствуют макетам 10.5 и 10.7)
    inv1 = Priglashenie(
        "inv-1",
        anna.email,
        Rol.REDAKTOR,
        StatusPriglasheniya.OZHIDAET,
        now - timedelta(minutes=45),
        doc_release,
        petr,
    )
    inv2 = Priglashenie(
        "inv-2",
        anna.email,
        Rol.CHITATEL,
        StatusPriglasheniya.OZHIDAET,
        now - timedelta(days=1),
        doc_research,
        mariya,
    )
    inv3 = Priglashenie(
        "inv-3",
        anna.email,
        Rol.KOMMENTATOR,
        StatusPriglasheniya.PRINYATO,
        now - timedelta(days=4),
        doc_protocol,
        elena,
    )
    inv4 = Priglashenie(
        "inv-4",
        anna.email,
        Rol.CHITATEL,
        StatusPriglasheniya.OTKLONENO,
        now - timedelta(days=5),
        doc_draft,
        darya,
    )
    inv5 = Priglashenie(
        "inv-5",
        mariya.email,
        Rol.REDAKTOR,
        StatusPriglasheniya.OZHIDAET,
        now - timedelta(minutes=10),
        doc_alpha,
        anna,
    )
    for inv in (inv1, inv2, inv3, inv4, inv5):
        priglasheniya.zapisat_priglashenie(inv)

    # Уведомления для Анны (соответствуют макету 10.8, Рисунок 25)
    n1 = Uvedomlenie(
        "n-1",
        TipUvedomleniya.NOVYY_KOMMENTARIY,
        "Пётр Козлов ответил на ваш комментарий — Отчёт по проекту «Альфа»",
        False,
        now - timedelta(minutes=10),
        anna,
        dokument=doc_alpha,
        kommentariy=c1,
    )
    n2 = Uvedomlenie(
        "n-2",
        TipUvedomleniya.IZMENENIE_DOKUMENTA,
        "Дарья Смирнова изменила раздел «2. Результаты» — Отчёт по проекту «Альфа»",
        False,
        now - timedelta(minutes=35),
        anna,
        dokument=doc_alpha,
    )
    n3 = Uvedomlenie(
        "n-3",
        TipUvedomleniya.PRIGLASHENIE,
        "Пётр Козлов пригласил вас как редактора — План релиза 3.0",
        False,
        now - timedelta(minutes=45),
        anna,
        dokument=doc_release,
        priglashenie=inv1,
    )
    n4 = Uvedomlenie(
        "n-4",
        TipUvedomleniya.NOVYY_KOMMENTARIY,
        "Елена Волкова оставила комментарий к фрагменту — Протокол встречи 12.11",
        True,
        now - timedelta(days=1),
        anna,
        dokument=doc_protocol,
    )
    for n in (n1, n2, n3, n4):
        uvedomleniya.zapisat_uvedomlenie(n)
