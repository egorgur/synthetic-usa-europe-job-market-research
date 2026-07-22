"""
ACS/перепись (IPUMS USA): разрез разработчиков по ОТРАСЛИ РАБОТОДАТЕЛЯ.

Зачем. M1 §5.1 назвал три кандидат-сигнала, отделяющих H1 («ИИ вытесняет джунов»)
от «коррекции после ковид-перенайма». Первый — сравнение возрастного профиля с
дот-комом — проверен на QWI и **отвергнут** (COLLECTION_LOG, A2): чем точнее задана
отрасль, тем сильнее эпизоды похожи. Остаётся второй, и он здесь.

Логика сигнала:

  коррекция перенайма локализована ТАМ, ГДЕ БЫЛ ПЕРЕНАЙМ — в tech-компаниях.
  H1 такой локализации не предсказывает: если ИИ съедает задачи джуна, разработчик
  в банке, ритейле и промышленности задет так же, как разработчик в софтверной фирме.

  => если спад 22-24 сосредоточен в tech и отсутствует вне tech — работает
     на «коррекцию»; если он одинаков по обе стороны — работает на H1.

Почему именно ACS. Нужен источник, где ОДНОВРЕМЕННО есть занятие и отрасль
работодателя. У Canaries нет отрасли, у QWI нет занятия (он строится по NAICS
работодателя, поэтому разработчик в банке попадает в Finance). У CPS оба разреза
есть, но ячейка 22-24 × разработчик — порядка 160 человек в год (COLLECTION_LOG, A3),
чего для разреза ещё и по отрасли заведомо мало. У ACS та же ячейка ~1240 человек.

Данные: `data/raw/ipums/usa_full/usa_00002.csv.gz` (~1.2 ГБ, 21 выборка: ACS 2005-2024
однолетние + перепись 2000 5%). Файл в git не хранится, воспроизводится
`python src/fetch_ipums.py --collection usa --full`.

Выход: `data/processed/acs_dev_by_industry.csv` — взвешенные численности по
год × возрастная группа × (разработчик/нет) × (tech/не-tech). Это агрегат, он в git.

Использование:
    python src/acs_tech_split.py            # пересобрать агрегат (~5 мин)
    python src/acs_tech_split.py --report   # только отчёт по готовому агрегату
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
# Две выгрузки: основная (ACS 2005-2024 + перепись 2000) и тонкие ACS 2001-2004,
# заказанные отдельно ради СОВПАДАЮЩЕГО окна дот-кома (`fetch_ipums.py --dotcom`).
# Читаются все .csv.gz, какие есть: недостающая выгрузка просто уменьшает набор лет,
# а не ломает сборку.
RAW_DIRS = [ROOT / "data/raw/ipums/usa_full", ROOT / "data/raw/ipums/usa_dotcom"]
OUT = ROOT / "data/processed/acs_dev_by_industry.csv"


def raw_files() -> list[Path]:
    return sorted(f for d in RAW_DIRS if d.is_dir() for f in d.glob("*.csv.gz"))

# --- Занятие ---------------------------------------------------------------
# OCC2010 — гармонизированная схема: переживает пересмотры кодировки занятий
# 2000/2010/2018 гг., поэтому 2000 год и 2024-й сравнимы напрямую.
#   1010 Computer Programmers
#   1020 Software Developers, Applications and Systems Software
#   1030 Web Developers
DEV_OCC = {1010, 1020, 1030}
DEV_CORE = {1020}          # узкое определение — для проверки устойчивости

# --- Отрасль работодателя --------------------------------------------------
# IND1990 — гармонизированная схема отраслей.
#   732 Computer and data processing services  (софтверные фирмы, интернет-компании)
#   322 Computers and related equipment        (производство вычислительной техники)
# Всё остальное — «не-tech»: банки, ритейл, госсектор, здравоохранение, промышленность.
TECH_IND = {732, 322}

USECOLS = ["YEAR", "AGE", "PERWT", "OCC2010", "IND1990", "EMPSTAT"]
DTYPES = {"YEAR": "int16", "AGE": "int16", "PERWT": "float32",
          "OCC2010": "int32", "IND1990": "int32", "EMPSTAT": "int8"}

# Границы совпадают с возрастными группами QWI (A02/A03/A04), чтобы два источника
# читались одной линейкой. 22-24 — прокси «джуна», как в протоколе.
AGE_BINS = [16, 19, 22, 25, 35, 45, 100]
AGE_LABELS = ["16-18", "19-21", "22-24", "25-34", "35-44", "45+"]


def build(chunksize: int = 2_000_000) -> pd.DataFrame:
    files = raw_files()
    if not files:
        sys.exit("нет выгрузок IPUMS в data/raw/ipums/*/\n"
                 "собрать: python src/fetch_ipums.py --collection usa --full\n"
                 "         python src/fetch_ipums.py --collection usa --dotcom")
    print(f"источников: {len(files)} — {', '.join(f.parent.name for f in files)}")

    parts = []
    rows = 0
    chunks = (ch for f in files
              for ch in pd.read_csv(f, usecols=USECOLS, dtype=DTYPES, chunksize=chunksize))
    for i, ch in enumerate(chunks, 1):
        rows += len(ch)
        ch = ch[(ch.EMPSTAT == 1) & (ch.AGE >= 16)]      # 1 = employed
        ch = ch.assign(
            agegrp=pd.cut(ch.AGE, bins=AGE_BINS, labels=AGE_LABELS, right=False),
            dev=np.where(ch.OCC2010.isin(DEV_CORE), "dev_core",
                         np.where(ch.OCC2010.isin(DEV_OCC), "dev_wide", "other")),
            # Услуги и производство техники держим врозь: устойчивость вывода
            # к включению 322 — отдельный вопрос, а после агрегации его не задать.
            tech=np.where(ch.IND1990 == 732, "tech_svc",
                          np.where(ch.IND1990 == 322, "tech_mfg", "nontech")),
        )
        # PERWT² нужен для эффективного размера выборки по Кишу: при неравных весах
        # число наблюдений завышает точность, и шумовой пол надо считать по n_eff.
        ch = ch.assign(w2=ch.PERWT.astype("float64") ** 2)
        parts.append(ch.groupby(["YEAR", "agegrp", "dev", "tech"], observed=True)
                       .agg(persons=("PERWT", "sum"), w2=("w2", "sum"),
                            n_raw=("PERWT", "size"))
                       .reset_index())
        print(f"  чанк {i}: прочитано {rows:,} строк", end="\r", flush=True)

    agg = (pd.concat(parts)
             .groupby(["YEAR", "agegrp", "dev", "tech"], observed=True)
             .sum().reset_index())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    agg.to_csv(OUT, index=False)
    print(f"\n✓ {OUT} — {len(agg):,} строк, годов {agg.YEAR.nunique()}")
    return agg


def load() -> pd.DataFrame:
    if not OUT.exists():
        sys.exit(f"нет {OUT} — сначала `python src/acs_tech_split.py`")
    return pd.read_csv(OUT)


def devs(agg: pd.DataFrame, wide: bool = True, with_mfg: bool = True) -> pd.DataFrame:
    """
    Разработчики: год × возраст × tech/не-tech.

    wide=True      — занятия 1010+1020+1030, иначе только 1020 (Software Developers).
    with_mfg=False — из tech исключается производство техники (IND1990 322),
                     остаются только компьютерные услуги (732).
    """
    keep = ["dev_core", "dev_wide"] if wide else ["dev_core"]
    d = agg[agg.dev.isin(keep)].copy()
    if not with_mfg:
        d = d[d.tech != "tech_mfg"]
    d["tech"] = np.where(d.tech == "nontech", "nontech", "tech")
    return (d.groupby(["YEAR", "agegrp", "tech"], observed=True)
             .agg(persons=("persons", "sum"), w2=("w2", "sum"), n_raw=("n_raw", "sum"))
             .reset_index())


def n_eff(persons: float, w2: float) -> float:
    """Эффективный размер выборки по Кишу: (Σw)² / Σw². При равных весах = n."""
    return persons ** 2 / w2 if w2 > 0 else np.nan


def rel_se(persons: float, w2: float) -> float:
    """
    Относительная стандартная ошибка взвешенной численности, %.

    Приближение: считаем как для простой случайной выборки размера n_eff.
    Расслоение и кластеризация ACS сюда не входят — IPUMS отдаёт CLUSTER/STRATA,
    но линеаризованная оценка потребовала бы держать микроданные. Поэтому это
    НИЖНЯЯ граница ошибки, и она подписана как таковая везде, где печатается.
    """
    ne = n_eff(persons, w2)
    return 100 / np.sqrt(ne) if ne and ne > 0 else np.nan


def index_to(d: pd.DataFrame, base_year: int, agegrp: str) -> pd.DataFrame:
    """Индекс численности к базовому году, отдельно по tech и не-tech."""
    s = (d[d.agegrp == agegrp]
         .pivot_table(index="YEAR", columns="tech", values="persons", aggfunc="sum"))
    return s / s.loc[base_year] * 100


def totals(agg: pd.DataFrame, wide: bool = True) -> pd.DataFrame:
    """Все разработчики данного возраста, без разреза по отрасли."""
    d = devs(agg, wide)
    return (d.groupby(["YEAR", "agegrp"], observed=True)
             .agg(persons=("persons", "sum"), w2=("w2", "sum"), n_raw=("n_raw", "sum"))
             .reset_index())


def _gap(agg: pd.DataFrame, base: int, end: int, agegrp: str,
         wide: bool = True, with_mfg: bool = True) -> float:
    """Разрыв индексов tech и не-tech в `end` при базе `base`, в пунктах."""
    idx = index_to(devs(agg, wide, with_mfg), base, agegrp)
    if end not in idx.index or base not in idx.index:
        return np.nan
    return idx.loc[end, "tech"] - idx.loc[end, "nontech"]


def report() -> None:
    agg = load()
    d = devs(agg)
    tot = totals(agg)
    years = sorted(d.YEAR.unique())
    print(f"Годы: {years[0]}, {years[1]} … {years[-1]}  (всего {len(years)})\n")

    # --- размер ячеек и шумовой пол ------------------------------------------
    cell = d[d.agegrp == "22-24"].set_index(["YEAR", "tech"])
    print("Ячейка «разработчик 22-24»: наблюдений / эфф. размер по Кишу / отн. ошибка")
    for y in (2000, 2005, 2019, 2022, 2023, 2024):
        if (y, "tech") not in cell.index:
            continue
        line = f"  {y}: "
        for t in ("tech", "nontech"):
            r = cell.loc[(y, t)]
            line += (f"{t:>8} n={int(r.n_raw):>5} n_eff={n_eff(r.persons, r.w2):>7.0f} "
                     f"±{rel_se(r.persons, r.w2):.1f}%   ")
        print(line)
    print("  (отн. ошибка — НИЖНЯЯ граница: расслоение и кластеризация ACS не учтены)\n")

    # --- ОСНОВНОЙ ТЕСТ -------------------------------------------------------
    print("=" * 74)
    print("ТЕСТ: спад разработчиков 22-24 в tech против не-tech, 2022 -> 2024")
    print("=" * 74)
    for label, ages in [("22-24 (джуны)", "22-24"), ("25-34", "25-34"),
                        ("35-44", "35-44"), ("45+", "45+")]:
        idx = index_to(d, 2022, ages)
        if 2024 not in idx.index:
            continue
        t, nt = idx.loc[2024, "tech"], idx.loc[2024, "nontech"]
        print(f"  {label:<14}  tech {t:6.1f}   не-tech {nt:6.1f}   "
              f"разрыв {t - nt:+6.1f} п.")

    # Шумовой пол разрыва: ошибка отношения двух лет по каждой стороне,
    # сложенная в квадратуре. Всё считается по n_eff, то есть с учётом весов.
    g = d[(d.agegrp == "22-24") & (d.YEAR.isin([2022, 2024]))].set_index(["YEAR", "tech"])
    se_side = {}
    for t in ("tech", "nontech"):
        v = [1 / n_eff(g.loc[(y, t), "persons"], g.loc[(y, t), "w2"]) for y in (2022, 2024)]
        se_side[t] = 100 * np.sqrt(sum(v))
    se_gap = np.sqrt(se_side["tech"] ** 2 + se_side["nontech"] ** 2)
    obs = _gap(agg, 2022, 2024, "22-24")
    print(f"\n  шумовой пол: ±{se_side['tech']:.1f} п. (tech), ±{se_side['nontech']:.1f} п. "
          f"(не-tech) -> ±{se_gap:.1f} п. на разрыв")
    print(f"  наблюдаемый разрыв {obs:+.1f} п. = {abs(obs) / se_gap:.1f} шумовых пола "
          f"(пол занижен: кластеризация ACS не учтена)")

    # --- КОНКУРИРУЮЩЕЕ ОБЪЯСНЕНИЕ: переток между отраслями -------------------
    print("\n" + "-" * 74)
    print("Проверка: не переток ли это? (уволенный из tech джун идёт в банк —")
    print("tech падает, не-tech растёт, а суммарный спрос не менялся)")
    print("-" * 74)
    for ages in ("22-24", "25-34", "35-44", "45+"):
        s = tot[tot.agegrp == ages].set_index("YEAR")["persons"]
        if 2022 in s.index and 2024 in s.index:
            print(f"  всего разработчиков {ages:<6}: 2022 -> 2024 = "
                  f"{s.loc[2024] / s.loc[2022] * 100:6.1f}  "
                  f"({s.loc[2022]:,.0f} -> {s.loc[2024]:,.0f})")

    # --- ПРОВЕРКА НА ВЗВЕШИВАНИЕ ---------------------------------------------
    # Средний вес в ячейке «вне tech» вырос со 114.0 (2022) до 126.2 (2024),
    # тогда как по всей занятой выборке ACS вес не менялся (104.2 -> 104.9).
    # Значит взвешенный рост вне tech почти весь идёт из сдвига весов, а не
    # из числа опрошенных. Считаем то же без весов — как долю наблюдений
    # в выборке года, — и смотрим, что переживает.
    print("\n" + "-" * 74)
    print("Устойчивость к взвешиванию (PERWT против доли наблюдений в выборке года)")
    print("-" * 74)
    samp = agg.groupby("YEAR").n_raw.sum()
    dj = d[d.agegrp == "22-24"]
    w = dj.pivot_table(index="YEAR", columns="tech", values="persons", aggfunc="sum")
    u = dj.pivot_table(index="YEAR", columns="tech", values="n_raw",
                       aggfunc="sum").div(samp, axis=0)
    for name, tbl in [("взвешенно  ", w), ("невзвешенно", u)]:
        idx = tbl / tbl.loc[2022] * 100
        tot = tbl.sum(axis=1) / tbl.sum(axis=1).loc[2022] * 100
        print(f"  {name} 2024: в tech {idx.loc[2024, 'tech']:5.1f}   "
              f"вне tech {idx.loc[2024, 'nontech']:5.1f}   ВСЕГО {tot.loc[2024]:5.1f}   "
              f"разрыв {idx.loc[2024, 'tech'] - idx.loc[2024, 'nontech']:+6.1f} п.")
    print("  => переживает: падение в tech (84.0 / 81.6) и знак разрыва (−30.2 / −19.4).")
    print("     НЕ переживает: величина роста вне tech и точное значение итога —")
    print("     суммарный индекс 22-24 лежит между 92.9 и 101.6, то есть 'примерно")
    print("     плоско', но НЕ 'ровно не упало'.")

    # --- ЯКОРЬ ДОТ-КОМА, СОВПАДАЮЩЕЕ ОКНО -----------------------------------
    # Нынешний эпизод меряется как 2022 -> 2024, значит и дот-ком надо мерить
    # за два года от пика: 2000 -> 2002. Сравнение 2000 -> 2005 (5 лет, причём
    # 2005 — уже отскок) сопоставляло бы разной длины окна — ошибка, которую
    # пришлось чинить в QWI-части (HORIZON=10 в src/qwi_profiles.py).
    print("\n" + "-" * 74)
    print("Якорь дот-кома: то же окно по прошедшему времени (2 года от пика)")
    print("-" * 74)
    windows = [("дот-ком", 2000, 2002), ("сейчас", 2022, 2024)]
    have_years = set(d.YEAR.unique())
    for label, b, e in windows:
        if e not in have_years:
            print(f"  {label}: нет данных за {e} — "
                  f"собрать `python src/fetch_ipums.py --collection usa --dotcom`")
            continue
        idx = index_to(d, b, "22-24")
        t, nt = idx.loc[e, "tech"], idx.loc[e, "nontech"]
        cell = d[(d.agegrp == "22-24") & (d.YEAR.isin([b, e]))].set_index(["YEAR", "tech"])
        se = {}
        for side in ("tech", "nontech"):
            v = [1 / n_eff(cell.loc[(y, side), "persons"], cell.loc[(y, side), "w2"])
                 for y in (b, e)]
            se[side] = 100 * np.sqrt(sum(v))
        se_g = np.sqrt(se["tech"] ** 2 + se["nontech"] ** 2)
        print(f"  {label:<8} {b}->{e}:  tech {t:6.1f}   не-tech {nt:6.1f}   "
              f"разрыв {t - nt:+6.1f} п.  (шумовой пол ±{se_g:.1f})")

    if 2002 in have_years:
        # То же без весов. Обязательно: база 2000 — перепись (вес ~20 на наблюдение),
        # конец 2002 — тонкий ACS (вес ~250), и взвешенная разность между ними
        # особенно уязвима к сдвигу весов.
        u = (d[d.agegrp == "22-24"]
             .pivot_table(index="YEAR", columns="tech", values="n_raw", aggfunc="sum")
             .div(agg.groupby("YEAR").n_raw.sum(), axis=0))
        print("\n  Устойчивость к взвешиванию на обоих окнах:")
        rows = []
        for label, b, e in windows:
            if e not in have_years:
                continue
            gw = _gap(agg, b, e, "22-24")
            iu = u / u.loc[b] * 100
            gu = iu.loc[e, "tech"] - iu.loc[e, "nontech"]
            tw = index_to(d, b, "22-24")  # для итога считаем сумму сторон
            tot_w = (d[(d.agegrp == "22-24")]
                     .pivot_table(index="YEAR", columns="tech", values="persons",
                                  aggfunc="sum").sum(axis=1))
            rows.append({"эпизод": label, "окно": f"{b}->{e}",
                         "разрыв взвеш.": round(gw, 1), "разрыв невзвеш.": round(gu, 1),
                         "итог взвеш.": round(tot_w.loc[e] / tot_w.loc[b] * 100, 1),
                         "итог невзвеш.": round(u.sum(axis=1).loc[e] /
                                                u.sum(axis=1).loc[b] * 100, 1)})
        cmp = pd.DataFrame(rows).set_index("эпизод")
        print(cmp.to_string())

        dd_w = cmp.loc["сейчас", "разрыв взвеш."] - cmp.loc["дот-ком", "разрыв взвеш."]
        dd_u = cmp.loc["сейчас", "разрыв невзвеш."] - cmp.loc["дот-ком", "разрыв невзвеш."]
        print(f"\n  разница эпизодов: {dd_w:+.1f} п. взвешенно, {dd_u:+.1f} п. невзвешенно")
        print("  🚩 ВЫВОД: тест НЕДОСТАТОЧНО МОЩЕН со стороны дот-кома.")
        print("     Ячейки 2001-2002 — 105-297 наблюдений (тестовые ACS ~0.4%), шумовой пол")
        print("     разрыва ±15 п. Точечные оценки дот-комовского разрыва расходятся")
        print("     от −0.2 до −10.8 в зависимости от взвешивания, и обе внутри пола.")
        print("     Значит: асимметрия НЫНЕШНЕГО эпизода установлена (2.9 пола), а вот")
        print("     утверждать, что в дот-коме её НЕ БЫЛО, эти данные не позволяют.")

    # Старое, несовпадающее окно — оставлено для сопоставимости с прежней версией отчёта.
    if 2005 in have_years:
        idx = index_to(d, 2000, "22-24")
        print(f"\n  для сравнения, прежнее несовпадающее окно 2000->2005: "
              f"разрыв {idx.loc[2005, 'tech'] - idx.loc[2005, 'nontech']:+.1f} п. "
              f"(5 лет против 2, конец — уже отскок)")

    # --- РАЗВЁРТКА ПО СПЕЦИФИКАЦИЯМ ------------------------------------------
    print("\n" + "-" * 74)
    print("Развёртка разрыва 22-24 по спецификациям (вместо доверительного интервала)")
    print("-" * 74)
    rows = []
    for base in (2019, 2021, 2022, 2023):
        for wide in (True, False):
            for mfg in (True, False):
                rows.append({
                    "база": base,
                    "занятие": "1010+1020+1030" if wide else "только 1020",
                    "tech =": "732+322" if mfg else "только 732",
                    "разрыв, п.": round(_gap(agg, base, 2024, "22-24", wide, mfg), 1)})
    spec = pd.DataFrame(rows)
    print(spec.to_string(index=False))
    lo, hi = spec["разрыв, п."].min(), spec["разрыв, п."].max()
    print(f"\n  диапазон по {len(spec)} спецификациям: {lo:+.1f} … {hi:+.1f} п.  "
          f"(медиана {spec['разрыв, п.'].median():+.1f})")
    print(f"  знак разрыва одинаков во всех спецификациях: "
          f"{'да' if lo * hi > 0 else 'НЕТ'}")

    # --- РАЗРЫВЫ КОДИРОВКИ ЗАНЯТИЙ -------------------------------------------
    # OCC2010 заявлена как гармонизированная, но пересмотры SOC она переживает
    # не бесшовно. Ищем годы, где численность профессии в целом скачет неправдоподобно.
    print("\n" + "-" * 74)
    print("Диагностика: разрывы кодировки занятий (OCC2010 гармонизирует НЕ бесшовно)")
    print("-" * 74)
    w = agg[agg.dev != "other"].groupby(["YEAR", "dev"], observed=True).persons.sum().unstack()
    yoy = w.sum(axis=1).pct_change() * 100
    for grp in ("dev_core", "dev_wide"):
        j = (w[grp].pct_change() * 100).abs()
        bad = j[j > 15].dropna()
        for y, v in bad.items():
            print(f"  {grp}: {y} — скачок {w[grp].pct_change().loc[y] * 100:+.1f}% "
                  f"(вся профессия {yoy.loc[y]:+.1f}%)")
    print("  => сравнивать УРОВНИ через эти годы нельзя.")
    print("     Разрыв tech − не-tech от этого защищён: пересмотр кодировки одинаково")
    print("     задевает обе стороны контраста внутри одного года.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--report", action="store_true",
                    help="не пересобирать агрегат, только отчёт")
    args = ap.parse_args()
    if not args.report:
        build()
    report()


if __name__ == "__main__":
    sys.exit(main())
