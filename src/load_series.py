"""
Unified timeseries loader for employment, vacancies, macro controls, and AI metrics.

Loads data from raw CSV sources and consolidates into a single standardized format:
observation_date, value, source, variable_type, geography, notes

Output: data/processed/unified_timeseries.csv
"""
import pandas as pd
import numpy as np
from pathlib import Path


RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
PROC_DIR.mkdir(exist_ok=True)

def load_canaries():
    """Stanford Canaries Dashboard: junior employment index."""
    base = RAW_DIR / "Stanford Canaries Dashboard"
    series = []

    # Software developers by age: focus on Early Career 1 (22-25)
    df = pd.read_csv(base / "canaries_software_developers_results/canaries_software_developers.csv")
    df["observation_date"] = pd.to_datetime(df["observation_date"])
    for date, val in zip(df["observation_date"], df["Early Career 1 (22-25)"]):
        if pd.notna(val):
            series.append({
                "observation_date": date,
                "value": val,
                "source": "Stanford Canaries Dashboard",
                "variable_type": "employment_index",
                "geography": "US",
                "cohort": "Early Career 1 (22-25)",
                "notes": "Employment index for software developers, age 22-25. Base=100 on 2022-11-01.",
            })

    # Age × AI-exposure.
    # NB: the quintile is a ROW facet (column `exposure_quintile`), not a column name.
    # An earlier version scanned df_exp.columns for "Quintile 5 (most exposed)", found
    # nothing, and silently emitted zero rows — the failure was invisible because no
    # consumer checked. Hence the explicit assertions below.
    df_exp = pd.read_csv(base / "canaries_age_by_exposure_results/canaries_age_by_exposure.csv")
    df_exp["observation_date"] = pd.to_datetime(df_exp["observation_date"])

    assert "exposure_quintile" in df_exp.columns, \
        f"ожидалась колонка exposure_quintile, есть: {list(df_exp.columns)}"

    QUINTILE = "Quintile 5 (most exposed)"
    quintiles = set(df_exp["exposure_quintile"].unique())
    assert QUINTILE in quintiles, f"нет квинтиля {QUINTILE!r}; есть: {sorted(quintiles)}"

    most_exposed = df_exp[df_exp["exposure_quintile"] == QUINTILE]
    age_cols = [c for c in df_exp.columns
                if c not in ("observation_date", "exposure_quintile", "vintage")]

    for age in age_cols:
        for date, val in zip(most_exposed["observation_date"], most_exposed[age]):
            if pd.notna(val):
                series.append({
                    "observation_date": date,
                    "value": val,
                    "source": "Stanford Canaries Dashboard",
                    "variable_type": "employment_index_ai_exposed",
                    "geography": "US",
                    "cohort": f"{age} × {QUINTILE}",
                    "notes": f"Employment index, age {age}, AI-exposure {QUINTILE}. "
                             "Base=100 on 2022-11-01.",
                })

    out = pd.DataFrame(series)
    n_exposed = (out["variable_type"] == "employment_index_ai_exposed").sum()
    assert n_exposed > 0, "age × exposure не загрузился — проверь схему исходного CSV"
    return out

def load_indeed_vacancies():
    """Indeed Hiring Lab: software development job postings."""
    series = []

    # US Software Development sector time series
    df_us = pd.read_csv(RAW_DIR / "indeed_US_job_postings_by_sector_US.csv")
    df_us["date"] = pd.to_datetime(df_us["date"])

    for _, row in df_us[df_us["display_name"] == "Software Development"].iterrows():
        if row["variable"] == "total postings":  # Use total, not new
            series.append({
                "observation_date": row["date"],
                "value": row["indeed_job_postings_index"],
                "source": "Indeed Hiring Lab (GitHub)",
                "variable_type": "vacancy_index_softdev",
                "geography": "US",
                "cohort": None,
                "notes": f"Job postings index for Software Development. Variable: {row['variable']}. Base=100 (2020-02).",
            })

    # EU country aggregates (DE, FR, GB as sample)
    for country in ["DE", "FR", "GB"]:
        df = pd.read_csv(RAW_DIR / f"indeed_{country}_job_postings_by_sector_{country}.csv")
        df["date"] = pd.to_datetime(df["date"])

        for _, row in df[df["display_name"] == "Software Development"].iterrows():
            if row["variable"] == "total postings":
                series.append({
                    "observation_date": row["date"],
                    "value": row["indeed_job_postings_index"],
                    "source": "Indeed Hiring Lab (GitHub)",
                    "variable_type": "vacancy_index_softdev",
                    "geography": country,
                    "cohort": None,
                    "notes": f"Job postings index for Software Development, {country}. Base=100 (2020-02).",
                })

    return pd.DataFrame(series)

def load_fred_macro():
    """FRED: Federal Funds Effective Rate + Indeed softdev (redundant but from FRED)."""
    series = []

    # Federal Funds Effective Rate (H2: macro control)
    df_rates = pd.read_csv(RAW_DIR / "fred_fedfunds.csv")
    df_rates["observation_date"] = pd.to_datetime(df_rates["observation_date"])

    for _, row in df_rates.iterrows():
        if pd.notna(row["FEDFUNDS"]):
            series.append({
                "observation_date": row["observation_date"],
                "value": row["FEDFUNDS"],
                "source": "FRED (Federal Reserve)",
                "variable_type": "interest_rate_fedfunds",
                "geography": "US",
                "cohort": None,
                "notes": "Federal Funds Effective Rate (%). Monthly.",
            })

    # SLOOS — Senior Loan Officer Opinion Survey, чистый процент банков,
    # ужесточивших стандарты по коммерческим кредитам. Для H2 это прямее ставки:
    # ставка — цена денег, SLOOS — их ДОСТУПНОСТЬ, а нанимающая джунов фирма
    # упирается в доступность. Ряд с 1990Q2, то есть покрывает и дот-ком.
    # M2 разд. 7 показал, что совокупный VC как индикатор H2 непригоден
    # (концентрация в нескольких ИИ-лабораториях); SLOOS этой болезни не имеет.
    for sid, who in [("drtscilm", "крупные и средние фирмы"), ("drtscis", "малые фирмы")]:
        f = RAW_DIR / f"fred_sloos_{sid}.csv"
        if not f.exists():
            continue
        df_s = pd.read_csv(f)
        col = sid.upper()
        df_s["observation_date"] = pd.to_datetime(df_s["observation_date"])
        for _, row in df_s.iterrows():
            if pd.notna(row[col]):
                series.append({
                    "observation_date": row["observation_date"],
                    "value": row[col],
                    "source": "FRED (Federal Reserve, SLOOS)",
                    "variable_type": f"credit_tightening_{sid}",
                    "geography": "US",
                    "cohort": None,
                    "notes": f"SLOOS: чистый % банков, ужесточивших стандарты C&I кредитов, "
                             f"{who}. Квартально, с 1990Q2. Положительное = ужесточение.",
                })

    # Indeed Software Development from FRED (for validation/comparison)
    df_indeed = pd.read_csv(RAW_DIR / "fred_indeed_softdev_us.csv")
    df_indeed["observation_date"] = pd.to_datetime(df_indeed["observation_date"])

    for _, row in df_indeed.iterrows():
        if pd.notna(row["IHLIDXUSTPSOFTDEVE"]):
            series.append({
                "observation_date": row["observation_date"],
                "value": row["IHLIDXUSTPSOFTDEVE"],
                "source": "FRED (Indeed)",
                "variable_type": "vacancy_index_softdev",
                "geography": "US",
                "cohort": None,
                "notes": "Software Development job postings index from Indeed (FRED IHLIDXUSTPSOFTDEVE). Daily. Base=100 (2020-02).",
            })

    return pd.DataFrame(series)

def load_epoch_benchmarks():
    """Epoch AI: SWE-bench Verified (model capabilities over time)."""
    series = []

    df = pd.read_csv(RAW_DIR / "epoch_benchmark_data/swe_bench_verified.csv")
    df["Release date"] = pd.to_datetime(df["Release date"])

    for _, row in df.iterrows():
        series.append({
            "observation_date": row["Release date"],
            "value": row["mean_score"],
            "source": "Epoch AI (SWE-bench Verified)",
            "variable_type": "ai_capability_swe_bench",
            "geography": "Global",
            "cohort": row["Model version"],
            "notes": f"SWE-bench Verified score. Model: {row['Model version']}, Org: {row['Organization']}.",
        })

    return pd.DataFrame(series)

def load_epoch_prices():
    """Epoch AI: LLM inference pricing trends."""
    series = []

    df = pd.read_csv(RAW_DIR / "epoch_aa_data_with_math5.csv")
    df["Release Date"] = pd.to_datetime(df["Release Date"])

    for _, row in df.iterrows():
        if pd.notna(row["USD per 1M Tokens"]):
            series.append({
                "observation_date": row["Release Date"],
                "value": row["USD per 1M Tokens"],
                "source": "Epoch AI (Artificial Analysis)",
                "variable_type": "ai_inference_price_per_1m_tokens",
                "geography": "Global",
                "cohort": row["Model Name"],
                "notes": f"LLM inference price USD/1M tokens. Model: {row['Model Name']}.",
            })

    return pd.DataFrame(series)

def load_qwi():
    """
    QWI (Census LEHD): найм и занятость по возрастам, квартально, с 1994 года.

    Второй — независимый от ADP и национально репрезентативный — источник зависимой
    переменной, и единственный, дающий ПОТОК (`HirA`, найм за квартал), а не запас.
    Покрывает дот-ком 2001-2004, то есть даёт шаблон коррекции без ИИ.

    Файл собирается `src/fetch_qwi.py` (релиз пиннится там).
    """
    path = RAW_DIR / "qwi/qwi_us_sa_national_R2026Q2.csv.gz"
    if not path.exists():
        print(f"  ⚠ QWI пропущен: нет {path} — запусти python src/fetch_qwi.py")
        return pd.DataFrame()

    AGES = {"A02": "19-21", "A03": "22-24", "A04": "25-34",
            "A05": "35-44", "A06": "45-54", "A07": "55-64"}
    INDUSTRIES = {"00": "all industries", "51": "Information",
                  "54": "Professional, Scientific & Technical"}
    # Флаги LEHD, при которых значение публикуемо без существенного искажения.
    # Остальные (5 подавлено, 9 зашумлено, ...) не выбрасываются, а помечаются:
    # решение принимает анализ, а не загрузчик.
    GOOD_FLAGS = {1, 6, 10}

    df = pd.read_csv(path, dtype={"industry": str, "agegrp": str})
    df = df[(df.sex == 0) & df.agegrp.isin(AGES) & df.industry.isin(INDUSTRIES)]
    df["observation_date"] = pd.to_datetime(
        dict(year=df.year, month=(df.quarter - 1) * 3 + 1, day=1)
    )

    series = []
    for measure, vtype in [("Emp", "qwi_employment"), ("HirA", "qwi_hires")]:
        flag_col = "s" + measure
        for _, row in df.iterrows():
            val = row[measure]
            if pd.isna(val):
                continue
            suspect = "" if row[flag_col] in GOOD_FLAGS else \
                      f" ВНИМАНИЕ: флаг качества LEHD={row[flag_col]} (подавлено/искажено)."
            series.append({
                "observation_date": row["observation_date"],
                "value": val,
                "source": "Census LEHD QWI (R2026Q2)",
                "variable_type": vtype,
                "geography": "US",
                "cohort": f"{AGES[row['agegrp']]} × {INDUSTRIES[row['industry']]}",
                "notes": (
                    f"{'Beginning-of-quarter employment' if measure == 'Emp' else 'Hires (all accessions)'}, "
                    f"counts. Age {AGES[row['agegrp']]}, NAICS {row['industry']} "
                    f"({INDUSTRIES[row['industry']]}), both sexes, private ownership. "
                    f"Quarterly, NOT seasonally adjusted.{suspect}"
                ),
            })

    out = pd.DataFrame(series)
    assert len(out) > 0, "QWI не загрузился — проверь схему файла"
    return out


def consolidate():
    """Consolidate all series into single wide dataframe."""
    print("Loading data...")

    dfs = [
        load_canaries(),
        load_indeed_vacancies(),
        load_fred_macro(),
        load_epoch_benchmarks(),
        load_epoch_prices(),
        load_qwi(),
    ]

    consolidated = pd.concat(dfs, ignore_index=True)
    consolidated = consolidated.sort_values("observation_date").reset_index(drop=True)

    # Ensure date format
    consolidated["observation_date"] = pd.to_datetime(consolidated["observation_date"])

    # Vintage берётся из данных, а не из системных часов: иначе выходной файл
    # меняется каждый день и в git видно ложный диff при неизменных входах.
    canaries_vintage = pd.read_csv(
        RAW_DIR / "Stanford Canaries Dashboard/canaries_software_developers_results"
                  "/canaries_software_developers.csv",
        usecols=["vintage"],
    )["vintage"].dropna().max()
    consolidated["vintage"] = canaries_vintage

    # Save unified timeseries
    output_path = PROC_DIR / "unified_timeseries.csv"
    consolidated.to_csv(output_path, index=False)
    print(f"✓ Consolidated {len(consolidated)} observations → {output_path}")

    # Summary by source
    print("\nSummary by source:")
    for src in consolidated["source"].unique():
        count = len(consolidated[consolidated["source"] == src])
        types = consolidated[consolidated["source"] == src]["variable_type"].unique()
        print(f"  {src}: {count} observations, {len(types)} types")

    # Summary by variable type
    print("\nSummary by variable type:")
    for vtype in consolidated["variable_type"].unique():
        count = len(consolidated[consolidated["variable_type"] == vtype])
        geos = consolidated[consolidated["variable_type"] == vtype]["geography"].unique()
        print(f"  {vtype}: {count} observations, geographies: {', '.join(geos)}")

    # Date range
    print(f"\nDate range: {consolidated['observation_date'].min()} → {consolidated['observation_date'].max()}")

    return consolidated

if __name__ == "__main__":
    consolidate()
