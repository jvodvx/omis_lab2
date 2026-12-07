"""Модель данных (диаграмма A.1: Модуль «Модель :: Данные»)."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class SistemnayaRol(Enum):
    """Перечисление СистемнаяРоль."""

    POLZOVATEL = "ПОЛЬЗОВАТЕЛЬ"
    ADMINISTRATOR = "АДМИНИСТРАТОР"


class Rol(Enum):
    """Перечисление Роль участника документа."""

    VLADELETS = "ВЛАДЕЛЕЦ"
    REDAKTOR = "РЕДАКТОР"
    KOMMENTATOR = "КОММЕНТАТОР"
    CHITATEL = "ЧИТАТЕЛЬ"


class TipUvedomleniya(Enum):
    """Перечисление ТипУведомления."""

    IZMENENIE_DOKUMENTA = "ИЗМЕНЕНИЕ_ДОКУМЕНТА"
    NOVYY_KOMMENTARIY = "НОВЫЙ_КОММЕНТАРИЙ"
    PRIGLASHENIE = "ПРИГЛАШЕНИЕ"


class StatusPriglasheniya(Enum):
    """Перечисление СтатусПриглашения."""

    OZHIDAET = "ОЖИДАЕТ"
    PRINYATO = "ПРИНЯТО"
    OTKLONENO = "ОТКЛОНЕНО"


@dataclass
class Polzovatel:
    """Класс данных Пользователь (A.1)."""

    id_polzovatelya: str
    fio: str
    email: str
    khesh_parolya: str
    sistemnaya_rol: SistemnayaRol = SistemnayaRol.POLZOVATEL
    zablokirovan: bool = False

    def proverit_parol(self, parol: str) -> bool:
        """Проверка пароля (метод присутствует на диаграмме A.1)."""
        import hashlib

        return self.khesh_parolya == hashlib.sha256(parol.encode("utf-8")).hexdigest()


@dataclass
class Dokument:
    """Класс данных Документ (A.1)."""

    id_dokumenta: str
    nazvanie: str
    soderzhimoe: str
    data_sozdaniya: datetime
    avtor: Polzovatel


@dataclass
class PravoDostupa:
    """Класс данных ПравоДоступа (A.1)."""

    id_prava: str
    rol: Rol
    polzovatel: Polzovatel
    dokument: Dokument


@dataclass
class IzmenenieDokumenta:
    """Класс данных ИзменениеДокумента (A.1)."""

    data_izmeneniya: datetime = field(default_factory=datetime.now)


@dataclass
class IzmenenieTeksta(IzmenenieDokumenta):
    """Класс данных ИзменениеТекста (A.1), наследуется от ИзменениеДокумента."""

    pozitsiya: int = 0
    vstavlennyy_tekst: str = ""
    udaleno_simvolov: int = 0


@dataclass
class Versiya:
    """Класс данных Версия (A.1)."""

    id_versii: str
    nomer: int
    soderzhimoe: str
    data_sozdaniya: datetime
    dokument: Dokument
    avtor: Polzovatel


@dataclass
class Fragment:
    """Класс данных Фрагмент (A.1)."""

    nachalo: int
    konets: int


@dataclass
class Kommentariy:
    """Класс данных Комментарий (A.1)."""

    id_kommentariya: str
    tekst: str
    data_sozdaniya: datetime
    dokument: Dokument
    avtor: Polzovatel
    fragment: Fragment
    roditel: Optional["Kommentariy"] = None


@dataclass
class Priglashenie:
    """Класс данных Приглашение (A.1)."""

    id_priglasheniya: str
    email: str
    rol: Rol
    status: StatusPriglasheniya
    data_sozdaniya: datetime
    dokument: Dokument
    otpravitel: Polzovatel


@dataclass
class Uvedomlenie:
    """Класс данных Уведомление (A.1)."""

    id_uvedomleniya: str
    tip: TipUvedomleniya
    tekst: str
    prochitano: bool
    data_sozdaniya: datetime
    poluchatel: Polzovatel
    priglashenie: Optional[Priglashenie] = None
    kommentariy: Optional[Kommentariy] = None


@dataclass
class RezultatOtkrytiya:
    """Класс данных РезультатОткрытия (A.1)."""

    dostup_razreshen: bool
    rol: Optional[Rol] = None
    soobshchenie_ob_otkaze: str = ""
    dokument: Optional[Dokument] = None
    kommentarii: list[Kommentariy] = field(default_factory=list)


@dataclass
class RezultatPravki:
    """Класс данных РезультатПравки (A.1)."""

    prinyata: bool
    soobshchenie_ob_otkaze: str = ""
    obnovlennaya_versiya: Optional[Versiya] = None
