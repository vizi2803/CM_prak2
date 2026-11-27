import argparse
import sys

from src.config import ConfigError, load_config
from src.fetcher import FetchError, create_dependency_resolver
from src.graph import build_dependency_graph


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


def print_dependency_graph(root_package, graph):
    """Выводит построенный транзитивный граф зависимостей."""
    print(f"Граф зависимостей для пакета '{root_package}':")
    for pkg, deps in graph.items():
        if deps:
            deps_str = ", ".join(deps)
            print(f"  {pkg} -> {deps_str}")
        else:
            print(f"  {pkg} -> (нет зависимостей)")


def main(argv=None):
    """Главная функция запуска программы."""
    args = parse_args(argv)
    try:
        config = load_config(args.config)
        resolver = create_dependency_resolver(config)
        graph = build_dependency_graph(config["package_name"], resolver)
    except (ConfigError, FetchError, OSError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1

    print_dependency_graph(config["package_name"], graph)
    return 0


if __name__ == "__main__":
    sys.exit(main())