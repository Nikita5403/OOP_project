import os
import tempfile
from datetime import date, timedelta

from enums import MembershipStatus, MembershipType, TrainingStatus
from manager import SportClubManager


def run_all_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        cfg_path = os.path.join(tmp, "config.json")
        pkl_path = os.path.join(tmp, "test_state.pkl")
        csv_path = os.path.join(tmp, "test_attendance.csv")

        manager = SportClubManager(config_path=cfg_path)
        manager.seed_demo_data()
        assert len(manager) == 4, "Повинно бути 4 стартові абонементи"

        # 1. Пошук за прізвищем та __getitem__
        found = manager.find_by_surname("лис")
        assert len(found) == 1 and found[0].member.last_name == "Лисенко"
        by_surname = manager["Лисенко"]
        by_index = manager[0]
        assert by_surname is by_index

        try:
            _ = manager["Невідомий"]
            assert False, "Очікувався KeyError"
        except KeyError:
            pass

        try:
            _ = manager[99]
            assert False, "Очікувався IndexError"
        except IndexError:
            pass

        # 2. Валідація через сеттери
        try:
            by_surname.price = -500
            assert False, "Очікувався ValueError для від'ємної ціни"
        except ValueError:
            pass

        try:
            by_surname.duration_days = 1000
            assert False, "Очікувався ValueError для тривалості > 730"
        except ValueError:
            pass

        # 3. Поліморфізм та порівняння
        basic_m = manager["Шевченко"]
        prem_m = manager["Лисенко"]
        assert "Басейн і SPA-зона" in prem_m.get_available_services()
        assert "Басейн і SPA-зона" not in basic_m.get_available_services()
        assert basic_m < prem_m
        assert "PremiumMembership(" in repr(prem_m)

        # 4. Ітератор та генератор
        active_list = list(manager.get_active_iterator())
        assert len(active_list) == 3  # Ткаченко має статус FROZEN
        expiring_list = list(manager.get_expiring_memberships(threshold_days=7))
        assert len(expiring_list) == 2  # Лисенко (5 дн.) та Бондар (3 дн.)

        # 5. Контекстний менеджер: успіх і відкат при помилці
        before = prem_m.member.visits_count
        manager.register_attendance(prem_m, activity="Басейн")
        assert prem_m.member.visits_count == before + 1
        assert len(manager.attendance_log) == 1

        try:
            manager.register_attendance(prem_m, activity="Тренажерна зала", simulate_error=True)
            assert False, "Очікувався RuntimeError"
        except RuntimeError:
            pass
        assert prem_m.member.visits_count == before + 1, "Відкат візитів не спрацював"
        assert len(manager.attendance_log) == 1, "Відкат журналу не спрацював"

        # Відмова при замороженому абонементі
        frozen_m = manager["Ткаченко"]
        try:
            manager.register_attendance(frozen_m)
            assert False, "Очікувався ValueError для замороженого абонемента"
        except ValueError:
            pass

        # 6. Збереження/відновлення pickle, експорт CSV, оновлення JSON
        manager.save_data(pkl_path)
        restored = SportClubManager(config_path=cfg_path)
        restored.load_data(pkl_path)
        assert len(restored) == 4
        assert restored["Лисенко"].member.visits_count == 1

        _, exported_rows = restored.export_attendance_csv(csv_path)
        assert exported_rows == 1 and os.path.exists(csv_path)

        updated_cfg = restored.update_config(basic_discount=7.5, premium_discount=15.0)
        assert updated_cfg["basic_discount"] == 7.5
        assert restored.get_discounted_price(restored["Лисенко"]) == 2040.0

        print("УСІ АВТОМАТИЧНІ ТЕСТИ ПРОЙДЕНО УСПІШНО!")


if __name__ == "__main__":
    run_all_tests()
