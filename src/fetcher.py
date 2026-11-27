import json
import urllib.error
import urllib.request

HTTP_NOT_FOUND = 404

class FetchError(Exception):
    """Исключение при ошибке получения или разбора данных о зависимостях."""


def _fetch_json(url):
    """Выполняет HTTP GET-запрос и возвращает распарсенный JSON."""
    headers = {"User-Agent": "cargo-dep-visualizer-edu/1.0"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw_data = response.read().decode("utf-8")
            return json.loads(raw_data)
    except urllib.error.HTTPError as err:
        if err.code == HTTP_NOT_FOUND:
            raise FetchError(f"Пакет или версия не найдены: {url}") from err
        raise FetchError(
            f"Ошибка HTTP {err.code} при запросе {url}"
        ) from err
    except urllib.error.URLError as err:
        raise FetchError(
            f"Ошибка сети при запросе {url}: {err.reason}"
        ) from err
    except (json.JSONDecodeError, UnicodeDecodeError) as err:
        raise FetchError(f"Некорректный JSON-ответ от {url}") from err


def _get_latest_version(base_url, package_name):
    """Возвращает актуальную версию пакета из реестра Cargo."""
    clean_url = base_url.rstrip("/")
    crate_url = f"{clean_url}/{package_name}"
    data = _fetch_json(crate_url)
    crate_info = data.get("crate")
    if not isinstance(crate_info, dict):
        raise FetchError(
            f"Некорректный формат данных для пакета '{package_name}'."
        )
    version = crate_info.get("max_stable_version") or crate_info.get(
        "newest_version"
    )
    if not version:
        raise FetchError(
            f"Не удалось определить версию пакета '{package_name}'."
        )
    return version


def _parse_remote_dependencies(deps_data):
    """Извлекает уникальные имена прямых зависимостей из ответа API."""
    raw_deps = deps_data.get("dependencies")
    if not isinstance(raw_deps, list):
        raise FetchError("Отсутствует список зависимостей в ответе сервера.")
    result = []
    seen = set()
    for dep in raw_deps:
        if not isinstance(dep, dict):
            continue
        if dep.get("kind", "normal") != "normal":
            continue
        dep_name = dep.get("crate_id")
        if dep_name and dep_name not in seen:
            seen.add(dep_name)
            result.append(dep_name)
    return result


def fetch_remote_dependencies(base_url, package_name):
    """Получает список прямых зависимостей пакета из удалённого реестра."""
    version = _get_latest_version(base_url, package_name)
    clean_url = base_url.rstrip("/")
    deps_url = f"{clean_url}/{package_name}/{version}/dependencies"
    deps_data = _fetch_json(deps_url)
    return _parse_remote_dependencies(deps_data)


def parse_test_file(file_path):
    """Читает тестовый граф формата 'A: B, C' и возвращает словарь смежности."""
    graph = {}
    with open(file_path, mode="r", encoding="utf-8") as file:
        for line_num, raw_line in enumerate(file, start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                raise FetchError(
                    f"Ошибка синтаксиса в строке {line_num}: отсутствует ':'."
                )
            pkg, raw_deps = line.split(":", 1)
            pkg_name = pkg.strip()
            if not pkg_name:
                raise FetchError(f"Пустое имя пакета в строке {line_num}.")
            deps = [d.strip() for d in raw_deps.split(",") if d.strip()]
            graph[pkg_name] = deps
    return graph


def get_direct_dependencies(config):
    """Возвращает прямые зависимости целевого пакета согласно конфигурации."""
    package_name = config["package_name"]
    repo_source = config["repository_url"]
    if config["test_mode"]:
        graph = parse_test_file(repo_source)
        if package_name not in graph:
            raise FetchError(
                f"Пакет '{package_name}' не найден в тестовом файле."
            )
        return graph[package_name]
    return fetch_remote_dependencies(repo_source, package_name)

def create_dependency_resolver(config):
    """Возвращает функцию получения прямых зависимостей для любого пакета."""
    repo_source = config["repository_url"]
    if config["test_mode"]:
        test_graph = parse_test_file(repo_source)

        def resolve_local(pkg_name):
            if pkg_name not in test_graph:
                raise FetchError(
                    f"Пакет '{pkg_name}' не найден в тестовом файле."
                )
            return test_graph[pkg_name]

        return resolve_local

    def resolve_remote(pkg_name):
        return fetch_remote_dependencies(repo_source, pkg_name)

    return resolve_remote