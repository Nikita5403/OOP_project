from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Union

from enums import MembershipStatus, MembershipType, TrainingStatus
from mechanisms import (
    ActiveMemberIterator,
    AttendanceSession,
    DiscountCalculator,
    expiring_memberships,
)
from models import (
    BasicMembership,
    Member,
    Membership,
    PremiumMembership,
    Trainer,
    TrainingSession,
)
from storage import ConfigManager, CsvReportExporter, PickleStorage


class SportClubManager:
    """Головний менеджер бізнес-логіки спортивного клубу."""

    def __init__(self, config_path: str = "config.json") -> None:
        self._config_manager = ConfigManager(config_path)
        self._config: Dict[str, Any] = self._config_manager.load()
        self._memberships: List[Membership] = []
        self._trainers: List[Trainer] = []
        self._sessions: List[TrainingSession] = []
        self._attendance_log: List[Dict[str, str]] = []
        self._next_id: int = 1
        self._next_session_id: int = 1
        self._discount_calc = DiscountCalculator(
            basic_discount=float(self._config["basic_discount"]),
            premium_discount=float(self._config["premium_discount"]),
        )

    @property
    def config(self) -> Dict[str, Any]:
        return dict(self._config)

    @property
    def memberships(self) -> List[Membership]:
        return list(self._memberships)

    @property
    def trainers(self) -> List[Trainer]:
        return list(self._trainers)

    @property
    def sessions(self) -> List[TrainingSession]:
        return list(self._sessions)

    @property
    def attendance_log(self) -> List[Dict[str, str]]:
        return list(self._attendance_log)

    def __len__(self) -> int:
        return len(self._memberships)

    def __getitem__(self, key: Union[int, str]) -> Membership:
        """Доступ до абонемента за індексом або прізвищем клієнта."""
        if isinstance(key, int):
            if key < 0 or key >= len(self._memberships):
                raise IndexError(f"Абонемента з індексом {key} не існує.")
            return self._memberships[key]
        if isinstance(key, str):
            query = key.strip().lower()
            for membership in self._memberships:
                if membership.member.last_name.lower() == query:
                    return membership
            raise KeyError(f"Клієнта з прізвищем '{key}' не знайдено.")
        raise TypeError("Ключ пошуку має бути цілим числом (індекс) або рядком (прізвище).")

    def seed_demo_data(self) -> None:
        """Ініціалізація початкових демонстраційних записів клубу."""
        if self._memberships or self._trainers:
            return
        self.add_trainer("Коваленко", "Олександр", "Силові тренування", 7)
        self.add_trainer("Мельник", "Ірина", "Функціональний тренінг та йога", 5)

        today = date.today()
        self.add_member_with_membership(
            last_name="Лисенко",
            first_name="Микита",
            phone="+380671112233",
            email="nikitalysenko@gmail.com",
            membership_type=MembershipType.PREMIUM,
            price=2400.0,
            duration_days=30,
            start_date=today - timedelta(days=25),
            personal_trainings=6,
        )
        self.add_member_with_membership(
            last_name="Шевченко",
            first_name="Олена",
            phone="+380502223344",
            email="shevchenko.o@gmail.com",
            membership_type=MembershipType.BASIC,
            price=1200.0,
            duration_days=30,
            start_date=today - timedelta(days=10),
            morning_only=True,
        )
        self.add_member_with_membership(
            last_name="Бондар",
            first_name="Дмитро",
            phone="+380633334455",
            email="bondar.d@gmail.com",
            membership_type=MembershipType.PREMIUM,
            price=2800.0,
            duration_days=30,
            start_date=today - timedelta(days=27),
            personal_trainings=8,
        )
        self.add_member_with_membership(
            last_name="Ткаченко",
            first_name="Анна",
            phone="+380934445566",
            email="tkachenko.a@gmail.com",
            membership_type=MembershipType.BASIC,
            price=1100.0,
            duration_days=30,
            start_date=today - timedelta(days=5),
            status=MembershipStatus.FROZEN,
        )
        self.schedule_training("Силовий тренінг", "Лисенко", "Коваленко", today + timedelta(days=1))
        self.schedule_training("Ранкова йога", "Шевченко", "Мельник", today + timedelta(days=2))

    def add_trainer(
        self, last_name: str, first_name: str, specialization: str, experience_years: int
    ) -> Trainer:
        trainer = Trainer(
            trainer_id=len(self._trainers) + 1,
            last_name=last_name,
            first_name=first_name,
            specialization=specialization,
            experience_years=experience_years,
        )
        self._trainers.append(trainer)
        return trainer

    def add_member_with_membership(
        self,
        last_name: str,
        first_name: str,
        phone: str,
        email: str,
        membership_type: MembershipType,
        price: float,
        duration_days: int = 30,
        start_date: Optional[date] = None,
        status: MembershipStatus = MembershipStatus.ACTIVE,
        morning_only: bool = False,
        personal_trainings: int = 4,
    ) -> Membership:
        current_id = self._next_id
        member = Member(
            member_id=current_id,
            last_name=last_name,
            first_name=first_name,
            phone=phone,
            email=email,
        )
        if membership_type == MembershipType.PREMIUM:
            membership: Membership = PremiumMembership(
                membership_id=current_id,
                member=member,
                price=price,
                duration_days=duration_days,
                start_date=start_date,
                status=status,
                personal_trainings_included=personal_trainings,
            )
        else:
            membership = BasicMembership(
                membership_id=current_id,
                member=member,
                price=price,
                duration_days=duration_days,
                start_date=start_date,
                status=status,
                morning_only=morning_only,
            )
        self._memberships.append(membership)
        self._next_id += 1
        return membership

    def find_by_surname(self, surname_query: str) -> List[Membership]:
        """Пошук клієнтів та їхніх абонементів за прізвищем (повний або частковий збіг)."""
        query = surname_query.strip().lower()
        if not query:
            raise ValueError("Прізвище для пошуку не може бути порожнім.")
        return [
            m for m in self._memberships if query in m.member.last_name.lower()
        ]

    def update_membership(
        self,
        membership: Membership,
        new_price: Optional[float] = None,
        new_duration: Optional[int] = None,
        new_status: Optional[MembershipStatus] = None,
        new_phone: Optional[str] = None,
    ) -> Membership:
        if new_price is not None:
            membership.price = new_price
        if new_duration is not None:
            membership.duration_days = new_duration
        if new_status is not None:
            membership.status = new_status
        if new_phone is not None and new_phone.strip():
            membership.member.phone = new_phone.strip()
        return membership

    def remove_membership(self, membership: Membership) -> None:
        self._memberships.remove(membership)

    def sort_by_price(self, descending: bool = False) -> List[Membership]:
        """Сортування абонементів за вартістю з використанням __lt__."""
        return sorted(self._memberships, reverse=descending)

    def filter_by_status(self, status: MembershipStatus) -> List[Membership]:
        return [m for m in self._memberships if m.status == status]

    def get_active_iterator(self) -> ActiveMemberIterator:
        return ActiveMemberIterator(self._memberships)

    def get_expiring_memberships(self, threshold_days: Optional[int] = None):
        days = (
            threshold_days
            if threshold_days is not None
            else int(self._config["expiring_threshold_days"])
        )
        return expiring_memberships(self._memberships, threshold_days=days)

    def get_discounted_price(self, membership: Membership) -> float:
        return self._discount_calc(membership)

    def register_attendance(
        self,
        membership: Membership,
        activity: str = "Тренажерна зала",
        simulate_error: bool = False,
        verbose: bool = False,
    ) -> Member:
        """Реєстрація відвідування через контекстний менеджер із підтримкою відкату."""
        with AttendanceSession(
            membership, self._attendance_log, activity=activity, verbose=verbose
        ) as member:
            if simulate_error:
                raise RuntimeError("Збій турнікета під час фіксації входу.")
            return member

    def schedule_training(
        self, title: str, member_surname: str, trainer_surname: str, session_date: date
    ) -> TrainingSession:
        session = TrainingSession(
            session_id=self._next_session_id,
            title=title,
            trainer_surname=trainer_surname,
            member_surname=member_surname,
            session_date=session_date,
        )
        self._sessions.append(session)
        self._next_session_id += 1
        return session

    def update_training_status(self, session_id: int, new_status: TrainingStatus) -> TrainingSession:
        for session in self._sessions:
            if session.session_id == session_id:
                session.status = new_status
                return session
        raise KeyError(f"Тренування #{session_id} не знайдено.")

    def get_statistics(self) -> Dict[str, Any]:
        total = len(self._memberships)
        active = sum(1 for m in self._memberships if m.status == MembershipStatus.ACTIVE)
        basic = sum(1 for m in self._memberships if m.membership_type == MembershipType.BASIC)
        premium = sum(1 for m in self._memberships if m.membership_type == MembershipType.PREMIUM)
        total_revenue = sum(m.price for m in self._memberships)
        discounted_revenue = sum(self.get_discounted_price(m) for m in self._memberships)
        total_visits = sum(m.member.visits_count for m in self._memberships)
        avg_price = round(total_revenue / total, 2) if total else 0.0
        return {
            "total_memberships": total,
            "active_memberships": active,
            "basic_count": basic,
            "premium_count": premium,
            "total_revenue": round(total_revenue, 2),
            "discounted_revenue": round(discounted_revenue, 2),
            "average_price": avg_price,
            "total_visits": total_visits,
            "scheduled_sessions": sum(
                1 for s in self._sessions if s.status == TrainingStatus.SCHEDULED
            ),
        }

    def save_data(self, file_path: Optional[str] = None) -> str:
        target = file_path or self._config["data_file"]
        state = {
            "memberships": self._memberships,
            "trainers": self._trainers,
            "sessions": self._sessions,
            "attendance_log": self._attendance_log,
            "next_id": self._next_id,
            "next_session_id": self._next_session_id,
        }
        PickleStorage.save_state(target, state)
        return target

    def load_data(self, file_path: Optional[str] = None) -> str:
        target = file_path or self._config["data_file"]
        state = PickleStorage.load_state(target)
        self._memberships = state["memberships"]
        self._trainers = state["trainers"]
        self._sessions = state["sessions"]
        self._attendance_log = state["attendance_log"]
        self._next_id = state["next_id"]
        self._next_session_id = state["next_session_id"]
        return target

    def export_attendance_csv(self, file_path: Optional[str] = None) -> tuple[str, int]:
        target = file_path or self._config["csv_file"]
        count = CsvReportExporter.export_attendance(target, self._attendance_log)
        return target, count

    def update_config(
        self,
        basic_discount: Optional[float] = None,
        premium_discount: Optional[float] = None,
        expiring_threshold_days: Optional[int] = None,
    ) -> Dict[str, Any]:
        if basic_discount is not None:
            if not (0 <= basic_discount <= 50):
                raise ValueError("Знижка для базового абонемента має бути від 0 до 50%.")
            self._config["basic_discount"] = basic_discount
        if premium_discount is not None:
            if not (0 <= premium_discount <= 50):
                raise ValueError("Знижка для преміум-абонемента має бути від 0 до 50%.")
            self._config["premium_discount"] = premium_discount
        if expiring_threshold_days is not None:
            if expiring_threshold_days < 0:
                raise ValueError("Поріг днів не може бути від'ємним.")
            self._config["expiring_threshold_days"] = expiring_threshold_days
        self._discount_calc = DiscountCalculator(
            basic_discount=float(self._config["basic_discount"]),
            premium_discount=float(self._config["premium_discount"]),
        )
        self._config_manager.save(self._config)
        return dict(self._config)
