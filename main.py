from cli import SportClubCLI
from manager import SportClubManager


def main() -> None:
    """Точка входу в консольний застосунок управління спортивним клубом."""
    manager = SportClubManager(config_path="config.json")
    cfg = manager.config
    print(
        f"[JSON] Налаштування завантажено: клуб='{cfg['club_name']}', "
        f"знижки={cfg['basic_discount']}%/{cfg['premium_discount']}%, поріг={cfg['expiring_threshold_days']} дн."
    )
    try:
        path = manager.load_data()
        print(f"[Pickle] Відновлено стан із '{path}': абонементів — {len(manager)} шт.")
    except FileNotFoundError:
        manager.seed_demo_data()
        print(f"[Info] Файл '{cfg['data_file']}' не знайдено. Завантажено стартовий набір ({len(manager)} абонементи).")
    cli = SportClubCLI(manager)
    cli.run()


if __name__ == "__main__":
    main()
