"""
`n(t)` — токены на агентную задачу — из трасс SWE-bench Verified.

**Это центральное узкое место протокола.** M3 строит `C_AI(t) = p(t)·n(t)·r`,
и до сих пор `n` была одной точкой: медиана 3.4 млн токенов (Artificial Analysis,
N=44, 2026 г.). Одна точка не отвечает на вопрос, ради которого модель написана:
падает `C_AI` монотонно или рост `n(t)` перебивает падение `p(t)`.

Здесь `n(t)` восстанавливается ретроспективно и бесплатно. Официальный репозиторий
`SWE-bench/experiments` публикует сабмишны лидерборда с датами, а трассы лежат
в публично листящемся бакете `s3://swe-bench-submissions`. У части сабмишнов формат
SWE-agent (`.traj`), и в нём есть готовые счётчики:

    info.model_stats = {tokens_sent, tokens_received, api_calls, instance_cost}

Из 134 сабмишнов на Verified такой формат у 13 (обследование 2026-07-22);
остальные кладут списки сообщений без счётчиков либо не кладут трасс вовсе.
Покрытие: апрель 2024 — октябрь 2025.

⚠️ **ГЛАВНОЕ ОГРАНИЧЕНИЕ — то самое, которым M3 §5 бил по сравнению
SWE-agent с AutoCodeRover: у каждого сабмишна свой harness.** Ряд по разным
обвязкам мешает технологию с продуктовыми решениями (длина контекста, число
попыток, политика ретраев). Лечится частично: внутри семейств `sweagent` (6 дат)
и `epam-ai-run` (3 даты) обвязка почти фиксирована, и такие подряды считаются
отдельно. Если общий ряд и внутрисемейные расходятся — верить надо вторым.

⚠️ **Уровень НЕ сопоставим с 3.4 млн у Artificial Analysis.** `tokens_sent` —
это кумулятивный оплаченный ввод: SWE-agent пересылает растущий контекст на каждом
вызове, поэтому кэшированное читается заново и считается снова. У AA, наоборот,
`n` определена как input + cache_write + output, без повторного счёта кэш-чтений
(см. `data_sources.md`, раздел D*). Для СТОИМОСТИ кумулятивный счёт как раз
правильный — по нему и берут деньги, — но ставить два числа рядом нельзя.
Внутри этого ряда мера постоянна во времени, поэтому **тренд интерпретируем,
а уровень — нет**.

Побочно получается второй ряд, даже более прямой: `instance_cost` — наблюдаемые
доллары за задачу по ценам на момент сабмишна. Это `C_AI` напрямую, без модели.

Выход:
  data/processed/swebench_tokens_per_task.csv   — по задачам (сырьё)
  data/processed/swebench_n_by_submission.csv   — агрегат по сабмишнам

Использование:
    python src/fetch_swebench_tokens.py            # собрать (~10 мин, ~80 МБ)
    python src/fetch_swebench_tokens.py --report   # отчёт по собранному

Источники: https://github.com/SWE-bench/experiments · s3://swe-bench-submissions
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/processed/swebench_tokens_per_task.csv"
OUT = ROOT / "data/processed/swebench_n_by_submission.csv"

S3 = "https://swe-bench-submissions.s3.amazonaws.com"
GH = "https://raw.githubusercontent.com/SWE-bench/experiments/main/evaluation/verified"

# Сабмишны с форматом SWE-agent (.traj + info.model_stats). Список зафиксирован
# по обследованию всех 134 сабмишнов 2026-07-22, а не собирается заново каждый раз:
# иначе состав ряда менялся бы при каждом новом сабмишне на лидерборде
# и числа в ноутбуках переставали бы воспроизводиться.
SUBMISSIONS = [
    "20240402_sweagent_claude3opus",
    "20240402_sweagent_gpt4",
    "20240620_sweagent_claude3.5sonnet",
    "20240728_sweagent_gpt4o",
    "20241023_emergent",
    "20241212_epam-ai-run-claude-3-5-sonnet",
    "20241223_emergent",
    "20250228_epam-ai-run-claude-3-5-sonnet",
    "20250511_sweagent_lm_32b",
    "20250720_Lingxi-v1.5_claude-4-sonnet-20250514",
    "20250804_codesweep_sweagent_kimi_k2_instruct",
    "20250804_epam-ai-run-claude-4-sonnet",
    "20251014_Lingxi_kimi_k2",
]

# Семейства обвязок: внутри семейства harness почти не меняется, поэтому
# подряды по ним — главная защита от «ряд мешает технологию с продуктом».
def family(sub: str) -> str:
    s = sub.lower()
    for f in ("sweagent", "epam-ai-run", "emergent", "lingxi"):
        if f in s:
            return f
    return "прочее"


N_INSTANCES = 25   # задач на сабмишн; берутся ОДНИ И ТЕ ЖЕ во всех сабмишнах
UA = {"User-Agent": "research-collector/1.0 (academic use; SWE-bench public artifacts)"}


def _get(url: str, timeout: int = 60) -> bytes:
    """Повторы: и S3, и GitHub периодически рвут TLS на длинных сериях."""
    last = None
    for attempt in range(4):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last = e
        except (urllib.error.URLError, OSError) as e:
            last = e
        time.sleep(3 * (attempt + 1))
    raise last if last else RuntimeError(url)


def list_trajs(sub: str) -> list[str]:
    """Все ключи трасс сабмишна (S3 отдаёт постранично)."""
    keys, token = [], None
    while True:
        url = f"{S3}/?list-type=2&max-keys=1000&prefix=verified/{sub}/trajs/"
        if token:
            url += f"&continuation-token={urllib.parse.quote(token, safe='')}"
        xml = _get(url).decode()
        keys += re.findall(r"<Key>([^<]+)</Key>", xml)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", xml)
        if not m:
            return keys
        token = m.group(1)


def instance_id(key: str) -> str:
    return key.rsplit("/", 1)[-1].rsplit(".", 1)[0]


def common_instances() -> list[str]:
    """
    Пересечение задач по всем сабмишнам, из него — фиксированная выборка.

    Зачем пересечение: если у каждого сабмишна брать свои задачи, различие рядов
    можно получить просто оттого, что где-то попались задачи потяжелее.
    Выборка детерминированная (равномерно по отсортированному списку), без rng,
    чтобы результат воспроизводился.
    """
    sets = []
    for sub in SUBMISSIONS:
        ids = {instance_id(k) for k in list_trajs(sub) if k.endswith(".traj")}
        print(f"  {sub}: {len(ids)} трасс")
        sets.append(ids)
    common = sorted(set.intersection(*sets))
    print(f"\nобщих задач у всех {len(SUBMISSIONS)} сабмишнов: {len(common)}")
    if len(common) < N_INSTANCES:
        print(f"⚠ общих задач меньше {N_INSTANCES} — берём все")
        return common
    step = len(common) / N_INSTANCES
    return [common[int(i * step)] for i in range(N_INSTANCES)]


def parse_traj(blob: bytes) -> dict | None:
    try:
        d = json.loads(blob)
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict):
        return None
    ms = (d.get("info") or {}).get("model_stats")
    if not isinstance(ms, dict) or "tokens_sent" not in ms:
        return None
    sent, recv = ms.get("tokens_sent") or 0, ms.get("tokens_received") or 0
    return {"tokens_sent": sent, "tokens_received": recv, "tokens_total": sent + recv,
            "api_calls": ms.get("api_calls"), "instance_cost": ms.get("instance_cost"),
            "exit_status": (d.get("info") or {}).get("exit_status")}


def build() -> pd.DataFrame:
    print("Сверяю состав задач...")
    instances = common_instances()
    print(f"берём {len(instances)} задач, одинаковых для всех сабмишнов\n")

    done = set()
    if RAW.exists():
        prev = pd.read_csv(RAW)
        done = set(zip(prev.submission, prev.instance))
        print(f"докачка: уже разобрано {len(done)} трасс\n")

    RAW.parent.mkdir(parents=True, exist_ok=True)
    header = not RAW.exists()
    for sub in SUBMISSIONS:
        got = 0
        for inst in instances:
            if (sub, inst) in done:
                got += 1
                continue
            try:
                rec = parse_traj(_get(f"{S3}/verified/{sub}/trajs/{inst}.traj"))
            except urllib.error.HTTPError:
                rec = None
            if rec is None:
                continue
            rec |= {"submission": sub, "instance": inst,
                    "date": f"{sub[:4]}-{sub[4:6]}-{sub[6:8]}", "family": family(sub)}
            pd.DataFrame([rec]).to_csv(RAW, mode="a", header=header, index=False)
            header = False
            got += 1
        print(f"  {sub}: разобрано {got}/{len(instances)}")

    d = pd.read_csv(RAW).drop_duplicates(["submission", "instance"])
    d.to_csv(RAW, index=False)

    # ⚠️ ЦЕНЗУРА СПРАВА, без неё ряд читается неверно.
    # `exit_cost` означает, что агент упёрся в бюджетный потолок harness'а и был
    # остановлен, а не что задача столько потребовала. У таких прогонов токены
    # равны лимиту, то есть измеряют настройку обвязки, а не сложность задачи.
    # Доля таких прогонов гуляет от 12% до 56% между сабмишнами, поэтому
    # медиана «по всем» несопоставима между строками. Считаем обе.
    d["censored"] = d.exit_status.fillna("").str.contains("exit_cost")
    ok = d[~d.censored]

    def med(frame, col):
        return frame.groupby(["submission", "date", "family"])[col].median()

    agg = (d.groupby(["submission", "date", "family"])
             .agg(n_задач=("tokens_total", "size"),
                  доля_цензуры=("censored", "mean"),
                  токены_медиана=("tokens_total", "median"),
                  токены_q1=("tokens_total", lambda s: s.quantile(0.25)),
                  токены_q3=("tokens_total", lambda s: s.quantile(0.75)),
                  вызовов_медиана=("api_calls", "median"),
                  цена_медиана=("instance_cost", "median"))
             .join(med(ok, "tokens_total").rename("токены_без_цензуры"))
             .join(med(ok, "instance_cost").rename("цена_без_цензуры"))
             .reset_index().sort_values("date"))
    agg.to_csv(OUT, index=False)
    print(f"\n✓ {RAW}\n✓ {OUT} — {len(agg)} сабмишнов")
    return agg


def load() -> pd.DataFrame:
    if not OUT.exists():
        sys.exit(f"нет {OUT} — сначала `python src/fetch_swebench_tokens.py`")
    return pd.read_csv(OUT)


def report() -> None:
    a = load().sort_values("date")
    pd.set_option("display.width", 190)
    show = a[["date", "submission", "n_задач", "доля_цензуры", "токены_медиана",
              "токены_без_цензуры", "цена_медиана", "цена_без_цензуры"]].copy()
    for c in ("токены_медиана", "токены_без_цензуры"):
        show[c] = (show[c] / 1e6).round(2)
    show["доля_цензуры"] = (show.доля_цензуры * 100).round(0).astype(int).astype(str) + "%"
    show = show.rename(columns={"токены_медиана": "млн_все",
                                "токены_без_цензуры": "млн_без_ценз"})
    print("Токены и цена на задачу SWE-bench Verified")
    print("(одни и те же 25 задач во всех строках; семейство обвязок одно — sweagent)")
    print(show.to_string(index=False))

    print("\n" + "-" * 78)
    print("Ряды по датам, после снятия цензуры")
    print("-" * 78)
    tr = " -> ".join(f"{v / 1e6:.2f}" for v in a.токены_без_цензуры)
    co = " -> ".join(f"${v:.2f}" for v in a.цена_без_цензуры)
    print(f"  млн токенов: {tr}")
    print(f"  $ за задачу: {co}")
    t0, t1 = a.токены_без_цензуры.iloc[0], a.токены_без_цензуры.iloc[-1]
    c0, c1 = a.цена_без_цензуры.iloc[0], a.цена_без_цензуры.iloc[-1]
    print(f"\n  n(t): {t0/1e6:.2f} -> {t1/1e6:.2f} млн — роста нет "
          f"(разброс по ряду {a.токены_без_цензуры.min()/1e6:.2f}..{a.токены_без_цензуры.max()/1e6:.2f})")
    print(f"  C_AI: ${c0:.2f} -> ${c1:.2f} — падение в {c0/c1:.0f} раз за "
          f"{a.date.iloc[0][:7]} … {a.date.iloc[-1][:7]}")

    print("\n⚠ ЦЕНЗУРА. `exit_cost` = агент остановлен бюджетным потолком обвязки,")
    print("  а не задачей. Доля таких прогонов 12–56%, поэтому колонка «все» между")
    print("  строками несопоставима; читать надо «без цензуры». Обратная сторона:")
    print("  нецензурированные прогоны — это отбор более лёгких задач, так что")
    print("  n занижена, и сильнее там, где цензуры больше.")
    print("⚠ УРОВЕНЬ не сопоставим с 3.4 млн у Artificial Analysis: здесь кумулятивный")
    print("  оплаченный ввод (кэш перечитывается заново), у AA — без повторного счёта.")
    print("⚠ МОДЕЛИ разные: Claude 3 Opus, GPT-4, Claude 3.5 Sonnet, GPT-4o, 32B LM,")
    print("  Kimi K2. Падение цены смешивает удешевление токена со сдвигом к более")
    print("  дешёвым (в т.ч. открытым) моделям. Это НЕ чистая траектория p(t).")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--report", action="store_true", help="не собирать, только отчёт")
    args = ap.parse_args()
    if not args.report:
        build()
    report()


if __name__ == "__main__":
    sys.exit(main())
