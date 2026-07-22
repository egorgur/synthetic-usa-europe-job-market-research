"""
Stack Overflow Developer Survey 2017-2025: распределение стажа во времени.

Зачем. M3 закрыл ЦЕНОВУЮ ветвь H4 с обеих сторон, и единственными кандидатами
на механизм разворота остались неценовые — прежде всего **проблема пайплайна опыта**
(«без джунов неоткуда взяться сеньорам»). В M1 она значится неоперационализированной.

Здесь она операционализируется. Механизм проверяемый: если джуны перестают входить
в профессию, распределение стажа стареет, и доля «0-2 года профессионального опыта»
падает год к году. Это наблюдаемый след, а не рассуждение.

⚠️ **Главное ограничение, из-за которого это согласующее свидетельство, а не основное.**
Выборка SO не репрезентативна и её состав дрейфует год к году: менялась и аудитория
сайта, и способ рекрутинга респондентов, и размер выборки (40 тыс. в 2017, 78 тыс.
в 2018, 49 тыс. в 2025). Ряд описывает **композицию аудитории Stack Overflow**,
а не рынок труда. Совпадение с ACS/QWI усиливает вывод, расхождение ничего не опровергает.

Дополнительно: с 2023 года у ИИ-ассистентов появился повод не ходить на Stack Overflow,
и аудитория сайта могла поменяться именно по оси стажа (джуны ушли к чат-ботам
раньше сеньоров). Это смещение действует **в ту же сторону**, что и проверяемая
гипотеза, и потому вывод «доля джунов падает» на этих данных подтвердить нельзя,
а вот её отсутствие — можно.

Годы 2023 и 2024 публично не отдаются по тому же URL-шаблону (возвращается HTML,
проверено 2026-07-22), поэтому в ряде дыра. 2015 не содержит колонки стажа,
2016 содержит корзину «2 - 5 лет», которая не режется по порогу 2 года.

Данные: zip-архивы в `data/raw/so_surveys/` (~86 МБ, в git не хранятся),
выход — `data/processed/so_experience_distribution.csv` (агрегат, хранится).

Использование:
    python src/fetch_so_survey.py            # скачать + собрать
    python src/fetch_so_survey.py --report   # отчёт по готовому агрегату
"""
import argparse
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ZIP_DIR = ROOT / "data/raw/so_surveys"
OUT = ROOT / "data/processed/so_experience_distribution.csv"
LOCAL_2025 = ROOT / "data/raw/so_survey_2025_results.csv"

URL = ("https://info.stackoverflowsolutions.com/rs/719-EMH-566/images/"
       "stack-overflow-developer-survey-{year}.zip")

# Колонка «профессиональный стаж» и способ отнести ответ к «0-2 года».
# Схема меняется трижды, поэтому маппинг явный, а не по регулярке:
# наугад подобранная колонка тихо подменила бы общий стаж профессиональным.
# Две меры, а не одна: у файла 2025 года колонки YearsCodePro нет, есть только
# YearsCode. Считаем обе там, где есть, — иначе пришлось бы либо выбросить 2025-й,
# либо молча склеить профессиональный стаж с общим.
COLUMN = {
    "pro": {                       # профессиональный стаж
        2017: "YearsCodedJob",     # категории «1 to 2 years», «2 to 3 years», …
        2018: "YearsCodingProf",   # категории «0-2 years», «3-5 years», …
        2019: "YearsCodePro",      # число либо «Less than 1 year» / «More than 50 years»
        2020: "YearsCodePro",
        2021: "YearsCodePro",
        2022: "YearsCodePro",
    },
    "total": {                     # общий стаж программирования, включая учёбу
        2017: "YearsProgram",
        2018: "YearsCoding",
        2019: "YearsCode",
        2020: "YearsCode",
        2021: "YearsCode",
        2022: "YearsCode",
        2025: "YearsCode",
    },
}
YEARS = sorted(set(COLUMN["pro"]) | set(COLUMN["total"]))

# Категории, попадающие в «0-2 года», для лет с категориальной шкалой.
# Границы точные: и у 2017, и у 2018 порог 2 года — граница корзины, а не середина.
JUNIOR_CATS = {
    ("pro", 2017): {"Less than a year", "1 to 2 years"},
    ("pro", 2018): {"0-2 years"},
    ("total", 2017): {"Less than a year", "1 to 2 years"},
    ("total", 2018): {"0-2 years"},
}

UA = {"User-Agent": "research-collector/1.0 (academic use; public survey data)"}


def download(year: int) -> Path:
    dest = ZIP_DIR / f"so_{year}.zip"
    if dest.exists() and dest.stat().st_size > 1_000_000:
        return dest
    ZIP_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(URL.format(year=year), headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    if not data[:2] == b"PK":
        raise RuntimeError(f"{year}: пришёл не zip ({len(data)} байт) — шаблон URL изменился")
    dest.write_bytes(data)
    return dest


def _read_year(year: int, col: str) -> pd.Series:
    """Колонка стажа за один год, как строки."""
    if year == 2025:
        if not LOCAL_2025.exists():
            raise FileNotFoundError(LOCAL_2025)
        return pd.read_csv(LOCAL_2025, usecols=[col], low_memory=False)[col]
    z = zipfile.ZipFile(download(year))
    main = max([n for n in z.namelist() if n.lower().endswith(".csv")],
               key=lambda n: z.getinfo(n).file_size)
    with z.open(main) as f:
        return pd.read_csv(io.BytesIO(f.read()), usecols=[col], low_memory=False)[col]


def _junior_share(measure: str, year: int, s: pd.Series) -> dict:
    s = s.dropna().astype(str).str.strip()
    n = len(s)
    if (measure, year) in JUNIOR_CATS:
        jun = s.isin(JUNIOR_CATS[(measure, year)]).sum()
    else:
        # Числовая шкала: «Less than 1 year» -> 0, «More than 50 years» -> 51.
        num = pd.to_numeric(
            s.replace({"Less than 1 year": "0", "More than 50 years": "51"}),
            errors="coerce")
        jun = (num <= 2).sum()
        n = int(num.notna().sum())
    return {"measure": measure, "year": year, "n_respondents": n, "n_junior": int(jun),
            "junior_share_pct": round(jun / n * 100, 2) if n else None,
            "column": COLUMN[measure][year]}


def build() -> pd.DataFrame:
    rows = []
    for measure in ("pro", "total"):
        for y in sorted(COLUMN[measure]):
            col = COLUMN[measure][y]
            try:
                rows.append(_junior_share(measure, y, _read_year(y, col)))
                print(f"  {measure:<5} {y}: доля 0-2 года = "
                      f"{rows[-1]['junior_share_pct']}% (N={rows[-1]['n_respondents']:,})")
            except Exception as e:
                print(f"  {measure:<5} {y}: ПРОПУЩЕН — {type(e).__name__}: {e}")
    d = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT, index=False)
    print(f"\n✓ {OUT}")
    return d


def load() -> pd.DataFrame:
    if not OUT.exists():
        sys.exit(f"нет {OUT} — сначала `python src/fetch_so_survey.py`")
    return pd.read_csv(OUT)


def report() -> None:
    d = load()
    for measure, title in [("pro", "профессиональный стаж"), ("total", "общий стаж")]:
        s = d[d.measure == measure].set_index("year")
        if s.empty:
            continue
        print(f"\nДоля респондентов со стажем 0-2 года ({title}), %:")
        print(s[["junior_share_pct", "n_respondents", "column"]].to_string())
        if 2019 in s.index:
            base, last = 2019, s.index.max()
            print(f"  {base} -> {last}: {s.loc[base, 'junior_share_pct']:.1f}% -> "
                  f"{s.loc[last, 'junior_share_pct']:.1f}%  "
                  f"({s.loc[last, 'junior_share_pct'] - s.loc[base, 'junior_share_pct']:+.1f} п.п.)")

    print("\n⚠ 2017 и 2018 несопоставимы с последующими: другая шкала (широкие корзины).")
    print("  Сравнивать между собой можно только годы с колонкой YearsCode/YearsCodePro.")
    print("⚠ 2023 и 2024 отсутствуют: публично не отдаются по URL-шаблону "
          "(проверено 2026-07-22).")
    print("⚠ Это композиция АУДИТОРИИ Stack Overflow, не рынка труда. Смещение из-за")
    print("  ухода джунов к ИИ-ассистентам действует в ту же сторону, что и гипотеза,")
    print("  поэтому падение доли здесь гипотезу не подтверждает — а её отсутствие")
    print("  было бы против неё.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--report", action="store_true", help="не пересобирать, только отчёт")
    args = ap.parse_args()
    if not args.report:
        build()
    report()


if __name__ == "__main__":
    sys.exit(main())
