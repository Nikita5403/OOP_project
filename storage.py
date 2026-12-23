import csv
import json
import os
import pickle
from typing import Any, Dict, List


DEFAULT_CONFIG: Dict[str, Any] = {
    "club_name": "FitPulse Sport Club",
    "basic_discount": 5.0,
    "premium_discount": 10.0,
    "expiring_threshold_days": 7,
    "data_file": "sport_club_data.pkl",
    "csv_file": "attendance_stats.csv",
}


class ConfigManager:
    """Клас для зчитування та збереження налаштувань у форматі JSON."""

    def __init__(self, config_path: str = "config.json") -> None:
        self.config_path = config_path

    def load(self) -> Dict[str, Any]:
        if not os.path.exists(self.config_path):
            self.save(DEFAULT_CONFIG)
            return dict(DEFAULT_CONFIG)
        with open(self.config_path, "r", encoding="utf-8") as file:
            loaded = json.load(file)
        merged = dict(DEFAULT_CONFIG)
        merged.update(loaded)
        return merged

    def save(self, config: Dict[str, Any]) -> None:
        with open(self.config_path, "w", encoding="utf-8") as file:
            json.dump(config, file, ensure_ascii=False, indent=4)


class PickleStorage:
    """Клас для збереження та відновлення повного стану системи через pickle."""

    @staticmethod
    def save_state(file_path: str, state: Dict[str, Any]) -> None:
        with open(file_path, "wb") as file:
            pickle.dump(state, file)

    @staticmethod
    def load_state(file_path: str) -> Dict[str, Any]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Файл збереження '{file_path}' не знайдено.")
        with open(file_path, "rb") as file:
            return pickle.load(file)


class CsvReportExporter:
    """Клас для експорту статистики відвідуваності у формат CSV."""

    @staticmethod
    def export_attendance(file_path: str, records: List[Dict[str, str]]) -> int:
        fieldnames = [
            "date",
            "last_name",
            "first_name",
            "membership_type",
            "activity",
            "total_visits",
        ]
        with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in records:
                writer.writerow(row)
        return len(records)
