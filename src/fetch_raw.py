"""
Загрузка сырых файлов, которые не хранятся в git.

Пока такой файл один: микроданные Stack Overflow Developer Survey 2025 (135 МБ,
превышает лимит GitHub). От него зависит M3 — зарплатный якорь `C_J` берётся оттуда,
поэтому на чистом клоне ноутбук без этого скрипта не считается.

Использование:
    python src/fetch_raw.py            # всё недостающее
    python src/fetch_raw.py so_survey  # конкретный файл
"""
import sys
import urllib.request
from pathlib import Path

RAW_DIR = Path("data/raw")

SOURCES = {
    "so_survey": {
        "url": "https://github.com/StackExchange/Survey/raw/refs/heads/main/"
               "packages/archive/2025/results.csv",
        "dest": RAW_DIR / "so_survey_2025_results.csv",
        "about": "Stack Overflow Developer Survey 2025, микроданные (~135 МБ)",
        "min_bytes": 100_000_000,
    },
}


def fetch(key: str) -> None:
    spec = SOURCES[key]
    dest = spec["dest"]

    if dest.exists() and dest.stat().st_size >= spec["min_bytes"]:
        print(f"✓ {key}: уже на месте ({dest.stat().st_size / 1e6:.0f} МБ) — пропускаю")
        return

    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"↓ {key}: {spec['about']}\n  {spec['url']}")

    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(spec["url"], tmp)

    size = tmp.stat().st_size
    if size < spec["min_bytes"]:
        tmp.unlink()
        raise RuntimeError(
            f"{key}: скачано {size / 1e6:.1f} МБ, ожидалось "
            f">= {spec['min_bytes'] / 1e6:.0f} МБ. Ссылка могла протухнуть."
        )

    tmp.rename(dest)
    print(f"✓ {key}: {size / 1e6:.0f} МБ -> {dest}")


if __name__ == "__main__":
    keys = sys.argv[1:] or list(SOURCES)
    unknown = [k for k in keys if k not in SOURCES]
    if unknown:
        raise SystemExit(f"Неизвестно: {unknown}. Доступно: {list(SOURCES)}")
    for k in keys:
        fetch(k)
