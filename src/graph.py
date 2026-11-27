def build_dependency_graph(root_package, get_deps_fn):
    """Строит транзитивный граф зависимостей алгоритмом BFS с рекурсией."""
    graph = {}
    visited = {root_package}
    _bfs_recursive([root_package], visited, graph, get_deps_fn)
    return graph


def _bfs_recursive(current_level, visited, graph, get_deps_fn):
    """Рекурсивно обрабатывает текущий уровень очереди BFS."""
    if not current_level:
        return

    next_level = []
    for package in current_level:
        deps = get_deps_fn(package)
        graph[package] = list(deps)
        for dep in deps:
            if dep not in visited:
                visited.add(dep)
                next_level.append(dep)

    _bfs_recursive(next_level, visited, graph, get_deps_fn)