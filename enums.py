from enum import Enum


class MembershipType(Enum):
    """Типи абонементів спортивного клубу."""

    BASIC = "Базовий"
    PREMIUM = "Преміум"


class MembershipStatus(Enum):
    """Можливі стани абонемента клієнта."""

    ACTIVE = "Активний"
    EXPIRED = "Завершений"
    FROZEN = "Заморожений"
    CANCELLED = "Скасований"


class TrainingStatus(Enum):
    """Статуси тренувального заняття."""

    SCHEDULED = "Заплановано"
    COMPLETED = "Проведено"
    CANCELLED = "Скасовано"
