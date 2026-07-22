"""
IPUMS — занятость по ЗАНЯТИЮ (не отрасли) × возрасту.

Зачем это, когда уже есть QWI:

  QWI строится по NAICS РАБОТОДАТЕЛЯ, поэтому разработчик в банке попадает в Finance.
  Оставшийся кандидат-сигнал из M1 §5.1 — «разделение работодателей»: коррекция
  после перенайма локализована там, где был перенайм (tech-компании), а H1
  предсказывает спад у джунов и ВНЕ tech — в банках, ритейле, промышленности,
  нанимающих разработчиков. Это требует разреза occupation × industry × age,
  которого нет ни у QWI, ни у Canaries.

Две коллекции, и выбор между ними НЕ произволен:

  usa (ACS) — по умолчанию. ~3.3 млн человек в год, без повторов.
  cps       — помесячно и свежее, но ячейки на порядок тоньше.

  Пилот CPS за 2024 (см. `data/COLLECTION_LOG.md`, раздел A3) показал: в ячейке
  «разработчики × 22-24» за ВЕСЬ год всего **164 уникальных человека** — у CPS
  ротация 4-8-4, и 410 записей соответствуют 164 людям. При разрезе по отраслям
  68 из них в Computer Systems Design, остальные размазаны по 48 отраслям поштучно.
  Разрез tech / не-tech на таких ячейках недостижим, поэтому основная работа
  идёт на ACS, а CPS остаётся для сопоставимости с литературой лагеря H3
  (Eckhardt & Goldschlag; Dominski & Lee тоже на CPS).

Почему IPUMS, а не сырые файлы Census (они лежат открыто, без регистрации,
на www2.census.gov/programs-surveys/cps/datasets/):

  Коды занятий менялись в 2003, 2011 и 2020 годах. Ряд «разработчики ПО» с 2000
  по 2026 пересекает три ревизии, и гармонизировать их вручную — самое вероятное
  место для тихой ошибки. IPUMS публикует готовые `OCC1990` / `OCC2010`.

---

ТРЕБУЕТСЯ КЛЮЧ API (бесплатный) и регистрация НА КАЖДУЮ коллекцию отдельно:
  1. аккаунт:  https://uma.pop.umn.edu/usa/user/new
  2. ключ:     https://account.ipums.org/api_keys
  3. доступ:   https://uma.pop.umn.edu/usa/registration/new
               https://uma.pop.umn.edu/cps/registration/new
  4. положить в `.env` в корне репозитория: IPUMS_API_KEY=...
     (`.env` в .gitignore; образец — `.env.example`)
  Переменная окружения IPUMS_API_KEY имеет приоритет над `.env`.

Порядок работы — сначала пилот, потом полный ряд:
    python src/fetch_ipums.py --validate            # сверить выборки с метаданными
    python src/fetch_ipums.py --pilot               # один год: коды и размеры ячеек
    python src/fetch_ipums.py --full                # весь ряд
    python src/fetch_ipums.py --collection cps ...  # то же для CPS

Пилот обязателен: до него не известно, какой код отвечает «разработчикам»
в этом vintage и хватает ли наблюдений. Он же измеряет цену полной выгрузки.

Документация API: https://developer.ipums.org/docs/v2/apiprogram/
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

RAW_DIR = Path("data/raw/ipums")
ENV_FILE = Path(".env")
API = "https://api.ipums.org"

# Переменные. Через метаданные их проверить НЕЛЬЗЯ: endpoint `/metadata/<c>/variables`
# отдаёт 404 (проверено 2026-07-22, все варианты пути). Поэтому список валидируется
# на этапе отправки заказа — IPUMS отвечает ошибкой, перечисляя неизвестные имена.
# Это медленнее, но честнее, чем считать непроверенный список проверенным.
_COMMON = [
    "AGE",
    "SEX",
    "EDUC",         # «джун» — это не только возраст
    "EMPSTAT",      # статус занятости
    "LABFORCE",
    "OCC",          # занятие, код года опроса (сырой)
    "OCC2010",      # занятие, ГАРМОНИЗИРОВАНО к базе 2010 — ядро всей затеи
    "IND",          # отрасль работодателя, код года
    "IND1990",      # отрасль, гармонизировано -> разрез tech / не-tech
    "CLASSWKR",     # наёмный / самозанятый
    "YEAR",
]

# Веса называются по-разному: у CPS basic monthly это WTFINL, у ACS/переписи — PERWT.
# Подставить не тот — получить молча неверные доли, поэтому они разведены явно.
CONFIG = {
    "cps": {
        "variables": _COMMON + ["WTFINL", "MONTH"],
        "pilot": [2024],
        "full": list(range(1999, 2027)),
    },
    "usa": {
        "variables": _COMMON + ["PERWT"],
        "pilot": [2024],
        # ACS 1-year идёт с 2005 (за 2025 ещё не опубликован — выходит осенью).
        "full": list(range(2005, 2025)),
        # Перепись 2000, 5%-я выборка: ~14 млн человек на пике дот-кома. Годы
        # 2000-2004 у ACS покрыты лишь тонкими тестовыми выборками, так что это
        # единственная точка с занятием × отраслью × возрастом в ту эпоху,
        # достаточно мощная для нужного разреза.
        #
        # ⚠️ Это ДРУГОЙ инструмент, а не ещё один год ACS: другая анкета, другой
        # период отсчёта (апрель 2000 против непрерывного сбора у ACS), другая
        # доля выборки. Ставить её в один ряд с ACS как рядовую точку нельзя —
        # только как отдельный снимок для сравнения эпизодов. Оговорка обязана
        # попасть в статью.
        "extra": ["us2000a"],
        # Тонкие тестовые ACS 2001-2004 (~0.4% населения против 1% у обычных).
        # Заказываются отдельно (--dotcom), потому что нужны ровно для одного:
        # СОВПАДАЮЩЕГО по прошедшему времени окна дот-кома. Без них якорь эпизода
        # считается как 2000 -> 2005, то есть 5 лет против нынешних 2, причём
        # 2005 — уже отскок; с ними получается 2000 -> 2002, два года против двух.
        # Это та же ошибка «разной длины окна», которую пришлось чинить в QWI-части
        # (HORIZON=10 в src/qwi_profiles.py).
        #
        # ⚠️ Ячейки будут втрое тоньше обычных ACS-лет; читать их можно только
        # как грубый разрез tech / не-tech, и шумовой пол обязателен в выводе.
        "dotcom": [2001, 2002, 2003, 2004],
    },
}


def _load_env(path: Path = ENV_FILE) -> None:
    """
    Минимальный читатель `.env` — без зависимости от python-dotenv ради одного ключа.
    Уже установленные переменные окружения НЕ перетираются: так временный
    `IPUMS_API_KEY=... python src/fetch_ipums.py` продолжает работать.
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _key() -> str:
    _load_env()
    k = os.environ.get("IPUMS_API_KEY")
    if not k:
        raise SystemExit(
            "нет IPUMS_API_KEY.\n"
            "  1) регистрация: https://uma.pop.umn.edu/usa/user/new\n"
            "  2) ключ:        https://account.ipums.org/api_keys\n"
            "  3) положить в .env: IPUMS_API_KEY=...   (образец — .env.example)"
        )
    return k


def _req(path: str, method: str = "GET", body: dict | None = None) -> dict:
    url = f"{API}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", _key())
    req.add_header("Content-Type", "application/json")
    # HTTP-ошибка — это ответ сервера, повторять её бессмысленно: падаем сразу
    # и печатаем тело, там объяснение (нерегистрация в коллекции, плохая переменная).
    # А вот обрыв TLS (`SSL: UNEXPECTED_EOF_WHILE_READING`) транзиентен и лечится
    # повтором — на нём уже терялись выгрузки QWI и HN, здесь он сорвал заказ
    # ещё до отправки, на чтении метаданных.
    attempts = 4
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise SystemExit(f"IPUMS API {e.code}: {e.read().decode()[:500]}")
        except (urllib.error.URLError, OSError) as e:
            if attempt == attempts - 1:
                raise SystemExit(f"IPUMS недоступен после {attempts} попыток: {e}")
            print(f"  обрыв связи, повтор {attempt + 2}/{attempts} ...", flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("недостижимо")


def list_samples(collection: str) -> dict[str, str]:
    """Все выборки коллекции: id -> описание."""
    out, page = {}, 1
    while True:
        r = _req(f"/metadata/{collection}/samples?version=2&pageNumber={page}&pageSize=2500")
        for s in r.get("data", []):
            out[s["name"]] = s.get("description", "")
        if not r.get("links", {}).get("nextPage"):
            break
        page += 1
    return out


# «2024 ACS» — однолетний ACS; «2020-2024, ACS 5-year» — пятилетний, он нам не нужен
# (перекрывающиеся окна нельзя ставить в один ряд как независимые точки).
_ACS1_RE = re.compile(r"^(\d{4})\s+ACS\s*$")


def acs_one_year(samples: dict[str, str], years: list[int]) -> list[str]:
    """Однолетние выборки ACS за нужные годы — по описанию, а не по имени."""
    want = set(years)
    got = []
    for name, desc in samples.items():
        m = _ACS1_RE.match((desc or "").strip())
        if m and int(m.group(1)) in want:
            got.append((int(m.group(1)), name))
    return [n for _, n in sorted(got)]


MONTHS = ("January February March April May June July August September "
          "October November December").split()
# «IPUMS-CPS, March 2024» — basic monthly; «IPUMS-CPS, ASEC 2024» — годовой ASEC.
_MONTHLY_RE = re.compile(rf"IPUMS-CPS,\s+({'|'.join(MONTHS)})\s+(\d{{4}})\s*$")


def basic_monthly(samples: dict[str, str], years: list[int]) -> list[str]:
    """
    Отобрать basic monthly выборки за нужные годы — ПО ОПИСАНИЮ, не по имени.

    Первая версия фильтровала по суффиксу идентификатора, считая `_b` = basic
    monthly, а `_s` = ASEC. Это неверно: в метаданных встречаются и `cps2024_01s`
    («January 2024», обычный месяц), и `cps2024_03b` («March 2024») рядом с
    `cps2024_03s` («ASEC 2024»). Суффикс месячность не кодирует, и фильтр по нему
    терял примерно две трети выборок — 103 штуки за 28 лет вместо ~336.

    Надёжный признак — описание: у месячных это «IPUMS-CPS, <Месяц> <Год>».
    """
    want = set(years)
    got = []
    for name, desc in samples.items():
        m = _MONTHLY_RE.search(desc or "")
        if m and int(m.group(2)) in want:
            got.append((int(m.group(2)), MONTHS.index(m.group(1)), name))
    return [n for _, _, n in sorted(got)]


def select_samples(collection: str, samples: dict[str, str], years: list[int],
                   with_extra: bool = False) -> list[str]:
    """
    Отбор выборок под коллекцию: у CPS — месячные, у USA — однолетние ACS.

    `with_extra` добавляет именованные выборки (сейчас — перепись 2000), которые
    под правило отбора по описанию не подходят. Каждая сверяется с метаданными:
    опечатка в идентификаторе должна падать здесь, а не молча уменьшать выгрузку.
    """
    sel = basic_monthly(samples, years) if collection == "cps" else acs_one_year(samples, years)
    if with_extra:
        for name in CONFIG[collection].get("extra", []):
            if name not in samples:
                raise SystemExit(f"выборки {name!r} нет в коллекции {collection}")
            if name not in sel:
                sel.append(name)
    return sel


def validate(collection: str, years: list[int], with_extra: bool = False) -> list[str]:
    """Сверить выборки с метаданными. Ничего не заказывает."""
    cfg = CONFIG[collection]
    print("Сверяю выборки...")
    samples = list_samples(collection)
    print(f"  всего выборок в коллекции {collection}: {len(samples)}")

    sel = select_samples(collection, samples, years, with_extra=with_extra)
    print(f"  отобрано за {min(years)}-{max(years)}: {len(sel)}")
    if sel:
        print(f"    первая:    {sel[0]} ({samples[sel[0]]})")
        print(f"    последняя: {sel[-1]} ({samples[sel[-1]]})")

    if collection == "cps":
        # Покрытие по месяцам: дырку лучше увидеть здесь, чем удивиться ей в ряду
        by_year: dict[int, int] = {}
        for name in sel:
            m = _MONTHLY_RE.search(samples[name])
            by_year[int(m.group(2))] = by_year.get(int(m.group(2)), 0) + 1
        partial = {y: n for y, n in sorted(by_year.items()) if n != 12}
        print(f"  полных лет (12 мес.): {sum(1 for n in by_year.values() if n == 12)}")
        if partial:
            print(f"  неполные годы (год: месяцев): {partial}")
        have = set(by_year)
    else:
        have = {int(samples[n].split()[0]) for n in sel}

    missing = sorted(set(years) - have)
    if missing:
        print(f"  ⚠ нет выборок за годы: {missing}")
    for name in (cfg.get("extra", []) if with_extra else []):
        print(f"  + отдельная выборка: {name} ({samples[name]})")

    v = cfg["variables"]
    print(f"\nПеременных к заказу: {len(v)} — {', '.join(v)}")
    print("  (проверяются при отправке: metadata-endpoint переменных отсутствует)")
    return sel


def submit(collection: str, samples: list[str], description: str) -> str:
    body = {
        "description": description,
        "collection": collection,
        "dataFormat": "csv",
        "dataStructure": {"rectangular": {"on": "P"}},
        "samples": {s: {} for s in samples},
        "variables": {v: {} for v in CONFIG[collection]["variables"]},
    }
    r = _req(f"/extracts?collection={collection}&version=2", method="POST", body=body)
    num = str(r["number"])
    print(f"✓ заказ отправлен: extract #{num} ({len(samples)} выборок)")
    return num


def wait_and_download(collection: str, number: str, dest_dir: Path) -> None:
    """
    Опрос статуса. Сборка на стороне IPUMS занимает от минут до часов —
    это их очередь, ускорить нельзя.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    delay = 30
    while True:
        r = _req(f"/extracts/{number}?collection={collection}&version=2")
        status = r.get("status")
        print(f"  статус: {status}")
        if status == "completed":
            break
        if status == "failed":
            raise SystemExit(f"IPUMS: сборка не удалась — {r}")
        time.sleep(delay)
        delay = min(delay * 1.5, 300)

    links = r.get("downloadLinks", {})
    for kind in ("data", "ddiCodebook"):
        url = links.get(kind, {}).get("url")
        if not url:
            print(f"  ⚠ нет ссылки на {kind}")
            continue
        out = dest_dir / url.split("/")[-1]
        print(f"↓ {kind}: {out.name}")
        req = urllib.request.Request(url)
        req.add_header("Authorization", _key())
        with urllib.request.urlopen(req, timeout=900) as r_, open(out, "wb") as f:
            while chunk := r_.read(1 << 20):
                f.write(chunk)
        print(f"✓ {out} ({out.stat().st_size / 1e6:.1f} МБ)")


def main() -> None:
    ap = argparse.ArgumentParser(description="IPUMS: занятость по занятию x возрасту")
    ap.add_argument("--collection", choices=sorted(CONFIG), default="usa",
                    help="usa = ACS (мощнее, годовой); cps = месячный, но ячейки тонкие")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validate", action="store_true", help="сверить, ничего не заказывать")
    g.add_argument("--pilot", action="store_true", help="пилотная выгрузка (один год)")
    g.add_argument("--full", action="store_true", help="полный ряд")
    g.add_argument("--dotcom", action="store_true",
                   help="тонкие ACS 2001-2004: совпадающее окно для якоря дот-кома")
    args = ap.parse_args()

    c = args.collection
    if args.dotcom:
        if "dotcom" not in CONFIG[c]:
            raise SystemExit(f"у коллекции {c} нет набора dotcom")
        years = CONFIG[c]["dotcom"]
    elif args.pilot:
        years = CONFIG[c]["pilot"]
    else:
        years = CONFIG[c]["full"]
    # Дополнительные выборки (перепись 2000) идут только в полный ряд:
    # в пилоте они лишь замедлили бы сборку, ничего не проверяя.
    sel = validate(c, years, with_extra=args.full)
    if args.validate:
        print("\nПроверка завершена. Дальше: --pilot")
        return
    if not sel:
        raise SystemExit("не отобрано ни одной выборки — сначала --validate")

    tag = f"{c}_{'pilot' if args.pilot else 'dotcom' if args.dotcom else 'full'}"
    num = submit(c, sel, f"junior-dev research ({tag}): occupation x age")
    wait_and_download(c, num, RAW_DIR / tag)


if __name__ == "__main__":
    sys.exit(main())
