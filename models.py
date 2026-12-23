from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List, Optional

from enums import MembershipStatus, MembershipType, TrainingStatus


@dataclass
class Member:
    """Модель клієнта спортивного клубу."""

    member_id: int
    last_name: str
    first_name: str
    phone: str
    email: str
    visits_count: int = 0

    def __post_init__(self) -> None:
        self.last_name = self.last_name.strip()
        self.first_name = self.first_name.strip()
        self.phone = self.phone.strip()
        self.email = self.email.strip()
        if not self.last_name or not self.first_name:
            raise ValueError("Прізвище та ім'я клієнта не можуть бути порожніми.")
        if "@" not in self.email or "." not in self.email:
            raise ValueError("Некоректний формат електронної пошти.")
        if self.visits_count < 0:
            raise ValueError("Кількість відвідувань не може бути від'ємною.")

    @property
    def full_name(self) -> str:
        return f"{self.last_name} {self.first_name}"

    def __str__(self) -> str:
        return f"{self.full_name} (ID: {self.member_id}, тел.: {self.phone}, візитів: {self.visits_count})"


@dataclass
class Trainer:
    """Модель тренера спортивного клубу."""

    trainer_id: int
    last_name: str
    first_name: str
    specialization: str
    experience_years: int = 1

    def __post_init__(self) -> None:
        self.last_name = self.last_name.strip()
        self.first_name = self.first_name.strip()
        if not self.last_name or not self.first_name:
            raise ValueError("Прізвище та ім'я тренера не можуть бути порожніми.")
        if self.experience_years < 0:
            raise ValueError("Стаж тренера не може бути від'ємним.")

    @property
    def full_name(self) -> str:
        return f"{self.last_name} {self.first_name}"

    def __str__(self) -> str:
        return f"{self.full_name} — {self.specialization} (стаж: {self.experience_years} р.)"


@dataclass
class TrainingSession:
    """Модель тренувального заняття."""

    session_id: int
    title: str
    trainer_surname: str
    member_surname: str
    session_date: date
    status: TrainingStatus = TrainingStatus.SCHEDULED

    def __post_init__(self) -> None:
        self.title = self.title.strip()
        if not self.title:
            raise ValueError("Назва тренування не може бути порожньою.")

    def __str__(self) -> str:
        return (
            f"[{self.session_id}] {self.title} | Клієнт: {self.member_surname} | "
            f"Тренер: {self.trainer_surname} | Дата: {self.session_date} | Статус: {self.status.value}"
        )


class Membership:
    """Базовий клас абонемента з інкапсуляцією та валідацією."""

    def __init__(
        self,
        membership_id: int,
        member: Member,
        price: float,
        duration_days: int,
        membership_type: MembershipType,
        start_date: Optional[date] = None,
        status: MembershipStatus = MembershipStatus.ACTIVE,
    ) -> None:
        self._membership_id = membership_id
        self._member = member
        self._membership_type = membership_type
        self._status = status
        self._start_date = start_date or date.today()
        self._price = 0.0
        self._duration_days = 0
        self.price = price
        self.duration_days = duration_days

    @property
    def membership_id(self) -> int:
        return self._membership_id

    @property
    def member(self) -> Member:
        return self._member

    @property
    def membership_type(self) -> MembershipType:
        return self._membership_type

    @property
    def status(self) -> MembershipStatus:
        return self._status

    @status.setter
    def status(self, new_status: MembershipStatus) -> None:
        if not isinstance(new_status, MembershipStatus):
            raise TypeError("Статус має бути екземпляром MembershipStatus.")
        self._status = new_status

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        if not isinstance(value, (int, float)):
            raise TypeError("Вартість абонемента має бути числом.")
        if value <= 0:
            raise ValueError("Вартість абонемента повинна бути більшою за нуль.")
        self._price = float(value)

    @property
    def duration_days(self) -> int:
        return self._duration_days

    @duration_days.setter
    def duration_days(self, days: int) -> None:
        if not isinstance(days, int):
            raise TypeError("Тривалість абонемента має бути цілим числом днів.")
        if days <= 0 or days > 730:
            raise ValueError("Тривалість абонемента має бути в межах від 1 до 730 днів.")
        self._duration_days = days

    @property
    def start_date(self) -> date:
        return self._start_date

    @property
    def end_date(self) -> date:
        return self._start_date + timedelta(days=self._duration_days)

    @property
    def days_left(self) -> int:
        return (self.end_date - date.today()).days

    def get_available_services(self) -> List[str]:
        """Поліморфний метод визначення доступних послуг клубу."""
        return ["Тренажерна зала", "Роздягальня та душові"]

    def calculate_final_price(self, discount_percent: float = 0.0) -> float:
        """Обчислення фінальної вартості з урахуванням знижки."""
        if not (0 <= discount_percent <= 50):
            raise ValueError("Знижка повинна бути в межах від 0% до 50%.")
        return round(self._price * (1 - discount_percent / 100.0), 2)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Membership):
            return NotImplemented
        return self._price < other._price

    def __le__(self, other: object) -> bool:
        if not isinstance(other, Membership):
            return NotImplemented
        return self._price <= other._price

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Membership):
            return NotImplemented
        return self._price == other._price and self._membership_type == other._membership_type

    def __str__(self) -> str:
        services = ", ".join(self.get_available_services())
        return (
            f"Абонемент #{self._membership_id} | Клієнт: {self._member.full_name} | "
            f"Тип: {self._membership_type.value} | Ціна: {self._price:.2f} грн | "
            f"Статус: {self._status.value} | Діє до: {self.end_date} | Послуги: {services}"
        )

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(id={self._membership_id}, "
            f"member='{self._member.last_name}', price={self._price}, "
            f"status={self._status.name})"
        )


class BasicMembership(Membership):
    """Базовий абонемент із доступом до основних зон клубу."""

    def __init__(
        self,
        membership_id: int,
        member: Member,
        price: float,
        duration_days: int = 30,
        start_date: Optional[date] = None,
        status: MembershipStatus = MembershipStatus.ACTIVE,
        morning_only: bool = False,
    ) -> None:
        super().__init__(
            membership_id=membership_id,
            member=member,
            price=price,
            duration_days=duration_days,
            membership_type=MembershipType.BASIC,
            start_date=start_date,
            status=status,
        )
        self._morning_only = morning_only

    @property
    def morning_only(self) -> bool:
        return self._morning_only

    def get_available_services(self) -> List[str]:
        services = ["Тренажерна зала", "Кардіозона", "Роздягальня"]
        if self._morning_only:
            services.append("Ранковий доступ (07:00–12:00)")
        return services


class PremiumMembership(Membership):
    """Преміум-абонемент із розширеним пакетом послуг та персональними тренуваннями."""

    def __init__(
        self,
        membership_id: int,
        member: Member,
        price: float,
        duration_days: int = 30,
        start_date: Optional[date] = None,
        status: MembershipStatus = MembershipStatus.ACTIVE,
        personal_trainings_included: int = 4,
    ) -> None:
        super().__init__(
            membership_id=membership_id,
            member=member,
            price=price,
            duration_days=duration_days,
            membership_type=MembershipType.PREMIUM,
            start_date=start_date,
            status=status,
        )
        if personal_trainings_included < 0:
            raise ValueError("Кількість персональних тренувань не може бути від'ємною.")
        self._personal_trainings_included = personal_trainings_included

    @property
    def personal_trainings_included(self) -> int:
        return self._personal_trainings_included

    def get_available_services(self) -> List[str]:
        return [
            "Тренажерна зала",
            "Кардіозона",
            "Басейн і SPA-зона",
            "Групові заняття",
            f"Персональні тренування ({self._personal_trainings_included} шт.)",
        ]
