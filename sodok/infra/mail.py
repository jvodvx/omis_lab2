"""Интерфейс IОтправительПисем и заглушка SMTPОтправитель (диаграммы A.2, A.4)."""

from abc import ABC, abstractmethod


class IOtpravitelPisem(ABC):
    """Интерфейс IОтправительПисем."""

    @abstractmethod
    def otpravit(self, email: str, tema: str, tekst: str) -> None: ...


class SMTPOtpravitel(IOtpravitelPisem):
    """Учебная заглушка SMTPОтправитель: выводит письмо в консоль (раздел 11.3)."""

    def otpravit(self, email: str, tema: str, tekst: str) -> None:
        print(f"[SMTP] Кому: {email} | Тема: {tema} | Текст: {tekst}")
