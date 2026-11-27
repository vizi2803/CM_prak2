import os
import tempfile
import unittest

from src.fetcher import create_dependency_resolver
from src.graph import build_dependency_graph


class TestDependencyGraph(unittest.TestCase):
    """Набор тестов для рекурсивного BFS и обработки циклов."""

    def _create_temp_file(self, content):
        """Создаёт временный файл с описанием тестового графа."""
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

    def test_transitive_bfs_order(self):
        """Проверяет порядок обхода уровней BFS с рекурсией."""
        raw = {
            "A": ["B", "C"],
            "B": ["D"],
            "C": ["E"],
            "D": [],
            "E": [],
        }
        visit_order = []

        def fake_resolver(pkg):
            visit_order.append(pkg)
            return raw[pkg]

        graph = build_dependency_graph("A", fake_resolver)
        self.assertEqual(visit_order, ["A", "B", "C", "D", "E"])
        self.assertEqual(graph, raw)

    def test_cyclic_dependencies(self):
        """Проверяет корректную обработку циклов без зацикливания."""
        raw = {
            "A": ["B"],
            "B": ["C"],
            "C": ["A", "B"],
        }
        graph = build_dependency_graph("A", lambda pkg: raw[pkg])
        self.assertEqual(graph, raw)

    def test_diamond_graph_no_duplicate_fetches(self):
        """Проверяет отсутствие повторных запросов для общих узлов."""
        raw = {
            "A": ["B", "C"],
            "B": ["D"],
            "C": ["D"],
            "D": [],
        }
        calls = []

        def tracking_resolver(pkg):
            calls.append(pkg)
            return raw[pkg]

        graph = build_dependency_graph("A", tracking_resolver)
        self.assertEqual(calls.count("D"), 1)
        self.assertEqual(graph["D"], [])

    def test_integration_with_test_file(self):
        """Проверяет построение графа из файла с большими латинскими буквами."""
        content = "A: B, C\nB: D\nC: A\nD:\n"
        path = self._create_temp_file(content)
        cfg = {
            "package_name": "A",
            "repository_url": path,
            "test_mode": True,
            "ascii_tree": False,
        }
        resolver = create_dependency_resolver(cfg)
        graph = build_dependency_graph("A", resolver)
        self.assertEqual(
            graph,
            {
                "A": ["B", "C"],
                "B": ["D"],
                "C": ["A"],
                "D": [],
            },
        )


if __name__ == "__main__":
    unittest.main()