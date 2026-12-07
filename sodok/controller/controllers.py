"""Контроллеры системы (диаграмма A.2: Модуль «Контроллеры»)."""

from datetime import datetime
import hashlib
from typing import Optional
import uuid

from ..domain.data import (
    Dokument,
    Fragment,
    IzmenenieDokumenta,
    IzmenenieTeksta,
    Kommentariy,
    Polzovatel,
    PravoDostupa,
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
from ..domain.storage import (
    IKhranilishcheDokumentov,
    IKhranilishcheIstorii,
    IKhranilishcheKommentariev,
    IKhranilishchePolzovateley,
    IKhranilishchePravDostupa,
    IKhranilishchePriglasheniy,
    IKhranilishcheUvedomleniy,
)
from ..infra.mail import IOtpravitelPisem
from ..ui.interfaces import IPoluchatelUvedomleniy


class KontrollerIstorii:
    """Контроллер истории версий (<<control>> КонтроллерИстории, A.2)."""

    def __init__(self, khranilishche: IKhranilishcheIstorii) -> None:
        self._khranilishche = khranilishche

    def zafiksirovat_versiyu(
        self,
        dokument: Dokument,
        izmenenie: IzmenenieDokumenta,
        polzovatel: Polzovatel,
    ) -> Versiya:
        sushchestvuyushchie = self._khranilishche.nayti_versii(dokument)
        sleduyushchiy_nomer = (
            max((v.nomer for v in sushchestvuyushchie), default=0) + 1
        )
        versiya = Versiya(
            id_versii=f"v-{uuid.uuid4().hex[:8]}",
            nomer=sleduyushchiy_nomer,
            soderzhimoe=dokument.soderzhimoe,
            data_sozdaniya=izmenenie.data_izmeneniya,
            dokument=dokument,
            avtor=polzovatel,
        )
        self._khranilishche.zapisat_versiyu(versiya)
        return versiya

    def poluchit_versii(self, dokument: Dokument) -> list[Versiya]:
        return self._khranilishche.nayti_versii(dokument)


class KontrollerKommentariev:
    """Контроллер комментариев (<<control>> КонтроллерКомментариев, A.2)."""

    def __init__(self, khranilishche: IKhranilishcheKommentariev) -> None:
        self._khranilishche = khranilishche

    def sokhranit_kommentariy(
        self,
        dokument: Dokument,
        polzovatel: Polzovatel,
        tekst: str,
        fragment: Fragment,
        roditel: Optional[Kommentariy] = None,
    ) -> Kommentariy:
        kommentariy = Kommentariy(
            id_kommentariya=f"c-{uuid.uuid4().hex[:8]}",
            tekst=tekst,
            data_sozdaniya=datetime.now(),
            dokument=dokument,
            avtor=polzovatel,
            fragment=fragment,
            roditel=roditel,
        )
        self._khranilishche.zapisat_kommentariy(kommentariy)
        return kommentariy

    def poluchit_kommentarii(self, dokument: Dokument) -> list[Kommentariy]:
        return self._khranilishche.nayti_kommentarii(dokument)


class KontrollerUvedomleniy:
    """Контроллер уведомлений (<<control>> КонтроллерУведомлений, A.2, П.4)."""

    def __init__(
        self,
        khranilishche: IKhranilishcheUvedomleniy,
        khranilishche_prav: IKhranilishchePravDostupa,
        otpravitel: IOtpravitelPisem,
    ) -> None:
        self._khranilishche = khranilishche
        self._khranilishche_prav = khranilishche_prav
        self._otpravitel = otpravitel
        self._podpischiki: dict[str, IPoluchatelUvedomleniy] = {}

    def podpisat(
        self, polzovatel: Polzovatel, poluchatel: IPoluchatelUvedomleniy
    ) -> None:
        self._podpischiki[polzovatel.id_polzovatelya] = poluchatel

    def otpisat(self, polzovatel: Polzovatel) -> None:
        self._podpischiki.pop(polzovatel.id_polzovatelya, None)

    def _sozdat_i_dostavit(self, uvedomlenie: Uvedomlenie) -> None:
        self._khranilishche.zapisat_uvedomlenie(uvedomlenie)
        podpischik = self._podpischiki.get(uvedomlenie.poluchatel.id_polzovatelya)
        if podpischik is not None:
            podpischik.dostavit_uvedomlenie(uvedomlenie)

    def uvedomit_ob_izmenenii(
        self, dokument: Dokument, avtor: Polzovatel
    ) -> None:
        uchastniki = self._khranilishche_prav.nayti_uchastnikov(dokument)
        for uchastnik in uchastniki:
            if uchastnik.id_polzovatelya == avtor.id_polzovatelya:
                continue
            uvedomlenie = Uvedomlenie(
                id_uvedomleniya=f"n-{uuid.uuid4().hex[:8]}",
                tip=TipUvedomleniya.IZMENENIE_DOKUMENTA,
                tekst=f"{avtor.fio} изменил(а) документ — {dokument.nazvanie}",
                prochitano=False,
                data_sozdaniya=datetime.now(),
                poluchatel=uchastnik,
                dokument=dokument,
            )
            self._sozdat_i_dostavit(uvedomlenie)

    def uvedomit_o_kommentarii(
        self, dokument: Dokument, kommentariy: Kommentariy
    ) -> None:
        uchastniki = self._khranilishche_prav.nayti_uchastnikov(dokument)
        for uchastnik in uchastniki:
            if uchastnik.id_polzovatelya == kommentariy.avtor.id_polzovatelya:
                continue
            uvedomlenie = Uvedomlenie(
                id_uvedomleniya=f"n-{uuid.uuid4().hex[:8]}",
                tip=TipUvedomleniya.NOVYY_KOMMENTARIY,
                tekst=(
                    f"{kommentariy.avtor.fio} оставил(а) комментарий — "
                    f"{dokument.nazvanie}"
                ),
                prochitano=False,
                data_sozdaniya=datetime.now(),
                poluchatel=uchastnik,
                dokument=dokument,
                kommentariy=kommentariy,
            )
            self._sozdat_i_dostavit(uvedomlenie)

    def uvedomit_o_priglashenii(self, priglashenie: Priglashenie) -> None:
        self._otpravitel.otpravit(
            priglashenie.email,
            f"Приглашение в документ «{priglashenie.dokument.nazvanie}»",
            (
                f"{priglashenie.otpravitel.fio} пригласил(а) вас с ролью "
                f"{priglashenie.rol.value}."
            ),
        )

    def poluchit_uvedomleniya(self, polzovatel: Polzovatel) -> list[Uvedomlenie]:
        return self._khranilishche.nayti_uvedomleniya(polzovatel)

    def otmetit_prochitannym(self, uvedomlenie: Uvedomlenie) -> None:
        self._khranilishche.otmetit_prochitannym(uvedomlenie)


class KontrollerDostupa:
    """Контроллер прав доступа и приглашений (<<control>> КонтроллерДоступа, A.2)."""

    def __init__(
        self,
        khranilishche_prav: IKhranilishchePravDostupa,
        khranilishche_priglasheniy: IKhranilishchePriglasheniy,
        uvedomleniya: KontrollerUvedomleniy,
    ) -> None:
        self._khranilishche_prav = khranilishche_prav
        self._khranilishche_priglasheniy = khranilishche_priglasheniy
        self._uvedomleniya = uvedomleniya

    def proverit_dostup(
        self, polzovatel: Polzovatel, dokument: Dokument
    ) -> Optional[Rol]:
        pravo = self._khranilishche_prav.nayti_pravo(polzovatel, dokument)
        return pravo.rol if pravo is not None else None

    def poluchit_uchastnikov(self, dokument: Dokument) -> list[Polzovatel]:
        return self._khranilishche_prav.nayti_uchastnikov(dokument)

    def naznachit_avtora(self, dokument: Dokument, polzovatel: Polzovatel) -> None:
        pravo = PravoDostupa(
            id_prava=f"acl-{uuid.uuid4().hex[:8]}",
            rol=Rol.VLADELETS,
            polzovatel=polzovatel,
            dokument=dokument,
        )
        self._khranilishche_prav.zapisat_pravo(pravo)

    def priglasit_uchastnika(
        self,
        dokument: Dokument,
        otpravitel: Polzovatel,
        email: str,
        rol: Rol,
    ) -> Optional[Priglashenie]:
        clean_email = email.strip().lower()
        # п. 10.5: если адрес уже принадлежит участнику, изменить его роль
        for uchastnik in self.poluchit_uchastnikov(dokument):
            if uchastnik.email.strip().lower() == clean_email:
                if self.proverit_dostup(uchastnik, dokument) != Rol.VLADELETS:
                    self.izmenit_rol(dokument, otpravitel, uchastnik, rol)
                return None

        priglashenie = Priglashenie(
            id_priglasheniya=f"inv-{uuid.uuid4().hex[:8]}",
            email=clean_email,
            rol=rol,
            status=StatusPriglasheniya.OZHIDAET,
            data_sozdaniya=datetime.now(),
            dokument=dokument,
            otpravitel=otpravitel,
        )
        self._khranilishche_priglasheniy.zapisat_priglashenie(priglashenie)
        self._uvedomleniya.uvedomit_o_priglashenii(priglashenie)
        return priglashenie

    def poluchit_priglasheniya(self, polzovatel: Polzovatel) -> list[Priglashenie]:
        return self._khranilishche_priglasheniy.nayti_priglasheniya_po_email(
            polzovatel.email
        )

    def poluchit_priglasheniya_dokumenta(
        self, dokument: Dokument
    ) -> list[Priglashenie]:
        return self._khranilishche_priglasheniy.nayti_priglasheniya_po_dokumentu(
            dokument
        )

    def prinyat_priglashenie(
        self, priglashenie: Priglashenie, polzovatel: Polzovatel
    ) -> None:
        priglashenie.status = StatusPriglasheniya.PRINYATO
        self._khranilishche_priglasheniy.zapisat_priglashenie(priglashenie)
        pravo = PravoDostupa(
            id_prava=f"acl-{uuid.uuid4().hex[:8]}",
            rol=priglashenie.rol,
            polzovatel=polzovatel,
            dokument=priglashenie.dokument,
        )
        self._khranilishche_prav.zapisat_pravo(pravo)

    def otklonit_priglashenie(
        self, priglashenie: Priglashenie, polzovatel: Polzovatel
    ) -> None:
        priglashenie.status = StatusPriglasheniya.OTKLONENO
        self._khranilishche_priglasheniy.zapisat_priglashenie(priglashenie)

    def izmenit_rol(
        self,
        dokument: Dokument,
        initsiator: Polzovatel,
        uchastnik: Polzovatel,
        rol: Rol,
    ) -> None:
        rol_initsiatora = self.proverit_dostup(initsiator, dokument)
        if rol_initsiatora != Rol.VLADELETS:
            raise PermissionError("Только владелец документа может изменять роли.")
        pravo = PravoDostupa(
            id_prava=f"acl-{uuid.uuid4().hex[:8]}",
            rol=rol,
            polzovatel=uchastnik,
            dokument=dokument,
        )
        self._khranilishche_prav.zapisat_pravo(pravo)


class KontrollerUchetnykhZapisey:
    """Контроллер учётных записей (<<control>> КонтроллерУчётныхЗаписей, A.2)."""

    def __init__(
        self,
        khranilishche: IKhranilishchePolzovateley,
        uvedomleniya: KontrollerUvedomleniy,
    ) -> None:
        self._khranilishche = khranilishche
        self._uvedomleniya = uvedomleniya

    def _kheshirovat(self, parol: str) -> str:
        return hashlib.sha256(parol.encode("utf-8")).hexdigest()

    def zaregistrirovat(self, email: str, fio: str, parol: str) -> Polzovatel:
        clean_email = email.strip().lower()
        if not clean_email or not fio.strip() or len(parol) < 8:
            raise ValueError(
                "Заполните ФИО, email и пароль (не менее 8 символов)."
            )
        if self._khranilishche.nayti_po_email(clean_email) is not None:
            raise ValueError("Пользователь с таким email уже зарегистрирован.")
        polzovatel = Polzovatel(
            id_polzovatelya=f"u-{uuid.uuid4().hex[:8]}",
            fio=fio.strip(),
            email=clean_email,
            khesh_parolya=self._kheshirovat(parol),
            sistemnaya_rol=SistemnayaRol.POLZOVATEL,
            zablokirovan=False,
        )
        self._khranilishche.zapisat_polzovatelya(polzovatel)
        return polzovatel

    def avtorizovat(self, email: str, parol: str) -> Polzovatel:
        polzovatel = self._khranilishche.nayti_po_email(email)
        if polzovatel is None or not polzovatel.proverit_parol(parol):
            raise ValueError("Неверный email или пароль.")
        if polzovatel.zablokirovan:
            raise PermissionError(
                f"Учётная запись {polzovatel.email} заблокирована администратором."
            )
        return polzovatel

    def otpravit_priglashenie(self, priglashenie: Priglashenie) -> None:
        self._uvedomleniya.uvedomit_o_priglashenii(priglashenie)

    def zablokirovat_uchetnuyu_zapis(
        self, administrator: Polzovatel, email: str
    ) -> None:
        if administrator.sistemnaya_rol != SistemnayaRol.ADMINISTRATOR:
            raise PermissionError("Доступно только администратору платформы.")
        polzovatel = self._khranilishche.nayti_po_email(email)
        if polzovatel is not None and polzovatel.id_polzovatelya != administrator.id_polzovatelya:
            polzovatel.zablokirovan = True
            self._khranilishche.zapisat_polzovatelya(polzovatel)

    def razblokirovat_uchetnuyu_zapis(
        self, administrator: Polzovatel, email: str
    ) -> None:
        if administrator.sistemnaya_rol != SistemnayaRol.ADMINISTRATOR:
            raise PermissionError("Доступно только администратору платформы.")
        polzovatel = self._khranilishche.nayti_po_email(email)
        if polzovatel is not None:
            polzovatel.zablokirovan = False
            self._khranilishche.zapisat_polzovatelya(polzovatel)

    def poluchit_vsekh_polzovateley(
        self, administrator: Polzovatel
    ) -> list[Polzovatel]:
        if administrator.sistemnaya_rol != SistemnayaRol.ADMINISTRATOR:
            raise PermissionError("Доступно только администратору платформы.")
        return self._khranilishche.poluchit_vsekh()


class RedaktorDokumentov:
    """Центральный контроллер редактирования документов (<<control>> РедакторДокументов, A.2)."""

    def __init__(
        self,
        khranilishche: IKhranilishcheDokumentov,
        dostup: KontrollerDostupa,
        istoriya: KontrollerIstorii,
        kommentarii: KontrollerKommentariev,
        uvedomleniya: KontrollerUvedomleniy,
    ) -> None:
        self._khranilishche = khranilishche
        self._dostup = dostup
        self._istoriya = istoriya
        self._kommentarii = kommentarii
        self._uvedomleniya = uvedomleniya

    def sozdat_dokument(self, avtor: Polzovatel, nazvanie: str) -> Dokument:
        title = nazvanie.strip() or "Новый документ"
        now = datetime.now()
        dokument = Dokument(
            id_dokumenta=f"doc-{uuid.uuid4().hex[:8]}",
            nazvanie=title,
            soderzhimoe=f"{title}\n\nНачните вводить текст документа...",
            data_sozdaniya=now,
            avtor=avtor,
        )
        self._khranilishche.sokhranit_dokument(dokument)
        self._dostup.naznachit_avtora(dokument, avtor)
        self._istoriya.zafiksirovat_versiyu(
            dokument, IzmenenieTeksta(data_izmeneniya=now), avtor
        )
        return dokument

    def poluchit_dokumenty(self, polzovatel: Polzovatel) -> list[Dokument]:
        return self._khranilishche.nayti_dostupnye_dokumenty(polzovatel)

    def otkryt_dokument(
        self, polzovatel: Polzovatel, id_dokumenta: str
    ) -> RezultatOtkrytiya:
        dokument = self._khranilishche.zagruzit_dokument(id_dokumenta)
        if dokument is None:
            return RezultatOtkrytiya(
                dostup_razreshen=False,
                soobshchenie_ob_otkaze="Документ не найден.",
            )
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol is None:
            return RezultatOtkrytiya(
                dostup_razreshen=False,
                soobshchenie_ob_otkaze=(
                    f"У вас нет прав на документ «{dokument.nazvanie}». "
                    "Попросите владельца пригласить вас."
                ),
                dokument=dokument,
            )
        kommentarii = self._kommentarii.poluchit_kommentarii(dokument)
        return RezultatOtkrytiya(
            dostup_razreshen=True,
            rol=rol,
            dokument=dokument,
            kommentarii=kommentarii,
        )

    def sokhranit_izmenenie(
        self,
        polzovatel: Polzovatel,
        dokument: Dokument,
        izmenenie: IzmenenieDokumenta,
    ) -> RezultatPravki:
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol not in (Rol.VLADELETS, Rol.REDAKTOR):
            return RezultatPravki(
                prinyata=False,
                soobshchenie_ob_otkaze=self._sformirovat_otkaz(rol, Rol.REDAKTOR),
            )
        self._khranilishche.zapisat_soderzhimoe(dokument, izmenenie)
        versiya = self._istoriya.zafiksirovat_versiyu(
            dokument, izmenenie, polzovatel
        )
        self._uvedomleniya.uvedomit_ob_izmenenii(dokument, polzovatel)
        return RezultatPravki(prinyata=True, obnovlennaya_versiya=versiya)

    def dobavit_kommentariy(
        self,
        polzovatel: Polzovatel,
        dokument: Dokument,
        tekst: str,
        fragment: Fragment,
        roditel: Optional[Kommentariy] = None,
    ) -> Optional[Kommentariy]:
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol not in (Rol.VLADELETS, Rol.REDAKTOR, Rol.KOMMENTATOR):
            return None
        kommentariy = self._kommentarii.sokhranit_kommentariy(
            dokument, polzovatel, tekst, fragment, roditel
        )
        self._uvedomleniya.uvedomit_o_kommentarii(dokument, kommentariy)
        return kommentariy

    def poluchit_versii(
        self, polzovatel: Polzovatel, dokument: Dokument
    ) -> list[Versiya]:
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol is None:
            return []
        return self._istoriya.poluchit_versii(dokument)

    def vosstanovit_versiyu(
        self, polzovatel: Polzovatel, dokument: Dokument, versiya: Versiya
    ) -> RezultatPravki:
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol not in (Rol.VLADELETS, Rol.REDAKTOR):
            return RezultatPravki(
                prinyata=False,
                soobshchenie_ob_otkaze=self._sformirovat_otkaz(rol, Rol.REDAKTOR),
            )
        izmenenie = IzmenenieTeksta(
            data_izmeneniya=datetime.now(),
            pozitsiya=0,
            vstavlennyy_tekst=versiya.soderzhimoe,
            udaleno_simvolov=len(dokument.soderzhimoe),
        )
        self._khranilishche.zapisat_soderzhimoe(dokument, izmenenie)
        novaya_versiya = self._istoriya.zafiksirovat_versiyu(
            dokument, izmenenie, polzovatel
        )
        self._uvedomleniya.uvedomit_ob_izmenenii(dokument, polzovatel)
        return RezultatPravki(prinyata=True, obnovlennaya_versiya=novaya_versiya)

    def udalit_dokument(
        self, polzovatel: Polzovatel, dokument: Dokument
    ) -> RezultatPravki:
        rol = self._dostup.proverit_dostup(polzovatel, dokument)
        if rol != Rol.VLADELETS:
            return RezultatPravki(
                prinyata=False,
                soobshchenie_ob_otkaze=self._sformirovat_otkaz(rol, Rol.VLADELETS),
            )
        self._khranilishche.udalit_dokument(dokument.id_dokumenta)
        return RezultatPravki(prinyata=True)

    def _sformirovat_otkaz(
        self, rol: Optional[Rol], trebuemaya_rol: Rol
    ) -> str:
        tek = rol.value if rol is not None else "НЕТ ДОСТУПА"
        return (
            f"Недостаточно прав (ваша роль: {tek}, требуется: {trebuemaya_rol.value})."
        )
