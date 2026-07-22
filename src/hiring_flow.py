"""
Сигнал S1 на потоке найма, а не на запасе занятости.

Зачем отдельный модуль. Раздел «ставки против джунов» изначально считался на
Canaries — это ЗАПАС занятости. Запас реагирует на цикл медленно и с лагом:
он падает, пока приток ниже выбытия, даже если сам приток уже нормализовался.
Проверять «восстанавливается ли найм вслед за смягчением ставок» на запасе —
значит проверять гипотезу на переменной, которая по построению не может
ответить быстро.

QWI даёт поток (`qwi_hires`) рядом с запасом (`qwi_employment`) на одних и тех
же ячейках возраст x отрасль. Ниже — тот же тест на потоке.

Две дисциплины, обе обязательны:
  * год-к-году по одному и тому же кварталу — в найме сильная сезонность
    (Q2/Q3 выше Q4/Q1), и последовательные кварталы несопоставимы;
  * все возрастные когорты сразу — иначе общесекторный цикл невозможно
    отличить от специфичного для джунов.

Использование:
    import hiring_flow as HF
    HF.report()
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SERIES = ROOT / "data/processed/unified_timeseries.csv"

WINDOW = pd.Timestamp("2022-10-01")      # база исследования, 2022Q4
COHORTS = ["22-24", "25-34", "35-44", "45-54"]
INDUSTRY = "Information"


def load() -> pd.DataFrame:
    if not SERIES.exists():
        raise SystemExit(f"нет {SERIES} — сначала src/load_series.py")
    d = pd.read_csv(SERIES, parse_dates=["observation_date"])
    return d[d.variable_type.isin(["qwi_hires", "qwi_employment"])]


def _series(d, vt, cohort, industry=INDUSTRY):
    c = f"{cohort} × {industry}"
    x = d[(d.variable_type == vt) & (d.cohort == c)]
    return x.set_index("observation_date").value.sort_index()


def yoy(d, vt, industry=INDUSTRY) -> pd.DataFrame:
    """Год-к-году, %, по когортам. Сезонность снимается сравнением с тем же кварталом."""
    out = {}
    for k in COHORTS:
        x = _series(d, vt, k, industry)
        out[k] = 100 * (x / x.shift(4) - 1)
    return pd.DataFrame(out).dropna()


def cumulative_deficit(d, vt="qwi_hires", industry=INDUSTRY) -> pd.Series:
    """Накопленный найм 2023Q1+ в % от темпа 2022 года.

    Отвечает на вопрос, которого не видно в темпах роста: насколько глубока
    яма в УРОВНЕ. Запас занятости интегрирует именно её.
    """
    out = {}
    for k in COHORTS:
        x = _series(d, vt, k, industry)
        base = x["2022"].mean()
        act = x[x.index >= pd.Timestamp("2023-01-01")]
        out[k] = 100 * act.sum() / (base * len(act))
    return pd.Series(out)


def canaries_qwi_correlation():
    """Сверка Canaries × QWI: на уровнях против приростов.

    Зачем. В разделе про тайминг способностей ИИ работа сама отвергает корреляцию
    УРОВНЕЙ как неинформативную («любые два монотонных ряда так коррелируют»),
    а в разделе про зависимую переменную опирается на корреляцию уровней 0.926.
    Один и тот же приём нельзя отвергать на одной странице и использовать на другой.

    Ниже — тот же вопрос на приростах, с разверткой по способу снятия сезонности,
    потому что от него результат зависит сильно.
    """
    d = pd.read_csv(SERIES, parse_dates=["observation_date"])
    can = (d[(d.variable_type == "employment_index")
             & (d.cohort == "Early Career 1 (22-25)")]
           .set_index("observation_date").value.sort_index().resample("QS").mean())
    qwi = (d[(d.variable_type == "qwi_employment")
             & (d.cohort == f"22-24 × {INDUSTRY}")]
           .set_index("observation_date").value.sort_index())

    import math

    def corr(a, b):
        j = pd.concat([a, b], axis=1, keys=["c", "q"], sort=True).dropna()
        j = j[j.index >= WINDOW]
        n, r = len(j), j.c.corr(j.q)
        t = r * math.sqrt((n - 2) / (1 - r * r)) if abs(r) < 1 else float("nan")
        return r, n, t

    rows = [
        ("уровни, сырые",                        can,                       qwi),
        ("уровни, QWI сглажен 4-кв. MA",         can,                       qwi.rolling(4).mean()),
        ("приросты кв/кв, оба сырые",            can.diff(),                qwi.diff()),
        ("приросты год-к-году, оба сырые",       can.diff(4),               qwi.diff(4)),
        ("приросты кв/кв, оба сглажены 4-кв.",   can.rolling(4).mean().diff(),
                                                 qwi.rolling(4).mean().diff()),
    ]
    print("=" * 72)
    print("СВЕРКА Canaries × QWI: уровни против приростов")
    print("=" * 72)
    for lbl, a, b in rows:
        r, n, t = corr(a, b)
        print(f"  {lbl:36s} r={r:+.3f}  N={n:2d}  t={t:+6.2f}")

    tr = pd.Series(range(len(can[can.index >= WINDOW])), index=can[can.index >= WINDOW].index)
    print(f"\n  контроль — каждый ряд против линейного тренда:")
    print(f"    Canaries r={can[can.index >= WINDOW].corr(tr):+.3f}   "
          f"QWI r={qwi[qwi.index >= WINDOW].reindex(tr.index).corr(tr):+.3f}")
    print("\n  ЧТЕНИЕ: уровни неинформативны — оба ряда почти линейны по времени.")
    print("  Со-движение переживает дифференцирование, но величина зависит от фильтра:")
    print("  консервативная оценка (кв/кв, без сглаживания) ~+0.5, год-к-году ~+0.98.")
    print("  У год-к-году окна перекрываются, поэтому t завышен и как значимость")
    print("  его читать нельзя. Цитировать надо консервативную.")
    print("=" * 72)


def report():
    d = load()
    hf, st = yoy(d, "qwi_hires"), yoy(d, "qwi_employment")
    hf, st = hf[hf.index >= WINDOW], st[st.index >= WINDOW]

    print("=" * 72)
    print("S1 на ПОТОКЕ найма против S1 на ЗАПАСЕ занятости")
    print(f"QWI, отрасль {INDUSTRY}, год-к-году %, тот же квартал")
    print("=" * 72)

    for name, tab in [("НАЙМ (поток)", hf), ("ЗАНЯТОСТЬ (запас)", st)]:
        print(f"\n{name}")
        print("  квартал " + " ".join(f"{k:>7s}" for k in tab.columns))
        for t, row in tab.iterrows():
            print(f"  {str(t)[:7]} " + " ".join(f"{v:7.1f}" for v in row))

    print("\n" + "-" * 72)
    print("Средние по годам — поток:")
    for y in ["2023", "2024", "2025"]:
        m = hf.loc[y].mean()
        gap = m["22-24"] - m["35-44"]
        print(f"  {y}: " + "  ".join(f"{k}={m[k]:6.1f}" for k in hf.columns)
              + f"   | 22-24 минус 35-44 = {gap:+5.1f} п.п.")

    print("\nДно потока внутри окна (все когорты вместе — это общесекторный цикл):")
    for k in hf.columns:
        print(f"  {k}: {hf[k].min():6.1f}% в {str(hf[k].idxmin())[:7]}"
              f"   последнее: {hf[k].iloc[-1]:6.1f}%")

    cd = cumulative_deficit(d)
    print("\nНакопленный найм 2023Q1-2025Q2, % от темпа 2022:")
    for k, v in cd.items():
        print(f"  {k}: {v:5.1f}%  (дефицит {v - 100:+5.1f} п.п.)")

    print("\n" + "=" * 72)
    print("ЧТЕНИЕ:")
    print("  1. Провал потока — ОБЩИЙ для всех возрастов (-34..-40% в 2023Q3)")
    print("     и совпадает с пиком ставки (авг-2023) и пиком ужесточения")
    print("     кредита (2023Q3). Простая форма H2 на потоке НЕ отвергается.")
    print("  2. Специфичное для джунов — только меньшее участие в отскоке")
    print("     2024 года (-12.3 п.п. против 35-44), и в 2025 разрыв исчезает.")
    print("  3. Запас продолжает падать не потому, что вытеснение идёт сейчас,")
    print("     а потому, что интегрирует более глубокую яму притока 2023-24.")
    print("=" * 72)
    return {"flow": hf, "stock": st, "cumulative": cd}


if __name__ == "__main__":
    report()
