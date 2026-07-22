"""
QWI (Quarterly Workforce Indicators, Census LEHD) — найм и занятость по возрастам.

Зачем: все сигналы M1 держатся на одной выборке (ADP через Stanford Canaries),
и все они измеряют ЗАПАС занятости. QWI даёт независимый, национально
репрезентативный источник (административные записи UI wage records, ~95%
частной занятости) и, главное, ПОТОК — `HirA`, число наймов за квартал.
Ряд начинается в 1994 году, то есть покрывает дот-ком 2001-2004 — эпизод
чистой коррекции без ИИ, шаблон для сравнения с 2022-2026 (см. M1, разд. 5.1).

Два уровня детализации:

  national — 6.5 МБ, один файл. Отрасли только 2-значные: 51 (Information),
             54 (Professional, Scientific & Technical Services). Возраст × квартал,
             1994Q1 -> 2025Q2. Этого достаточно для возрастного профиля спада.

  detail   — 2.1 ГБ в потоке, 50 файлов штатов. Даёт 4-значные NAICS 5415
             (Computer Systems Design) и 5132 (Software Publishers) — куда ближе
             к «разработчикам», чем сектор 54, который включает юристов
             и бухгалтеров. Скачанное не сохраняется: строки фильтруются на лету,
             на диск попадает только нужное (единицы МБ).

Релиз ЗАФИКСИРОВАН (RELEASE ниже), а не взят из `latest_release/`: иначе выходные
файлы менялись бы при каждом квартальном обновлении LEHD и результаты в ноутбуках
перестали бы воспроизводиться. Чтобы обновиться — поменять RELEASE осознанно.

Использование:
    python src/fetch_qwi.py                  # national (быстро)
    python src/fetch_qwi.py --detail         # + 4-значные NAICS (долго, 2.1 ГБ трафика)

Источник: https://lehd.ces.census.gov/data/qwi/
Документация схемы: https://lehd.ces.census.gov/data/schema/latest/
"""
import argparse
import csv
import gzip
import io
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAW_DIR = Path("data/raw/qwi")

# Зафиксированный релиз. Проверен 2026-07-21: совпадал с latest_release.
RELEASE = "R2026Q2"
BASE = f"https://lehd.ces.census.gov/data/qwi/{RELEASE}"

# 50 штатов + DC. QWI публикует по штатам; национальный агрегат есть только
# для 2-значных отраслей (каталог us/).
STATES = [
    "ak", "al", "ar", "az", "ca", "co", "ct", "dc", "de", "fl",
    "ga", "hi", "ia", "id", "il", "in", "ks", "ky", "la", "ma",
    "md", "me", "mi", "mn", "mo", "ms", "mt", "nc", "nd", "ne",
    "nh", "nj", "nm", "nv", "ny", "oh", "ok", "or", "pa", "ri",
    "sc", "sd", "tn", "tx", "ut", "va", "vt", "wa", "wi", "wv", "wy",
]

# NAICS 2022. Внимание: в NAICS 2017 и раньше Software Publishers имели код 5112,
# в NAICS 2022 это 5132. QWI пересчитывает историю на текущий NAICS, но у ранних
# лет возможен разрыв — проверять покрытие 5132 до 2000 г. перед использованием.
SOFTWARE_NAICS = {"5415", "5132"}

# Флаги качества LEHD (label_flags.csv). Значения, при которых число публикуемо:
#   1  OK
#   6  посчитано из других опубликованных мер, без существенного искажения
#   10 агрегат ячеек, без существенного искажения
# Остальное (5, 7, 9, 11, 12, -1, -2) — подавлено либо искажено; такие значения
# не отбрасываются здесь, а помечаются, чтобы решение принимал анализ, а не загрузчик.
GOOD_FLAGS = {"1", "6", "10"}

UA = {"User-Agent": "research-collector/1.0 (academic use; QWI public files)"}


def _open_url(url: str, timeout: int = 300):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)


def fetch_national() -> Path:
    """Национальный файл sex × age × сектор. Небольшой, качается целиком."""
    dest = RAW_DIR / f"qwi_us_sa_national_{RELEASE}.csv.gz"
    if dest.exists() and dest.stat().st_size > 5_000_000:
        print(f"✓ national: уже на месте ({dest.stat().st_size / 1e6:.1f} МБ) — пропускаю")
        return dest

    url = f"{BASE}/us/qwi_us_sa_f_gn_ns_op_u.csv.gz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"↓ national: {url}")

    tmp = dest.with_suffix(".part")
    with _open_url(url) as r, open(tmp, "wb") as out:
        while chunk := r.read(1 << 20):
            out.write(chunk)

    size = tmp.stat().st_size
    if size < 5_000_000:
        tmp.unlink()
        raise RuntimeError(f"national: скачано {size / 1e6:.1f} МБ, ожидалось ~6.5 МБ")

    tmp.rename(dest)
    print(f"✓ national: {size / 1e6:.1f} МБ -> {dest}")
    return dest


STATE_DIR = RAW_DIR / "_states_n4"


def _state_path(st: str) -> Path:
    return STATE_DIR / f"qwi_{st}_n4.csv.gz"


def _is_complete(path: Path) -> bool:
    """
    Дочитывается ли gzip до конца. Прерванная загрузка оставляет усечённый поток,
    который читается частично и молча отдаёт неполный штат — поэтому проверка
    именно на дочитываемость, а не на существование файла.
    """
    if not path.exists():
        return False
    try:
        with gzip.open(path, "rt") as f:
            for _ in f:
                pass
        return True
    except (EOFError, OSError):
        return False


def fetch_state(st: str, attempts: int = 3) -> int:
    """
    Один штат: скачать, отфильтровать в потоке, положить в свой файл.

    Пофайлово, а не одним общим потоком, ради ДОКАЧКИ: суммарно надо прокачать
    2.1 ГБ, и обрыв в середине не должен стоить всей проделанной работы.
    Возвращает число оставленных строк, либо -1 если штат уже собран.

    Повторы: сервер LEHD на длинных файлах периодически рвёт TLS
    (`SSL: UNEXPECTED_EOF_WHILE_READING`). Это транзиентно и лечится повтором;
    без него из выборки молча выпадают штаты — в первом прогоне так потерялся
    Вашингтон, а это Сиэтл, то есть заметная доля занятости в NAICS 5415.
    """
    path = _state_path(st)
    if _is_complete(path):
        return -1

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    url = f"{BASE}/{st}/qwi_{st}_sa_f_gs_n4_op_u.csv.gz"

    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            n = 0
            with _open_url(url) as resp, gzip.open(tmp, "wt", newline="") as out_fh:
                reader = csv.reader(
                    io.TextIOWrapper(gzip.GzipFile(fileobj=resp), encoding="utf-8")
                )
                header = next(reader)
                writer = csv.writer(out_fh)
                writer.writerow(header)
                i_ind, i_sex = header.index("industry"), header.index("sex")
                for row in reader:
                    # sex=0 — оба пола; разрез по полу не нужен и втрое раздувает файл
                    if row[i_ind] in SOFTWARE_NAICS and row[i_sex] == "0":
                        writer.writerow(row)
                        n += 1
            tmp.rename(path)
            return n
        except (urllib.error.URLError, urllib.error.HTTPError, OSError, EOFError) as e:
            last = e
            tmp.unlink(missing_ok=True)
            if attempt < attempts:
                print(f" обрыв, повтор {attempt + 1}/{attempts} ...", end="", flush=True)
                time.sleep(5 * attempt)

    raise last if last else RuntimeError(f"{st}: не скачался")


def combine_states() -> Path:
    """Склейка собранных штатов в один файл. Отсутствующие штаты — не молча."""
    dest = RAW_DIR / f"qwi_states_n4_software_{RELEASE}.csv.gz"
    have = [st for st in STATES if _is_complete(_state_path(st))]
    missing = [st for st in STATES if st not in have]

    total = 0
    with gzip.open(dest, "wt", newline="") as out_fh:
        writer = None
        for st in have:
            with gzip.open(_state_path(st), "rt") as f:
                reader = csv.reader(f)
                header = next(reader)
                if writer is None:
                    writer = csv.writer(out_fh)
                    writer.writerow(header)
                for row in reader:
                    writer.writerow(row)
                    total += 1

    print(f"✓ склейка: {len(have)}/{len(STATES)} штатов, {total:,} строк, "
          f"{dest.stat().st_size / 1e6:.1f} МБ -> {dest}")
    if missing:
        print(f"⚠ НЕ собраны: {', '.join(missing)} — национальный агрегат неполон, "
              f"перезапусти `python src/fetch_qwi.py --detail`")
    return dest


def fetch_detail() -> Path:
    """
    4-значные NAICS по штатам (5415 Computer Systems Design, 5132 Software Publishers).

    Файлы штатов огромные (суммарно 2.1 ГБ), но нужны из них две отрасли, поэтому
    распаковка и фильтрация идут потоком и на диск ложится только нужное.
    Строки помечаются штатом — агрегирование до национального уровня делает анализ,
    а не загрузчик (иначе подавленные ячейки молча превратились бы в нули).

    Докачиваемо: уже собранные штаты пропускаются.
    """
    done = sum(1 for st in STATES if _is_complete(_state_path(st)))
    if done:
        print(f"  докачка: {done}/{len(STATES)} штатов уже собрано, пропускаю их")

    failed: list[str] = []
    for k, st in enumerate(STATES, 1):
        print(f"  [{k:2d}/{len(STATES)}] {st} ...", end="", flush=True)
        try:
            n = fetch_state(st)
            print(" уже собран" if n < 0 else f" {n:,} строк")
        except (urllib.error.URLError, urllib.error.HTTPError, OSError) as e:
            print(f" ОШИБКА: {e}")
            failed.append(st)

    if failed:
        print(f"⚠ сбой на штатах: {', '.join(failed)}")
    return combine_states()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--detail", action="store_true",
                    help="дополнительно собрать 4-значные NAICS по штатам (2.1 ГБ трафика)")
    args = ap.parse_args()

    print(f"QWI, релиз {RELEASE}\n")
    fetch_national()
    if args.detail:
        print("\n4-значные NAICS по штатам (фильтрация в потоке, на диск попадёт только нужное):")
        fetch_detail()
    else:
        print("\nПодсказка: 4-значные NAICS (5415 Computer Systems Design) — флаг --detail")


if __name__ == "__main__":
    sys.exit(main())
