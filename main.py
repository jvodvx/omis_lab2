"""Точка входа в систему (<<main>> Приложение, диаграмма A.5)."""

import sys

from sodok.infrastructure.injector import KonteynerZavisimostey


class Prilozhenie:
    """Класс Приложение (<<main>>) — точка входа."""

    @staticmethod
    def _sozdat_inzhektor() -> KonteynerZavisimostey:
        return KonteynerZavisimostey()

    @staticmethod
    def main(args: list[str] | None = None) -> None:
        _ = args
        inzhektor = Prilozhenie._sozdat_inzhektor()
        okno = inzhektor.sozdat_interfeys()
        okno.mainloop()  # type: ignore[attr-defined]


if __name__ == "__main__":
    Prilozhenie.main(sys.argv[1:])
