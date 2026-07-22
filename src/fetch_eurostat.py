"""
Eurostat LFS: занятость по возрасту в отрасли «компьютерное программирование».

Зачем. До сих пор весь раздел про ЕС держался на индексах вакансий Indeed по DE/FR/GB
(M2, разд. 5): это поток объявлений, не занятость, и разреза по возрасту у него нет.
Eurostat LFS даёт национально репрезентативную ЗАНЯТОСТЬ с разрезом по возрасту —
то есть ту же зависимую переменную, что и в американской части работы.

Что берём и почему именно это:

  lfsa_egan22d — «Employed persons by detailed economic activity (NACE Rev. 2 two-digit)».
  Отрасль **J62** = Computer programming, consultancy and related activities.
  Это прямой европейский аналог NAICS 5415 (Computer Systems Design), на котором
  посчитана американская часть (`src/qwi_profiles.py`), поэтому два континента
  меряются одной линейкой.

  Альтернативы отвергнуты:
  - `lfsa_egai2d` (ISCO 2-значный, есть группа 25 «ICT professionals») — разреза
    по молодым возрастам НЕТ, только Y15-64 / Y20-64 / Y15-74 / Y_GE15;
  - `lfsa_egais` — возраст есть, но ISCO только 1-значный («Professionals» целиком);
  - `isoc_sks_itsp*` (ICT specialists) — возраста нет вообще.
  То есть разрез «занятие × молодой возраст» в открытом Eurostat недоступен,
  и приходится идти по отрасли — ровно как с QWI в американской части.

⚠️ Ограничения, обязательные в статью:
  1. **Возрастная корзина Y15-24**, а не 22-25. Включает подростков и студентов
     и потому шире «джуна»; сравнивать УРОВНИ с Canaries нельзя, только динамику.
  2. **Годовая частота.** На окне 2022-2025 это 4 точки. Никакой квартальной динамики.
  3. **J62 шире «разработчиков»**: сюда же ИТ-консалтинг и поддержка.
  4. **Флаги надёжности.** LFS — выборочное обследование, и ячейка «15-24 × J62»
     в малых странах мала. Eurostat помечает такие оценки (`u` — низкая надёжность,
     `d` — определение отличается). Флаг сохраняется в выгрузке и НЕ отбрасывается
     молча: решение принимает анализ.
  5. **Британии нет** после Brexit (ряды обрываются на 2019), хотя в вакансиях Indeed
     она есть. Совместить два прокси по GB не получится.

Использование:
    python src/fetch_eurostat.py            # скачать
    python src/fetch_eurostat.py --report   # отчёт по скачанному

Источник: https://ec.europa.eu/eurostat/databrowser/view/lfsa_egan22d
API: https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/
"""
import argparse
import io
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/raw/eurostat_lfs_j62_by_age.csv"
BASE = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfsa_egan22d"

# EU27 как агрегат + крупнейшие рынки разработки + Ирландия и Швеция
# (там доля ИТ в занятости высокая, эпизод должен быть виден отчётливее).
GEO = ["EU27_2020", "DE", "FR", "NL", "ES", "IT", "PL", "SE", "IE", "RO"]

# Y15-24 — единственная молодая корзина. Y25-49 и Y50-64 — старшие, для контраста
# «джуны против остальных», то есть для того же теста, что M2 делает по Canaries.
AGES = ["Y15-24", "Y25-49", "Y50-64", "Y_GE15"]

# J62 — целевая отрасль, TOTAL — контроль «вся экономика той же страны и возраста».
# Без контроля спад J62 нельзя отличить от общего спада занятости молодёжи.
NACE = ["J62", "TOTAL"]

START = 2008   # раньше NACE Rev.2 в этом ряде нет

UA = {"User-Agent": "research-collector/1.0 (academic use; Eurostat public API)"}


def fetch() -> pd.DataFrame:
    key = f"A.THS_PER.{'+'.join(AGES)}.T.{'+'.join(NACE)}.{'+'.join(GEO)}"
    url = f"{BASE}/{key}?format=SDMX-CSV&startPeriod={START}"
    print(f"↓ {len(GEO)} стран × {len(AGES)} возрастов × {len(NACE)} отраслей, с {START}")

    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
            raw = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        sys.exit(f"Eurostat вернул {e.code}: {e.read()[:400].decode('utf-8', 'replace')}")

    d = pd.read_csv(io.StringIO(raw))
    d = d.rename(columns={"TIME_PERIOD": "year", "OBS_VALUE": "ths_persons",
                          "OBS_FLAG": "flag"})
    d = d[["geo", "age", "nace_r2", "year", "ths_persons", "flag"]]
    d = d.sort_values(["geo", "nace_r2", "age", "year"]).reset_index(drop=True)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT, index=False)
    print(f"✓ {OUT} — {len(d):,} строк, {d.year.min()}–{d.year.max()}, "
          f"стран {d.geo.nunique()}")
    unreliable = d.flag.notna().sum()
    if unreliable:
        print(f"  помечено флагами Eurostat: {unreliable} значений "
              f"({', '.join(sorted(d.flag.dropna().unique()))})")
    return d


def load() -> pd.DataFrame:
    if not OUT.exists():
        sys.exit(f"нет {OUT} — сначала `python src/fetch_eurostat.py`")
    return pd.read_csv(OUT)


def relative(d: pd.DataFrame, geo: str, age: str, base: int) -> pd.Series:
    """
    Занятость в J62 данного возраста, ОТНОСИТЕЛЬНО той же возрастной группы
    во всей экономике, индекс к базовому году.

    Контроль обязателен: без него спад молодёжи в J62 неотличим от того, что
    молодёжи вообще стало меньше работать (демография, продление обучения).
    """
    s = d[(d.geo == geo) & (d.age == age)]
    j = s[s.nace_r2 == "J62"].set_index("year")["ths_persons"]
    t = s[s.nace_r2 == "TOTAL"].set_index("year")["ths_persons"]
    share = (j / t).dropna()
    return share / share.get(base) * 100 if base in share.index else pd.Series(dtype=float)


# Ревизия LFS по регламенту (EU) 2019/1700 (IESS) сломала сопоставимость:
# Eurostat ставит флаг `b` (break in time series) на 2021 год, и в доле
# «15-24 в J62» видно скачок +29% в 2020 и +11% в 2021, который реальной динамикой
# не является. Всё до 2021 в один ряд с последующим ставить нельзя.
FIRST_COMPARABLE = 2021
BASE_Y = 2022


def report() -> None:
    d = load()
    last = int(d.year.max())
    print(f"Скачано: {d.year.min()}–{last}, стран {d.geo.nunique()}")
    print(f"⚠ Сопоставимое окно: {FIRST_COMPARABLE}–{last}. Ранее — разрыв ряда "
          f"(ревизия LFS, флаг `b` Eurostat на 2021).\n")

    # --- надёжность ячеек: решаем, какие страны вообще читать -----------------
    cell = d[(d.age == "Y15-24") & (d.nace_r2 == "J62") & (d.year >= FIRST_COMPARABLE)]
    flg = cell.pivot_table(index="geo", columns="year", values="flag", aggfunc="first")
    bad = [g for g in flg.index if flg.loc[g].fillna("").str.contains("u").any()]
    print("Ячейка «15-24 × J62», тыс. человек:")
    print(cell.pivot_table(index="geo", columns="year", values="ths_persons")
          .round(1).to_string())
    print("\nфлаги Eurostat (u — низкая надёжность, d — иное определение, b — разрыв):")
    print(flg.fillna("·").to_string())
    print(f"\n=> исключаются как ненадёжные: {', '.join(bad) if bad else '—'}")

    keep = [g for g in GEO if g not in bad]

    # --- ОСНОВНОЙ РЕЗУЛЬТАТ --------------------------------------------------
    print("\n" + "=" * 78)
    print("Доля возрастной группы в J62 относительно её доли во всей экономике,")
    print(f"индекс к {BASE_Y} = 100  (аналог относительной меры Canaries)")
    print("=" * 78)
    rows = []
    for g in keep:
        r = {"страна": g}
        for a in ("Y15-24", "Y25-49", "Y50-64"):
            s = relative(d, g, a, BASE_Y)
            r[a] = round(s.get(last), 1) if last in s.index else None
        if r.get("Y15-24") is not None and r.get("Y25-49") is not None:
            r["разрыв мол.−ср."] = round(r["Y15-24"] - r["Y25-49"], 1)
        rows.append(r)
    print(pd.DataFrame(rows).set_index("страна").to_string())

    # --- траектория разрыва: одна точка не показывает, когда началось ---------
    print("\n" + "-" * 78)
    print("Траектория разрыва «15-24 минус 25-49», пункты (когда началось расхождение)")
    print("-" * 78)
    traj = {}
    for g in keep:
        y = relative(d, g, "Y15-24", BASE_Y)
        m = relative(d, g, "Y25-49", BASE_Y)
        gap = (y - m).dropna()
        traj[g] = gap[gap.index >= FIRST_COMPARABLE].round(1)
    print(pd.DataFrame(traj).to_string())

    print("\n⚠ Y15-24 включает подростков и студентов — это НЕ «джун» в смысле протокола.")
    print("  Сопоставима динамика, не уровень. Четыре-пять годовых точек, не квартальный ряд.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--report", action="store_true", help="не скачивать, только отчёт")
    args = ap.parse_args()
    if not args.report:
        fetch()
    report()


if __name__ == "__main__":
    sys.exit(main())
