# СоДок — Платформа для совместного создания и редактирования документов

Лабораторная работа №2 по дисциплине «Объектное моделирование интеллектуальных систем» (ОМИС).
Реализация базовой объектной модели (`A.1–A.5`) на языке **Python** (`tkinter`, без внешних зависимостей) с транслитерацией идентификаторов модели и структурой каталогов согласно п. 11.6 (`domain`, `controller`, `ui`, `infra`).

---

## Структура проекта

- [`main.py`](main.py) — точка входа (`Prilozhenie` / `<<main>> Приложение`, диаграмма `A.5`).
- `sodok/domain/data.py` — перечисления (`SistemnayaRol`, `Rol`, `TipUvedomleniya`, `StatusPriglasheniya`) и классы данных (`Polzovatel`, `Dokument`, `PravoDostupa`, `IzmenenieDokumenta`, `IzmenenieTeksta`, `Versiya`, `Fragment`, `Kommentariy`, `Priglashenie`, `Uvedomlenie`, `RezultatOtkrytiya`, `RezultatPravki`, диаграмма `A.1`).
- `sodok/domain/storage.py` — интерфейсы `IKhranilishche*` и реализации `Khranilishche*` в памяти с демо-данными (диаграмма `A.1`).
- `sodok/controller/controllers.py` — контроллеры `RedaktorDokumentov`, `KontrollerDostupa`, `KontrollerIstorii`, `KontrollerKommentariev`, `KontrollerUvedomleniy`, `KontrollerUchetnykhZapisey` (диаграмма `A.2`).
- `sodok/infra/mail.py` — интерфейс `IOtpravitelPisem` и консольная заглушка `SMTPOtpravitel` (диаграммы `A.2`, `A.4`).
- `sodok/infra/injector.py` — DI-контейнер `KonteynerZavisimostey` (`<<injector>>`, диаграмма `A.4`).
- `sodok/ui/interfaces.py` — `KontekstSeansa`, `IPoluchatelUvedomleniy` и интерфейсы представлений `IPredstavlenie*` (диаграмма `A.3`).
- `sodok/ui/widgets.py` — векторные компоненты с поддержкой Windows DPI (`enable_dpi_awareness`).
- `sodok/ui/views.py` — конкретные `<<UI>>`-классы (`GlavnoeOknoUI`, `UIDostup`, `UIIstoriyaVersiy`, `UIOtkazVDostupe`, `UIOshibka`), соответствующие макетам раздела 10 и переходам диаграммы состояний (раздел 9.1).
- [`АНАЛИЗ_И_ОШИБКИ.md`](АНАЛИЗ_И_ОШИБКИ.md) — список ошибок и несоответствий исходной объектной модели по Приложению 3 (Задание 1).

---

## Запуск

Требуется Python 3.11+ (используется стандартная библиотека `tkinter`):

```bash
python main.py
```
