# СоДок — Платформа для совместного создания и редактирования документов

Лабораторная работа №2 по дисциплине «Объектное моделирование интеллектуальных систем» (ОМИС).
Реализация базовой объектной модели (диаграммы `A.1–A.5`) на языке **Python** (`tkinter`, без внешних зависимостей) с транслитерацией идентификаторов модели.

---

## Структура проекта

- [`main.py`](main.py) — точка входа (`Prilozhenie` / `<<main>> Приложение`, диаграмма `A.5`).
- `sodok/model/data.py` — перечисления (`SistemnayaRol`, `Rol`, `TipUvedomleniya`, `StatusPriglasheniya`) и классы данных (`Polzovatel`, `Dokument`, `PravoDostupa`, `IzmenenieDokumenta`, `IzmenenieTeksta`, `Versiya`, `Fragment`, `Kommentariy`, `Priglashenie`, `Uvedomlenie`, `RezultatOtkrytiya`, `RezultatPravki`, диаграмма `A.1`).
- `sodok/model/storage.py` — интерфейсы `IKhranilishche*` и реализации `Khranilishche*` в памяти с демо-данными (диаграмма `A.1`).
- `sodok/controllers.py` — контроллеры `RedaktorDokumentov`, `KontrollerDostupa`, `KontrollerIstorii`, `KontrollerKommentariev`, `KontrollerUvedomleniy`, `KontrollerUchetnykhZapisey` (диаграмма `A.2`).
- `sodok/infrastructure/mail.py` — интерфейс `IOtpravitelPisem` и консольная заглушка `SMTPOtpravitel` (диаграммы `A.2`, `A.4`).
- `sodok/infrastructure/injector.py` — DI-контейнер `KonteynerZavisimostey` (`<<injector>>`, диаграмма `A.4`).
- `sodok/ui/interfaces.py` — `KontekstSeansa`, `IPoluchatelUvedomleniy` и интерфейсы представлений `IPredstavlenie*` (диаграмма `A.3`).
- `sodok/ui/views.py` — конкретные `<<UI>>`-классы на `tkinter` (`GlavnoeOknoUI`, `UIDostup`, `UIIstoriyaVersiy`, `UIOtkazVDostupe`, `UIOshibka`), реализующие все 10 макетов раздела 10 и переходы диаграммы состояний (раздел 9.1).
- [`АНАЛИЗ_И_ОШИБКИ.md`](АНАЛИЗ_И_ОШИБКИ.md) — подробный список ошибок и несоответствий исходной объектной модели согласно Приложению 3 (Задание 1).

---

## Запуск

Требуется Python 3.10+ (используется только стандартная библиотека `tkinter`):

```bash
python main.py
```

### Демо-аккаунты (пароль `12345678`)

- **Администратор:** `anna.ivanova@mail.ru` (доступ к разделу «Учётные записи», владелец/редактор/комментатор/читатель в разных документах).
- **Соавтор:** `p.kozlov@mail.ru`.
- **Заблокированный пользователь:** `spam.orlov@mail.ru` (демонстрирует экран `UI_Ошибка`).

### Реализованные экраны и переходы

1. `UI_Вход` ↔ `UI_Регистрация` ↔ `UI_Ошибка`
2. `UI_МоиДокументы` (список документов, поиск, сортировка, создание/удаление документа, проверка `UI_ОтказВДоступе` на закрытом документе «Бюджет 2027»)
3. `UI_Редактор` + `UI_Комментарии` (просмотр/правка текста с контролем ролей, ответы на комментарии)
4. `UI_Доступ` (приглашение участников, смена ролей владельцем)
5. `UI_ИсторияВерсий` (просмотр и восстановление версий)
6. `UI_Приглашения` (принятие/отклонение входящих приглашений)
7. `UI_Уведомления` (фильтрация, отметка прочтения, переход к документу/приглашениям)
8. `UI_Администрирование` (список учётных записей, блокировка/разблокировка)
