@echo off
chcp 65001 > nul
echo === Запуск со штатной конфигурацией ===
python -m src.main --config config.csv
echo.
echo === Тестовый режим: обычный транзитивный граф ===
python -m src.main --config examples/config_simple.csv
echo.
echo === Тестовый режим: граф с циклическими зависимостями ===
python -m src.main --config examples/config_cycle.csv
echo.
echo === Демонстрация ошибки: файл конфигурации не найден ===
python -m src.main --config missing_config.csv
pause