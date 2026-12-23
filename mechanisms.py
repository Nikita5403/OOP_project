from datetime import datetime
from typing import Dict, Generator, Iterable, List, Optional

from enums import MembershipStatus
from models import Member, Membership


class ActiveMemberIterator:
    """Власний ітератор для обходу клієнтів з активними абонементами."""

    def __init__(self, memberships: List[Membership]) -> None:
        self._active_memberships = [
            m for m in memberships if m.status == MembershipStatus.ACTIVE
        ]
        self._index = 0

    def __iter__(self) -> "ActiveMemberIterator":
        return self

    def __next__(self) -> Membership:
        if self._index >= len(self._active_memberships):
            raise StopIteration
        current = self._active_memberships[self._index]
        self._index += 1
        return current


def expiring_memberships(
    memberships: Iterable[Membership], threshold_days: int = 7
) -> Generator[Membership, None, None]:
    """Генератор абонементів, термін дії яких завершується найближчим часом."""
    if threshold_days < 0:
        raise ValueError("Поріг днів не може бути від'ємним.")
    for membership in memberships:
        if (
            membership.status == MembershipStatus.ACTIVE
            and 0 <= membership.days_left <= threshold_days
        ):
            yield membership


class DiscountCalculator:
    """Функтор для розрахунку вартості абонемента зі знижкою."""

    def __init__(self, basic_discount: float = 5.0, premium_discount: float = 10.0) -> None:
        self.basic_discount = basic_discount
        self.premium_discount = premium_discount

    def __call__(self, membership: Membership) -> float:
        from enums import MembershipType

        discount = (
            self.premium_discount
            if membership.membership_type == MembershipType.PREMIUM
            else self.basic_discount
        )
        return membership.calculate_final_price(discount)


class AttendanceSession:
    """Контекстний менеджер для транзакційної реєстрації відвідування клієнта."""

    def __init__(
        self,
        membership: Membership,
        attendance_log: List[Dict[str, str]],
        activity: str = "Тренажерна зала",
        verbose: bool = False,
    ) -> None:
        self._membership = membership
        self._attendance_log = attendance_log
        self._activity = activity
        self._verbose = verbose
        self._previous_visits: Optional[int] = None
        self._entry_added = False

    def __enter__(self) -> Member:
        if self._membership.status != MembershipStatus.ACTIVE:
            raise ValueError(
                f"Неможливо зареєструвати відвідування: абонемент клієнта "
                f"{self._membership.member.full_name} має статус '{self._membership.status.value}'."
            )
        if self._membership.days_left < 0:
            raise ValueError(
                f"Термін дії абонемента клієнта {self._membership.member.full_name} вже минув."
            )

        self._previous_visits = self._membership.member.visits_count
        self._membership.member.visits_count += 1
        record = {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "last_name": self._membership.member.last_name,
            "first_name": self._membership.member.first_name,
            "membership_type": self._membership.membership_type.value,
            "activity": self._activity,
            "total_visits": str(self._membership.member.visits_count),
        }
        self._attendance_log.append(record)
        self._entry_added = True
        if self._verbose:
            print(
                f"-> [ENTER] Початок реєстрації для {self._membership.member.full_name} "
                f"({self._activity}). Візитів: {self._previous_visits} -> {self._membership.member.visits_count}"
            )
        return self._membership.member

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if exc_type is not None:
            if self._previous_visits is not None:
                self._membership.member.visits_count = self._previous_visits
            if self._entry_added and self._attendance_log:
                self._attendance_log.pop()
            if self._verbose:
                print(f"<- [EXIT | ПОМИЛКА] Збій: {exc_val}")
                print(
                    f"   Відкат (Rollback) виконано: лічильник візитів повернено до {self._membership.member.visits_count}, "
                    f"запис із журналу видалено."
                )
            return False
        if self._verbose:
            print(f"<- [EXIT | УСПІХ] Відвідування підтверджено. Загальна кількість візитів: {self._membership.member.visits_count}")
        return False
