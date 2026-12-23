from datetime import date
from typing import Optional

from enums import MembershipStatus, MembershipType, TrainingStatus
from manager import SportClubManager
from models import Membership


class SportClubCLI:
    """Консольний інтерфейс користувача для управління спортивним клубом."""

    def __init__(self, manager: SportClubManager) -> None:
        self._manager = manager

    def _select_by_surname(self, prompt: str = "Введіть прізвище клієнта: ") -> Optional[Membership]:
        surname = input(prompt).strip()
        matches = self._manager.find_by_surname(surname)
        if not matches:
            print(f"Клієнта з прізвищем '{surname}' не знайдено.")
            return None
        if len(matches) == 1:
            return matches[0]
        print(f"Знайдено кілька клієнтів за запитом '{surname}':")
        for idx, item in enumerate(matches, start=1):
            print(f"  {idx}. {item.member.full_name} ({item.membership_type.value}, {item.status.value})")
        choice = int(input("Оберіть номер клієнта: "))
        if choice < 1 or choice > len(matches):
            raise ValueError("Обрано некоректний номер зі списку.")
        return matches[choice - 1]

    def print_menu(self) -> None:
        club_name = self._manager.config.get("club_name", "Спортивний клуб")
        print(f"\n=== {club_name} — Головне меню ===")
        print("1. Додати клієнта та оформити абонемент")
        print("2. Переглянути всі абонементи (__str__ / __repr__)")
        print("3. Пошук клієнта за прізвищем")
        print("4. Редагувати абонемент або змінити статус (за прізвищем)")
        print("5. Видалити абонемент (за прізвищем)")
        print("6. Сортувати за вартістю / фільтрувати за статусом")
        print("7. Активні клієнти (ітератор) та завершення терміну (генератор)")
        print("8. Зареєструвати відвідування (контекстний менеджер)")
        print("9. Тренування та тренери")
        print("10. Аналітика клубу та розрахунок знижок")
        print("11. Зберегти / завантажити стан (pickle) та експорт CSV")
        print("12. Налаштування клубу (JSON)")
        print("0. Безпечний вихід (автозбереження)")

    def run(self) -> None:
        while True:
            self.print_menu()
            choice = input("Ваш вибір: ").strip()
            try:
                match choice:
                    case "1":
                        self._handle_create()
                    case "2":
                        self._handle_list_all()
                    case "3":
                        self._handle_search_by_surname()
                    case "4":
                        self._handle_edit()
                    case "5":
                        self._handle_delete()
                    case "6":
                        self._handle_sort_or_filter()
                    case "7":
                        self._handle_iterator_and_generator()
                    case "8":
                        self._handle_attendance()
                    case "9":
                        self._handle_trainings()
                    case "10":
                        self._handle_statistics()
                    case "11":
                        self._handle_storage()
                    case "12":
                        self._handle_config()
                    case "0":
                        path = self._manager.save_data()
                        print(f"[Pickle] Стан системи автоматично збережено у '{path}'.")
                        print("Роботу програми успішно завершено.")
                        break
                    case _:
                        print("Невідома команда. Оберіть пункт від 0 до 12.")
            except (ValueError, TypeError, KeyError, IndexError, FileNotFoundError, RuntimeError) as err:
                print(f"[Помилка] {err}")

    def _handle_create(self) -> None:
        last_name = input("Прізвище клієнта: ")
        first_name = input("Ім'я клієнта: ")
        phone = input("Телефон: ")
        email = input("Email: ")
        type_choice = input("Тип абонемента (1 - Базовий, 2 - Преміум): ").strip()
        if type_choice == "1":
            m_type = MembershipType.BASIC
        elif type_choice == "2":
            m_type = MembershipType.PREMIUM
        else:
            raise ValueError("Оберіть 1 (Базовий) або 2 (Преміум).")
        price = float(input("Вартість (грн): "))
        duration = int(input("Тривалість (днів, напр. 30): "))
        membership = self._manager.add_member_with_membership(
            last_name=last_name,
            first_name=first_name,
            phone=phone,
            email=email,
            membership_type=m_type,
            price=price,
            duration_days=duration,
        )
        print(f"Успішно додано: {membership}")

    def _handle_list_all(self) -> None:
        items = self._manager.memberships
        if not items:
            print("Список абонементів порожній.")
            return
        print(f"\nУсього абонементів: {len(items)}")
        for item in items:
            print(f" - {item}")
        show_repr = input("Показати технічне представлення __repr__? (так/ні): ").strip().lower()
        if show_repr in ("так", "т", "y", "yes"):
            print("--- Технічний вивід колекції (__repr__) ---")
            for item in items:
                print(f"   {repr(item)}")

    def _handle_search_by_surname(self) -> None:
        surname = input("Введіть прізвище (або частину прізвища) для пошуку: ")
        results = self._manager.find_by_surname(surname)
        if not results:
            print(f"За запитом '{surname}' клієнтів не знайдено.")
            return
        print(f"Знайдено записів: {len(results)}")
        for item in results:
            discounted = self._manager.get_discounted_price(item)
            print(f" - {item}")
            print(f"   Контакти: {item.member.phone}, {item.member.email} | Візитів: {item.member.visits_count} | Ціна зі знижкою: {discounted:.2f} грн")

    def _handle_edit(self) -> None:
        membership = self._select_by_surname("Введіть прізвище клієнта для редагування: ")
        if not membership:
            return
        print(f"Поточні дані: {membership}")
        price_raw = input("Нова ціна (Enter — без змін): ").strip()
        days_raw = input("Нова тривалість у днях (Enter — без змін): ").strip()
        phone_raw = input("Новий телефон (Enter — без змін): ").strip()
        print("Статус: 1-Активний, 2-Завершений, 3-Заморожений, 4-Скасований, Enter-без змін")
        status_raw = input("Новий статус: ").strip()
        status_map = {
            "1": MembershipStatus.ACTIVE,
            "2": MembershipStatus.EXPIRED,
            "3": MembershipStatus.FROZEN,
            "4": MembershipStatus.CANCELLED,
        }
        new_status = status_map.get(status_raw) if status_raw else None
        if status_raw and new_status is None:
            raise ValueError("Некоректний вибір статусу.")
        self._manager.update_membership(
            membership=membership,
            new_price=float(price_raw) if price_raw else None,
            new_duration=int(days_raw) if days_raw else None,
            new_status=new_status,
            new_phone=phone_raw if phone_raw else None,
        )
        print(f"Оновлено: {membership}")

    def _handle_delete(self) -> None:
        membership = self._select_by_surname("Введіть прізвище клієнта для видалення: ")
        if not membership:
            return
        name = membership.member.full_name
        self._manager.remove_membership(membership)
        print(f"Абонемент клієнта {name} успішно видалено.")

    def _handle_sort_or_filter(self) -> None:
        mode = input("1 - Сортувати за ціною (зростання), 2 - За ціною (спадання), 3 - Фільтр за статусом: ").strip()
        if mode in ("1", "2"):
            ordered = self._manager.sort_by_price(descending=(mode == "2"))
            for item in ordered:
                print(f" - {item.member.full_name}: {item.price:.2f} грн ({item.membership_type.value})")
        elif mode == "3":
            print("1-Активний, 2-Завершений, 3-Заморожений, 4-Скасований")
            st_key = input("Оберіть статус: ").strip()
            status_map = {
                "1": MembershipStatus.ACTIVE,
                "2": MembershipStatus.EXPIRED,
                "3": MembershipStatus.FROZEN,
                "4": MembershipStatus.CANCELLED,
            }
            if st_key not in status_map:
                raise ValueError("Некоректний статус.")
            filtered = self._manager.filter_by_status(status_map[st_key])
            print(f"Знайдено зі статусом '{status_map[st_key].value}': {len(filtered)}")
            for item in filtered:
                print(f" - {item}")
        else:
            raise ValueError("Оберіть 1, 2 або 3.")

    def _handle_iterator_and_generator(self) -> None:
        print("\n--- Клієнти з активними абонементами (ActiveMemberIterator) ---")
        for item in self._manager.get_active_iterator():
            print(f" * {item.member.full_name} — {item.membership_type.value}, до {item.end_date}")

        days_raw = input("\nПоріг днів до завершення (Enter — з config.json): ").strip()
        threshold = int(days_raw) if days_raw else None
        print("--- Абонементи, термін яких скоро закінчується (генератор) ---")
        found = False
        for item in self._manager.get_expiring_memberships(threshold_days=threshold):
            found = True
            print(f" ! {item.member.full_name} — залишилось {item.days_left} дн. (до {item.end_date})")
        if not found:
            print("Абонементів із завершенням терміну у вказаному діапазоні немає.")

    def _handle_attendance(self) -> None:
        membership = self._select_by_surname("Введіть прізвище клієнта для реєстрації відвідування: ")
        if not membership:
            return
        activity = input("Зона/активність (Enter — Тренажерна зала): ").strip() or "Тренажерна зала"
        mode = input("Режим (1 - Штатна реєстрація, 2 - Тест відкату Rollback, Enter=1): ").strip() or "1"
        simulate_err = (mode == "2")
        self._manager.register_attendance(
            membership, activity=activity, simulate_error=simulate_err, verbose=True
        )

    def _handle_trainings(self) -> None:
        print("1 - Переглянути тренерів та тренування, 2 - Запланувати тренування, 3 - Змінити статус тренування")
        sub = input("Вибір: ").strip()
        if sub == "1":
            print("Тренери:")
            for tr in self._manager.trainers:
                print(f" - {tr}")
            print("Заплановані/проведені тренування:")
            for s in self._manager.sessions:
                print(f" - {s}")
        elif sub == "2":
            title = input("Назва тренування: ")
            member_surname = input("Прізвище клієнта: ")
            trainer_surname = input("Прізвище тренера: ")
            session = self._manager.schedule_training(title, member_surname, trainer_surname, date.today())
            print(f"Створено: {session}")
        elif sub == "3":
            s_id = int(input("Номер тренування: "))
            st = input("1-Заплановано, 2-Проведено, 3-Скасовано: ").strip()
            s_map = {"1": TrainingStatus.SCHEDULED, "2": TrainingStatus.COMPLETED, "3": TrainingStatus.CANCELLED}
            if st not in s_map:
                raise ValueError("Некоректний статус тренування.")
            updated = self._manager.update_training_status(s_id, s_map[st])
            print(f"Оновлено: {updated}")
        else:
            raise ValueError("Некоректний вибір підменю.")

    def _handle_statistics(self) -> None:
        stats = self._manager.get_statistics()
        print("\n--- Статистика спортивного клубу ---")
        print(f"Усього абонементів: {stats['total_memberships']} (активних: {stats['active_memberships']})")
        print(f"Базових: {stats['basic_count']} | Преміум: {stats['premium_count']}")
        print(f"Загальна виручка: {stats['total_revenue']:.2f} грн")
        print(f"Виручка з урахуванням знижок (функтор): {stats['discounted_revenue']:.2f} грн")
        print(f"Середня ціна абонемента: {stats['average_price']:.2f} грн")
        print(f"Загальна кількість відвідувань: {stats['total_visits']}")
        print(f"Запланованих тренувань: {stats['scheduled_sessions']}")

    def _handle_storage(self) -> None:
        print("1 - Зберегти стан (pickle), 2 - Завантажити стан (pickle), 3 - Експорт відвідуваності (CSV)")
        sub = input("Вибір: ").strip()
        if sub == "1":
            path = self._manager.save_data()
            print(f"[Pickle] Стан системи збережено у файл '{path}'.")
        elif sub == "2":
            path = self._manager.load_data()
            print(f"[Pickle] Стан системи завантажено з файлу '{path}'. Абонементів: {len(self._manager)}")
        elif sub == "3":
            path, count = self._manager.export_attendance_csv()
            print(f"[CSV] Експортовано {count} запис(ів) відвідуваності у файл '{path}'.")
        else:
            raise ValueError("Некоректний вибір підменю.")

    def _handle_config(self) -> None:
        cfg = self._manager.config
        print(f"[JSON] Поточні налаштування: {cfg}")
        b_raw = input("Нова знижка для Базового % (Enter — без змін): ").strip()
        p_raw = input("Нова знижка для Преміум % (Enter — без змін): ").strip()
        d_raw = input("Поріг днів до завершення (Enter — без змін): ").strip()
        updated = self._manager.update_config(
            basic_discount=float(b_raw) if b_raw else None,
            premium_discount=float(p_raw) if p_raw else None,
            expiring_threshold_days=int(d_raw) if d_raw else None,
        )
        print(f"[JSON] Налаштування оновлено та збережено: {updated}")
