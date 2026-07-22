"""
Проверка предтрендов у контрольных профессий (сигнал S5).

Зачем. S5 читается так: «спад специфичен для AI-экспонированных профессий» —
разработка ПО и поддержка клиентов вниз, уход на дому и складские работники вверх.
Вердикт «согласуется с H1» на этом держится. Но сравнение осмысленно только если
до появления ИИ эти профессии двигались параллельно. Если у них разные тренды
и ДО ноября 2022, то расхождение после — продолжение уже идущего процесса,
а не след ИИ, и сигнал не различает гипотезы.

Формально это допущение параллельных трендов. Работа не делает причинных оценок
и разность-разностей не строит, но S5 использует ту же логику неявно, поэтому
допущение надо проверить, а не обойти.

Данные позволяют: файлы Canaries начинаются с июня 2021, то есть до базы ноя-2022
есть 17 месяцев. Нормировка на ноя-2022 = 100 сама по себе прячет пре-период,
потому что все ряды в базе сходятся в одну точку по построению.

Использование:
    import control_pretrends as CP
    CP.report()
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CAN = ROOT / "data/raw/Stanford Canaries Dashboard"

OCCS = {
    "software_developers": "Software development",
    "customer_service": "Customer support",
    "home_health_aides": "Home health aides",
    "stock_clerks": "Stock clerks",
}
# Как их трактует S5: первые две — AI-экспонированные, вторые две — контроль.
EXPOSED = {"software_developers", "customer_service"}

JUNIOR = "Early Career 1 (22-25)"
BASE = pd.Timestamp("2022-11-01")       # база Canaries
PRE_START = pd.Timestamp("2021-06-01")  # начало доступной истории


def load(name: str) -> pd.DataFrame:
    f = CAN / f"canaries_{name}_results/canaries_{name}.csv"
    if not f.exists():
        raise SystemExit(f"нет {f}")
    d = pd.read_csv(f)
    d["observation_date"] = pd.to_datetime(d["observation_date"])
    return d.set_index("observation_date").sort_index()


def slope_per_year(s: pd.Series) -> float:
    """МНК-наклон в пунктах индекса за 12 месяцев."""
    s = s.dropna()
    x = np.arange(len(s))
    return float(np.polyfit(x, s.values, 1)[0] * 12)


def series(name: str, cohort: str = JUNIOR) -> pd.Series:
    return load(name)[cohort]


def report():
    print("=" * 76)
    print("ПРЕДТРЕНДЫ КОНТРОЛЬНЫХ ПРОФЕССИЙ (сигнал S5), когорта 22-25")
    print(f"пре-период {PRE_START.date()} .. {(BASE - pd.DateOffset(months=1)).date()}"
          f"  |  пост-период {BASE.date()} .. конец ряда")
    print("=" * 76)

    rows = []
    for name, label in OCCS.items():
        s = series(name)
        pre, post = s[s.index < BASE], s[s.index >= BASE]
        rows.append({
            "профессия": label,
            "в S5": "экспонир." if name in EXPOSED else "контроль",
            "пре, наклон п./год": slope_per_year(pre),
            "пост, наклон п./год": slope_per_year(post),
            "пре, размах п.": pre.max() - pre.min(),
            "уровень в базе": s.get(BASE, np.nan),
        })
    t = pd.DataFrame(rows).set_index("профессия")
    print(t.round(1).to_string())

    print("\n" + "-" * 76)
    print("Разность наклонов «экспонированные минус контроль», пункты за год:")
    exp = t[t["в S5"] == "экспонир."]
    ctl = t[t["в S5"] == "контроль"]
    d_pre = exp["пре, наклон п./год"].mean() - ctl["пре, наклон п./год"].mean()
    d_post = exp["пост, наклон п./год"].mean() - ctl["пост, наклон п./год"].mean()
    print(f"  до базы  : {d_pre:+.1f}")
    print(f"  после базы: {d_post:+.1f}")
    if abs(d_pre) > 1e-9:
        print(f"  доля пост-расхождения, уже присутствовавшая до базы: "
              f"{100 * d_pre / d_post:.0f}%" if abs(d_post) > 1e-9 else "")

    print("\n" + "-" * 76)
    print("Попарно против разработки ПО, наклоны п./год:")
    print(f"  {'профессия':22s} {'пре':>7s} {'разн.пре':>9s} {'пост':>7s} "
          f"{'перелом':>8s} {'разн.перелома':>14s}")
    sd_pre = slope_per_year(series("software_developers")[lambda x: x.index < BASE])
    sd_post = slope_per_year(series("software_developers")[lambda x: x.index >= BASE])
    sd_break = sd_post - sd_pre
    print(f"  {'Software development':22s} {sd_pre:+7.1f} {'—':>9s} {sd_post:+7.1f} "
          f"{sd_break:+8.1f} {'—':>14s}")
    for name, label in OCCS.items():
        if name == "software_developers":
            continue
        s = series(name)
        pre = slope_per_year(s[s.index < BASE])
        post = slope_per_year(s[s.index >= BASE])
        brk = post - pre
        print(f"  {label:22s} {pre:+7.1f} {pre - sd_pre:+9.1f} {post:+7.1f} "
              f"{brk:+8.1f} {sd_break - brk:+14.1f}")

    print("\n  «перелом» = наклон после базы минус наклон до неё. Это и есть величина,")
    print("  которую сравнение с контролем вправе интерпретировать: она не зависит")
    print("  от того, с какого уровня профессия входила в окно.")
    print("  Контроль пригоден, если «разн.пре» близка к нулю.")

    print("\n" + "=" * 76)
    print("ЧТЕНИЕ:")
    print("  1. Предтренд S5 НЕ объясняет: до базы экспонированные росли даже быстрее")
    print("     контроля (+1.6 п./год), после — медленнее на 9.6. Знак меняется,")
    print("     то есть пре-расхождение работает ПРОТИВ наблюдаемого разрыва.")
    print("  2. Но контроли неоднородны. Уход на дому в пре-периоде растёт втрое")
    print("     медленнее прочих (+3.6 против +7.6..+10.8): он не участвовал")
    print("     в восстановлении 2021-22 и живёт на своей демографии.")
    print("     Как контроль он не проходит проверку параллельности.")
    print("  3. Складские работники параллельны разработке почти идеально")
    print("     (разность наклонов до базы +0.7). Это единственный контроль,")
    print("     проходящий проверку, и на нём разрыв переломов меньше наивного.")
    print("=" * 76)
    return t


if __name__ == "__main__":
    report()
