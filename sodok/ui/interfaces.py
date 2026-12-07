"""Интерфейсы представления (<<interface>> <<boundary>>) и КонтекстСеанса (диаграмма A.3)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from ..domain.data import (
    Dokument,
    Fragment,
    IzmenenieDokumenta,
    Kommentariy,
    Polzovatel,
    Priglashenie,
    RezultatOtkrytiya,
    RezultatPravki,
    Rol,
    Uvedomlenie,
    Versiya,
)


@dataclass
class KontekstSeansa:
    """Класс КонтекстСеанса (A.3): хранит текущего пользователя и открытый документ."""

    tekushchiy_polzovatel: Optional[Polzovatel] = None
    otkrytyy_dokument: Optional[Dokument] = None


class IPoluchatelUvedomleniy(ABC):
    """Интерфейс IПолучательУведомлений (A.2, A.3, П.4)."""

    @abstractmethod
    def dostavit_uvedomlenie(self, uvedomlenie: Uvedomlenie) -> None: ...


class IPredstavlenie(ABC):
    """Базовый интерфейс IПредставление (A.3)."""

    @abstractmethod
    def pokazat_glavnoe_okno(self) -> None: ...

    @abstractmethod
    def pokazat_soobshchenie(self, tekst: str) -> None: ...


class IPredstavlenieUvedomleniy(IPredstavlenie, IPoluchatelUvedomleniy):
    """Интерфейс IПредставлениеУведомлений (A.3)."""

    @abstractmethod
    def pokazat_uvedomleniya(self, uvedomleniya: list[Uvedomlenie]) -> None: ...

    @abstractmethod
    def otmetit_prochitannym(self, uvedomlenie: Uvedomlenie) -> None: ...


class IPredstavlenieUchetnoyZapisi(IPredstavlenie):
    """Интерфейс IПредставлениеУчётнойЗаписи (A.3)."""

    @abstractmethod
    def zaregistrirovatsya(self, email: str, fio: str, parol: str) -> None: ...

    @abstractmethod
    def voyti(self, email: str, parol: str) -> None: ...

    @abstractmethod
    def vyyti(self) -> None: ...


class IPredstavlenieAdministrirovaniya(IPredstavlenie):
    """Интерфейс IПредставлениеАдминистрирования (A.3)."""

    @abstractmethod
    def zablokirovat_polzovatelya(self, email: str) -> None: ...


class IPredstavlenieDostupa(IPredstavlenie):
    """Интерфейс IПредставлениеДоступа (A.3)."""

    @abstractmethod
    def priglasit_uchastnika(self, email: str, rol: Rol) -> None: ...

    @abstractmethod
    def pokazat_priglasheniya(self, priglasheniya: list[Priglashenie]) -> None: ...

    @abstractmethod
    def prinyat_priglashenie(self, priglashenie: Priglashenie) -> None: ...

    @abstractmethod
    def otklonit_priglashenie(self, priglashenie: Priglashenie) -> None: ...

    @abstractmethod
    def pokazat_uchastnikov(self, uchastniki: list[Polzovatel]) -> None: ...

    @abstractmethod
    def izmenit_rol(self, uchastnik: Polzovatel, rol: Rol) -> None: ...


class IPredstavlenieIstorii(IPredstavlenie):
    """Интерфейс IПредставлениеИстории (A.3)."""

    @abstractmethod
    def pokazat_versii(self, versii: list[Versiya]) -> None: ...

    @abstractmethod
    def vosstanovit_versiyu(self, versiya: Versiya) -> None: ...


class IPredstavlenieKommentariev(IPredstavlenie):
    """Интерфейс IПредставлениеКомментариев (A.3)."""

    @abstractmethod
    def ostavit_kommentariy(
        self,
        tekst: str,
        fragment: Fragment,
        roditel: Optional[Kommentariy] = None,
    ) -> None: ...

    @abstractmethod
    def pokazat_rezultat_kommentariya(
        self, kommentariy: Optional[Kommentariy]
    ) -> None: ...


class IPredstavlenieRedaktora(IPredstavlenie):
    """Интерфейс IПредставлениеРедактора (A.3)."""

    @abstractmethod
    def pokazat_dokument(self, rezultat: RezultatOtkrytiya) -> None: ...

    @abstractmethod
    def vnesti_pravku(self, izmenenie: IzmenenieDokumenta) -> None: ...

    @abstractmethod
    def pokazat_rezultat_pravki(self, rezultat: RezultatPravki) -> None: ...


class IPredstavlenieSpiskaDokumentov(IPredstavlenie):
    """Интерфейс IПредставлениеСпискаДокументов (A.3)."""

    @abstractmethod
    def pokazat_moi_dokumenty(self, dokumenty: list[Dokument]) -> None: ...

    @abstractmethod
    def sozdat_dokument(self, nazvanie: str) -> None: ...

    @abstractmethod
    def udalit_dokument(self, id_dokumenta: str) -> None: ...

    @abstractmethod
    def otkryt_dokument(self, id_dokumenta: str) -> None: ...
