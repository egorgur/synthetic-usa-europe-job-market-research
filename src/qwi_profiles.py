"""
QWI: возрастной профиль спада — нынешний эпизод против дот-кома.

Отвечает на задачу №1 из открытых (M1, разд. 5.1): нужен сигнал, где H1 (структурная,
ИИ) и «коррекция после ковид-перенайма» предсказывают РАЗНОЕ. Кандидат, названный там:
эпизод 2001-2004 — это коррекция без ИИ, то есть готовый шаблон. Если возрастной профиль
2022-2026 отличается от него КАЧЕСТВЕННО, а не по амплитуде, это работает против
«просто коррекции».

Данные: `src/fetch_qwi.py` (национальный файл QWI, релиз пиннится там же).

---

Три методических решения, каждое меняет ответ, поэтому вынесены наверх:

1. **Скользящее среднее 4 квартала.** QWI публикуется БЕЗ сезонной корректировки
   (`seasonadj=U` — других вариантов у sex-age файлов нет), а найм молодёжи резко
   сезонен. Без сглаживания сравниваются кварталы, а не эпизоды.

2. **Вычитание общеэкономического профиля.** Дот-ком был рецессией, где молодёжь
   страдала везде; нынешний рынок труда в целом здоров. Сравнивать сырые профили
   секторов — значит приписывать сектору разный макрофон. Поэтому всё считается как
   «сектор минус та же возрастная группа во всей экономике».
   ⚠️ Контроль неидеален: `industry='00'` включает и сами сектора 51/54 (~10%
   занятости), то есть обработанное сидит внутри контроля. Функция `relative_profile`
   умеет считать контроль как «все секторы, кроме целевого» — см. `exclude_self`.

3. **Совмещение по ПРОШЕДШЕМУ ВРЕМЕНИ, а не по календарю.** У эпизодов разная длина
   доступных данных: дот-ком виден на 14+ кварталов, нынешний — на 10 (данные
   обрываются 2025Q2). Сравнение «дно дот-кома против нынешней точки» сравнивало бы
   16 кварталов с 10. Везде фиксируется горизонт `k` кварталов от базы.

Использование:
    python src/qwi_profiles.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

QWI_FILE = Path("data/raw/qwi/qwi_us_sa_national_R2026Q2.csv.gz")

AGES = {
    "A02": "19-21",
    "A03": "22-24",
    "A04": "25-34",
    "A05": "35-44",
    "A06": "45-54",
    "A07": "55-64",
}

# Базы эпизодов. Дот-ком: 2000Q4 — пик занятости в Information перед обвалом.
# Нынешний: 2022Q4 — совпадает с базой Stanford Canaries (ноя-2022), чтобы
# результаты были сопоставимы с M2 напрямую.
DOTCOM_BASE = "2000Q4"
CURRENT_BASE = "2022Q4"

# Горизонт сравнения: сколько кварталов данных есть у более короткого эпизода.
HORIZON = 10

SECTORS = {"51": "Information", "54": "Prof/Sci/Tech"}


def load() -> pd.DataFrame:
    if not QWI_FILE.exists():
        raise SystemExit(f"нет {QWI_FILE} — сначала: python src/fetch_qwi.py")
    df = pd.read_csv(QWI_FILE, dtype={"industry": str, "agegrp": str})
    df = df[df.sex == 0]  # оба пола
    df["date"] = pd.PeriodIndex(
        [f"{y}Q{q}" for y, q in zip(df.year, df.quarter)], freq="Q"
    )
    return df


def _smoothed(df, industry, agegrp, measure):
    s = (
        df[(df.industry == industry) & (df.agegrp == agegrp)]
        .set_index("date")[measure]
        .sort_index()
    )
    return s.rolling(4).mean()


def _control(df, agegrp, measure, exclude=None):
    """Общеэкономический ряд для той же возрастной группы."""
    if exclude is None:
        return _smoothed(df, "00", agegrp, measure)
    # «все секторы кроме целевого»: суммируем 2-значные секторы, вычитая целевой
    sec = df[(df.agegrp == agegrp) & (df.industry != "00") & (df.industry != exclude)]
    s = sec.groupby("date")[measure].sum().sort_index()
    return s.rolling(4).mean()


def relative_change(df, industry, agegrp, base, k, measure, exclude_self=False):
    """
    Изменение сектора за k кварталов от базы, МИНУС изменение той же возрастной
    группы в экономике. В пунктах индекса (база = 100).
    """
    b = pd.Period(base, "Q")
    s = _smoothed(df, industry, agegrp, measure)
    c = _control(df, agegrp, measure, exclude=industry if exclude_self else None)
    try:
        v, v0, sb, cb = s.get(b + k), c.get(b + k), s.get(b), c.get(b)
    except Exception:
        return np.nan
    if any(x is None or pd.isna(x) for x in (v, v0, sb, cb)):
        return np.nan
    return (v / sb - v0 / cb) * 100


def profile(df, industry, base, k, measure, exclude_self=False) -> pd.Series:
    """Относительное изменение по всем возрастным группам."""
    return pd.Series(
        {
            lbl: relative_change(df, industry, a, base, k, measure, exclude_self)
            for a, lbl in AGES.items()
        }
    )


def notch(df, industry, base, k, measure="Emp", exclude_self=False) -> float:
    """
    «Зазубрина»: насколько 22-24 проседает НИЖЕ среднего своих соседей (19-21 и 25-34).

    Смысл: чистая коррекция перенайма («последним пришёл — первым ушёл») должна бить
    тем сильнее, чем моложе, то есть давать монотонный профиль и зазубрину около нуля.
    Провал, локализованный на возрасте входа выпускника вуза, монотонности не даёт.
    """
    g = lambda a: relative_change(df, industry, a, base, k, measure, exclude_self)
    return g("A03") - (g("A02") + g("A04")) / 2


def notch_spec_curve(df, industry, base, k, measure="Emp", shifts=(-3, -2, -1, 0)):
    """
    Развёртка зазубрины по сдвигу базы — вместо доверительного интервала.
    Конвенция M2, разд. 3: основная неопределённость здесь спецификационная,
    а не выборочная, поэтому печатается разброс по спецификациям.

    Сдвиги только НЕПОЛОЖИТЕЛЬНЫЕ: у нынешнего эпизода данных до 2025Q2, и при
    сдвиге базы вперёд горизонт k выходит за конец ряда. Чтобы сравнение эпизодов
    было честным, набор сдвигов у обоих должен совпадать.
    """
    out = {}
    for sh in shifts:
        b = str(pd.Period(base, "Q") + sh)
        out[sh] = notch(df, industry, b, k, measure)
    return pd.Series(out)


N4_FILE = Path("data/raw/qwi/qwi_states_n4_software_R2026Q2.csv.gz")
N4_WINDOW = (str(pd.Period(DOTCOM_BASE, "Q") - 3), "2025Q2")


def load_n4(industry: str = "5415"):
    """
    4-значный NAICS, собранный из файлов штатов, с БАЛАНСИРОВАННОЙ ПАНЕЛЬЮ.

    Зачем панель: штаты подключались к LEHD в разные годы, и покрытие растёт
    во времени — у 5415 в ячейке 22-24 это 24 штата в 1998, 36 в 2000, 49 к 2005.
    Наивная сумма по всем отчитывающимся штатам создала бы искусственный рост
    в ранние годы и тем самым нарисовала бы дот-кому спад глубже настоящего.
    Поэтому берутся только штаты с непрерывным покрытием на всём окне сравнения.

    Возвращает (данные по панели, множество штатов).
    """
    if not N4_FILE.exists():
        raise SystemExit(f"нет {N4_FILE} — сначала: python src/fetch_qwi.py --detail")
    d = pd.read_csv(N4_FILE, dtype={"industry": str, "agegrp": str})
    d["date"] = pd.PeriodIndex([f"{y}Q{q}" for y, q in zip(d.year, d.quarter)], freq="Q")
    d = d[d.industry == industry]

    win = pd.period_range(*N4_WINDOW, freq="Q")
    piv = (d[d.agegrp == "A03"]
           .pivot_table(index="geography", columns="date", values="Emp", aggfunc="first")
           .reindex(columns=win))
    panel = set(piv.dropna(axis=0, how="any").index)
    return d[d.geography.isin(panel)], panel


def n4_relative(d4, nat, agegrp, base, k, measure="Emp"):
    """Панель 4-значного NAICS минус та же возрастная группа во всей экономике США."""
    b = pd.Period(base, "Q")
    s = d4[d4.agegrp == agegrp].groupby("date")[measure].sum().sort_index().rolling(4).mean()
    c = (nat[nat.agegrp == agegrp].set_index("date")[measure]
         .sort_index().rolling(4).mean())
    try:
        v, v0, sb, cb = s.get(b + k), c.get(b + k), s.get(b), c.get(b)
    except Exception:
        return np.nan
    if any(x is None or pd.isna(x) for x in (v, v0, sb, cb)):
        return np.nan
    return (v / sb - v0 / cb) * 100


def report_n4(df, industry: str = "5415") -> None:
    """
    Тот же тест, что и на секторах, но на самой узкой доступной отрасли.

    ⚠️ Контроль здесь неоднородный: числитель — панель из 36 штатов, знаменатель —
    вся экономика США по национальному файлу. Разнести их на один и тот же набор
    штатов нельзя: национальный файл не разбит по штатам, а детальные файлы
    содержат только целевые отрасли. Считать это сравнением ФОРМ профиля,
    не уровней.
    """
    d4, panel = load_n4(industry)
    nat = df[df.industry == "00"]
    print(f"NAICS {industry}, сбалансированная панель {len(panel)} штатов, "
          f"относительно всех отраслей США, {HORIZON} кв. от базы")
    print("=" * 78)

    for measure, mname in [("Emp", "ЗАНЯТОСТЬ"), ("HirA", "НАЙМ")]:
        dot = {l: n4_relative(d4, nat, a, DOTCOM_BASE, HORIZON, measure) for a, l in AGES.items()}
        now = {l: n4_relative(d4, nat, a, CURRENT_BASE, HORIZON, measure) for a, l in AGES.items()}
        nch = lambda p: p["22-24"] - (p["19-21"] + p["25-34"]) / 2
        print(f"  {mname}")
        print("    дот-ком: " + " ".join(f"{k}={v:+6.1f}" for k, v in dot.items()))
        print("    сейчас : " + " ".join(f"{k}={v:+6.1f}" for k, v in now.items()))
        print(f"    зазубрина 22-24: дот-ком {nch(dot):+.1f}   сейчас {nch(now):+.1f}")

    print("\n  ЗАЗУБРИНА (занятость), развёртка по сдвигу базы:")
    for base, lbl in [(DOTCOM_BASE, "дот-ком"), (CURRENT_BASE, "сейчас ")]:
        row = []
        for sh in (-3, -2, -1, 0):
            b = str(pd.Period(base, "Q") + sh)
            g = lambda a: n4_relative(d4, nat, a, b, HORIZON)
            row.append(g("A03") - (g("A02") + g("A04")) / 2)
        print(f"    {lbl}: " + " ".join(f"{x:+6.1f}" for x in row)
              + f"   медиана {np.nanmedian(row):+.1f}")


def cross_check_canaries(df) -> pd.DataFrame:
    """
    Сверка QWI против Stanford Canaries — первая независимая проверка зависимой
    переменной в проекте.

    До сих пор все сигналы M1 стояли на выборке ADP, а её главный систематический риск
    (M2, разд. 3) — дрейф состава клиентской базы: если из панели ушли малые tech-фирмы,
    индекс покажет спад там, где сменились клиенты. Проверить это внутри Canaries нельзя
    (`canaries_composition` даёт один срез на ноя-2022). QWI такой проверкой и является:
    административные данные, национальное покрытие, состав панели не дрейфует.

    ⚠️ Ряды НЕ тождественны: Canaries — занятие «разработчики ПО», возраст 22-25,
    выборка ADP; QWI — сектор NAICS, возраст 22-24, вся страна. Сопоставимы траектории
    и порядок величины, но не уровни.
    """
    can_path = (
        Path("data/raw/Stanford Canaries Dashboard")
        / "canaries_software_developers_results/canaries_software_developers.csv"
    )
    if not can_path.exists():
        print(f"  ⚠ сверка пропущена: нет {can_path}")
        return pd.DataFrame()

    c = pd.read_csv(can_path)
    c["observation_date"] = pd.to_datetime(c["observation_date"])
    cq = c.set_index("observation_date")["Early Career 1 (22-25)"].sort_index().resample("QE").mean()
    cq.index = pd.PeriodIndex(cq.index, freq="Q")

    base = pd.Period(CURRENT_BASE, "Q")
    out = {"Canaries 22-25 (ADP)": cq / cq.get(base) * 100}
    for ind, name in SECTORS.items():
        s = _smoothed(df, ind, "A03", "Emp")
        out[f"QWI 22-24 {name}"] = s / s.get(base) * 100

    tab = pd.DataFrame(out).loc[base : df.date.max()]
    return tab


def report() -> None:
    df = load()
    last = df.date.max()
    print(f"QWI национальный, данные по {last}. Горизонт сравнения: {HORIZON} кв. от базы.")
    print(f"Дот-ком: база {DOTCOM_BASE}  |  нынешний эпизод: база {CURRENT_BASE}\n")

    for measure, mname in [("Emp", "ЗАНЯТОСТЬ (запас)"), ("HirA", "НАЙМ (поток)")]:
        print("=" * 78)
        print(f"{mname} — сектор минус та же возрастная группа в экономике, пункты")
        print("=" * 78)
        for ind, name in SECTORS.items():
            d = profile(df, ind, DOTCOM_BASE, HORIZON, measure)
            n = profile(df, ind, CURRENT_BASE, HORIZON, measure)
            print(f"  {name}")
            print("    дот-ком: " + "  ".join(f"{k}={v:+6.1f}" for k, v in d.items()))
            print("    сейчас : " + "  ".join(f"{k}={v:+6.1f}" for k, v in n.items()))
        print()

    print("=" * 78)
    print("ЗАЗУБРИНА на 22-24 (ниже среднего соседей), занятость, развёртка по базе")
    print("=" * 78)
    for ind, name in SECTORS.items():
        for base, lbl in [(DOTCOM_BASE, "дот-ком"), (CURRENT_BASE, "сейчас ")]:
            sc = notch_spec_curve(df, ind, base, HORIZON)
            vals = "  ".join(f"{v:+6.1f}" for v in sc)
            print(f"  {name:14s} {lbl}: {vals}   медиана {sc.median():+.1f}")
    print()

    print("=" * 78)
    print("ПРОВЕРКА: контроль без самого сектора (exclude_self)")
    print("=" * 78)
    for ind, name in SECTORS.items():
        a = notch(df, ind, CURRENT_BASE, HORIZON, exclude_self=False)
        b = notch(df, ind, CURRENT_BASE, HORIZON, exclude_self=True)
        print(f"  {name:14s} сейчас: контроль '00' {a:+.1f}  |  без сектора {b:+.1f}")
    print()

    if N4_FILE.exists():
        report_n4(df)
        print()

    print("=" * 78)
    print("СВЕРКА С CANARIES: сходятся ли независимые источники (база 2022Q4=100)")
    print("=" * 78)
    tab = cross_check_canaries(df)
    if not tab.empty:
        print(tab.round(1).to_string())
        c0 = tab.iloc[-1]
        print()
        print("  падение к концу ряда: " + "  ".join(f"{k}={v - 100:+.1f} п." for k, v in c0.items()))
        corr = tab.dropna().corr().iloc[0, 1:]
        print("  корреляция с Canaries: " + "  ".join(f"{k}={v:+.3f}" for k, v in corr.items()))
    print()

    print("=" * 78)
    print("ТРАЕКТОРИЯ 22-24, Information, относительно экономики")
    print("=" * 78)
    ks = range(0, HORIZON + 1)
    print("  кв. от базы: " + " ".join(f"{k:>5d}" for k in ks))
    for measure in ("Emp", "HirA"):
        for base, lbl in [(DOTCOM_BASE, "дот-ком"), (CURRENT_BASE, "сейчас ")]:
            v = [relative_change(df, "51", "A03", base, k, measure) for k in ks]
            row = " ".join(f"{x:+5.1f}" if pd.notna(x) else "    ." for x in v)
            print(f"  {measure:4s} {lbl}: {row}")


if __name__ == "__main__":
    report()
