import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from src.fetcher import FetchError, get_direct_dependencies, parse_test_file


class MockResponse:
    """Имитация HTTP-ответа urllib."""

    def __init__(self, payload):
        self._data = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


class TestFetcher(unittest.TestCase):
    """Набор тестов для проверки получения прямых зависимостей."""

    def _create_temp_file(self, content):
        """Создаёт временный текстовый файл и возвращает путь к нему."""
        fd, path = tempfile.mkstemp(suffix=".txt", text=True)
        with os.fdopen(fd, mode="w", encoding="utf-8") as file:
            file.write(content)
        self.addCleanup(self._remove_file, path)
        return path

    @staticmethod
    def _remove_file(path):
        """Удаляет временный файл после завершения теста."""
        if os.path.exists(path):
            os.remove(path)

    @patch("urllib.request.urlopen")
    def test_fetch_remote_dependencies_success(self, mock_urlopen):
        """Проверяет получение и фильтрацию прямых зависимостей из API."""
        crate_resp = MockResponse({"crate": {"max_stable_version": "1.0.210"}})
        deps_resp = MockResponse(
            {
                "dependencies": [
                    {"crate_id": "serde_derive", "kind": "normal"},
                    {"crate_id": "serde_derive", "kind": "normal"},
                    {"crate_id": "trybuild", "kind": "dev"},
                ]
            }
        )
        mock_urlopen.side_effect = [crate_resp, deps_resp]
        cfg = {
            "package_name": "serde",
            "repository_url": "https://crates.io/api/v1/crates",
            "test_mode": False,
            "ascii_tree": True,
        }
        deps = get_direct_dependencies(cfg)
        self.assertEqual(deps, ["serde_derive"])

    def test_parse_test_file_and_get_deps(self):
        """Проверяет чтение прямых зависимостей из тестового файла."""
        content = "A: B, C\nB: D\nC:\n"
        path = self._create_temp_file(content)
        cfg = {
            "package_name": "A",
            "repository_url": path,
            "test_mode": True,
            "ascii_tree": False,
        }
        deps = get_direct_dependencies(cfg)
        self.assertEqual(deps, ["B", "C"])

    def test_missing_package_in_test_file(self):
        """Проверяет ошибку при отсутствии целевого пакета в файле."""
        path = self._create_temp_file("A: B\n")
        cfg = {
            "package_name": "Z",
            "repository_url": path,
            "test_mode": True,
            "ascii_tree": False,
        }
        with self.assertRaises(FetchError):
            get_direct_dependencies(cfg)

    def test_invalid_syntax_in_test_file(self):
        """Проверяет ошибку при неверном формате строки в тестовом файле."""
        path = self._create_temp_file("A -> B\n")
        with self.assertRaises(FetchError):
            parse_test_file(path)


if __name__ == "__main__":
    unittest.main()