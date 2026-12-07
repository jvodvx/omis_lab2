"""Контейнер внедрения зависимостей (<<injector>> КонтейнерЗависимостей, диаграмма A.4)."""

from ..controller.controllers import (
    KontrollerDostupa,
    KontrollerIstorii,
    KontrollerKommentariev,
    KontrollerUchetnykhZapisey,
    KontrollerUvedomleniy,
    RedaktorDokumentov,
)
from ..domain.storage import (
    IKhranilishcheDokumentov,
    IKhranilishcheIstorii,
    IKhranilishcheKommentariev,
    IKhranilishchePolzovateley,
    IKhranilishchePravDostupa,
    IKhranilishchePriglasheniy,
    IKhranilishcheUvedomleniy,
    KhranilishcheDokumentov,
    KhranilishcheIstorii,
    KhranilishcheKommentariev,
    KhranilishchePolzovateley,
    KhranilishchePravDostupa,
    KhranilishchePriglasheniy,
    KhranilishcheUvedomleniy,
    zapolnit_demo_dannymi,
)
from ..ui.interfaces import IPredstavlenie, KontekstSeansa
from ..ui.views import GlavnoeOknoUI
from .mail import IOtpravitelPisem, SMTPOtpravitel


class KonteynerZavisimostey:
    """DI-контейнер КонтейнерЗависимостей (A.4): хранилища -> контроллеры -> интерфейс."""

    def __init__(self, with_demo_data: bool = True) -> None:
        self._khranilishche_dokumentov: IKhranilishcheDokumentov
        self._khranilishche_istorii: IKhranilishcheIstorii
        self._khranilishche_kommentariev: IKhranilishcheKommentariev
        self._khranilishche_prav: IKhranilishchePravDostupa
        self._khranilishche_priglasheniy: IKhranilishchePriglasheniy
        self._khranilishche_polzovateley: IKhranilishchePolzovateley
        self._khranilishche_uvedomleniy: IKhranilishcheUvedomleniy
        self._otpravitel_pisem: IOtpravitelPisem

        self._redaktor: RedaktorDokumentov
        self._dostup: KontrollerDostupa
        self._istoriya: KontrollerIstorii
        self._kommentarii: KontrollerKommentariev
        self._uvedomleniya: KontrollerUvedomleniy
        self._uchetnye_zapisi: KontrollerUchetnykhZapisey

        self._sozdat_khranilishcha(with_demo_data)
        self._sozdat_kontrollery()

    def _sozdat_khranilishcha(self, with_demo_data: bool = True) -> None:
        prav = KhranilishchePravDostupa()
        dokumenty = KhranilishcheDokumentov(khranilishche_prav=prav)
        istoriya = KhranilishcheIstorii()
        kommentarii = KhranilishcheKommentariev()
        priglasheniya = KhranilishchePriglasheniy()
        polzovateli = KhranilishchePolzovateley()
        uvedomleniya = KhranilishcheUvedomleniy()

        if with_demo_data:
            zapolnit_demo_dannymi(
                polzovateli=polzovateli,
                dokumenty=dokumenty,
                prava=prav,
                istoriya=istoriya,
                kommentarii=kommentarii,
                priglasheniya=priglasheniya,
                uvedomleniya=uvedomleniya,
            )

        self._khranilishche_prav = prav
        self._khranilishche_dokumentov = dokumenty
        self._khranilishche_istorii = istoriya
        self._khranilishche_kommentariev = kommentarii
        self._khranilishche_priglasheniy = priglasheniya
        self._khranilishche_polzovateley = polzovateli
        self._khranilishche_uvedomleniy = uvedomleniya
        self._otpravitel_pisem = SMTPOtpravitel()

    def _sozdat_kontrollery(self) -> None:
        self._istoriya = KontrollerIstorii(self._khranilishche_istorii)
        self._kommentarii = KontrollerKommentariev(self._khranilishche_kommentariev)
        self._uvedomleniya = KontrollerUvedomleniy(
            self._khranilishche_uvedomleniy,
            self._khranilishche_prav,
            self._otpravitel_pisem,
        )
        self._dostup = KontrollerDostupa(
            self._khranilishche_prav,
            self._khranilishche_priglasheniy,
            self._uvedomleniya,
        )
        self._uchetnye_zapisi = KontrollerUchetnykhZapisey(
            self._khranilishche_polzovateley,
            self._uvedomleniya,
        )
        self._redaktor = RedaktorDokumentov(
            self._khranilishche_dokumentov,
            self._dostup,
            self._istoriya,
            self._kommentarii,
            self._uvedomleniya,
        )

    def sozdat_interfeys(self) -> IPredstavlenie:
        seans = KontekstSeansa()
        return GlavnoeOknoUI(
            seans=seans,
            redaktor=self._redaktor,
            dostup=self._dostup,
            istoriya=self._istoriya,
            kommentarii=self._kommentarii,
            uvedomleniya=self._uvedomleniya,
            uchetnye_zapisi=self._uchetnye_zapisi,
            khranilishche_dokumentov=self._khranilishche_dokumentov,  # type: ignore[arg-type]
        )
