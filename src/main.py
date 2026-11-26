import argparse
import sys

from src.config import ConfigError, load_config
from src.fetcher import FetchError, get_direct_dependencies


def parse_args(argv=None):
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(
        description="Инструмент анализа зависимостей пакетов Rust (Cargo)."
    )
    parser.add_argument(
        "-c",
        "--config",
        default="config.csv",
        help="Путь к CSV-файлу конфигурации (по умолчанию: config.csv)",
    )
    return parser.parse_args(argv)


def print_direct_dependencies(package_name, dependencies):
    """Выводит список прямых зависимостей пакета на экран."""
    if not dependencies:
        print(f"Прямые зависимости для '{package_name}' отсутствуют.")
        return
    print(f"Прямые зависимости пакета '{package_name}':")
    for dep in dependencies:
        print(f"- {dep}")


def main(argv=None):
    args = parse_args(argv)
    try:
        config = load_config(args.config)
        dependencies = get_direct_dependencies(config)
    except (ConfigError, FetchError, OSError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1

    print_direct_dependencies(config["package_name"], dependencies)
    return 0


if __name__ == "__main__":
    sys.exit(main())