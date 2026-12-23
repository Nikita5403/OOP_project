# Система управління спортивним клубом (Варіант 8)

Консольний застосунок на Python 3.10+, розроблений у межах курсової роботи з дисципліни «Об’єктно-орієнтоване програмування».

## Структура проєкту
- `main.py` — точка входу в програму.
- `cli.py` — консольне меню з пошуком клієнтів за прізвищем та обробкою помилок.
- `manager.py` — бізнес-логіка (`SportClubManager`, `__getitem__`, CRUD, аналітика).
- `models.py` — датакласи (`Member`, `Trainer`, `TrainingSession`) та ієрархія абонементів (`Membership`, `BasicMembership`, `PremiumMembership`).
- `mechanisms.py` — власний ітератор (`ActiveMemberIterator`), генератор (`expiring_memberships`), функтор (`DiscountCalculator`), контекстний менеджер (`AttendanceSession`).
- `storage.py` — персистентність (`pickle`), налаштування (`JSON`), експорт статистики (`CSV`).
- `enums.py` — перелічувані типи (`MembershipType`, `MembershipStatus`, `TrainingStatus`).

## Запуск
```bash
python main.py
```
