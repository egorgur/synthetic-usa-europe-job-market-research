"""
«Ask HN: Who is hiring?» — единственный доступный лонгитюдный разрез вакансий
по seniority.

Зачем. Раздел B* журнала сбора помечен как ❌ ПУБЛИЧНО НЕДОСТУПЕН: ни Indeed,
ни Revelio не отдают разбивку вакансий на junior/senior во времени, а тезис
Indeed Hiring Lab «71% прироста — senior-роли» проверить нечем. Это не значит,
что такого ряда нет вообще: ежемесячные треды «Who is hiring?» идут с 2011 года,
их полный текст доступен через Algolia API, и seniority в них различима по тексту.

Что считается. Для каждого месячного треда — доля комментариев (= объявлений),
в которых встречается junior-лексика, и доля с senior-лексикой. Счётчики берутся
из `nbHits` поискового запроса внутри треда, то есть без выкачивания 50+ тыс.
комментариев: 4 запроса на тред вместо тысячи.

⚠️ **Ограничения, обязательные в статью.**
1. **Выборка смещена в стартапы и аудиторию HN.** Это не рынок труда.
   Смещение, однако, примерно **постоянно во времени**, поэтому динамика доли
   интерпретируема, а уровень — нет.
2. **Полнотекстовый поиск, а не разметка.** Объявление «no junior roles at this time»
   попадёт в junior-счётчик. Величина доли из-за этого завышена; направление
   изменения страдает меньше, если частота таких формулировок стабильна —
   а этого мы не знаем.
3. **Комментарии ≠ объявления.** В тредах есть обсуждения и ответы, хотя правила
   HN их не поощряют.
4. **Тред «Who is hiring right now?» (март 2020)** — разовый ковидный, не часть
   месячной серии; отфильтровывается по шаблону заголовка.
5. **Дублирование.** Одна компания может публиковаться каждый месяц; ряд меряет
   поток объявлений, а не число уникальных вакансий.

Выход: `data/processed/hn_hiring_seniority.csv` (агрегат, хранится в git).

Использование:
    python src/fetch_hn_hiring.py            # собрать (~5 мин, ~700 запросов)
    python src/fetch_hn_hiring.py --report   # отчёт по готовому агрегату

Источник: https://hn.algolia.com/api
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/processed/hn_hiring_seniority.csv"
CACHE = ROOT / "data/raw/hn_hiring_counts_cache.csv"   # сырые счётчики, для докачки

API = "https://hn.algolia.com/api/v1/search"
UA = {"User-Agent": "research-collector/1.0 (academic use; HN public API)"}

# Только регулярная месячная серия: «Ask HN: Who is hiring? (Month YYYY)».
TITLE_RE = re.compile(r"(?i)^ask hn:\s*who is hiring\?\s*\((\w+)\s+(\d{4})\)")

# Лексика. Наборы намеренно узкие: чем шире, тем больше ложных срабатываний
# на обсуждениях, а не на самих объявлениях.
QUERIES = {
    "junior": "junior",
    "entry": "entry level",
    "newgrad": "new grad",
    "senior": "senior",
}

PAUSE = 0.05   # вежливость к публичному API (915 запросов на полный прогон)


def _get(params: dict) -> dict:
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=UA)
    # Algolia периодически рвёт TLS на длинной серии запросов
    # (`SSL: UNEXPECTED_EOF_WHILE_READING`) — ровно как сервер LEHD в src/fetch_qwi.py.
    # Обрыв транзиентный, лечится повтором с растущей паузой.
    attempts = 5
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == attempts - 1:
                raise
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("недостижимо")


def list_threads() -> pd.DataFrame:
    """Все месячные треды. Автор whoishiring — бот, публикующий серию."""
    rows, page = [], 0
    while True:
        d = _get({"tags": "story,author_whoishiring", "hitsPerPage": 100, "page": page})
        for h in d["hits"]:
            m = TITLE_RE.match(h.get("title") or "")
            if not m:
                continue
            rows.append({"story_id": h["objectID"], "date": h["created_at"][:7],
                         "title": h["title"], "num_comments": h.get("num_comments") or 0})
        page += 1
        if page >= d["nbPages"]:
            break
        time.sleep(PAUSE)
    d = pd.DataFrame(rows).drop_duplicates("story_id").sort_values("date")
    print(f"  тредов найдено: {len(d)}  ({d.date.min()} → {d.date.max()})")
    return d


def count_in(story_id: str, query: str) -> int:
    """Сколько комментариев треда матчатся запросом. hitsPerPage=0 — только счётчик."""
    d = _get({"tags": f"comment,story_{story_id}", "query": query, "hitsPerPage": 0})
    return d["nbHits"]


def build() -> pd.DataFrame:
    """
    Сбор с ДОКАЧКОЙ: сырые счётчики пишутся построчно в CACHE, и повторный запуск
    пропускает уже собранные треды. Первый прогон был убит по таймауту на ~900
    запросах, и без кеша вся работа пропала — отсюда такая конструкция.
    """
    threads = list_threads()
    done = {}
    if CACHE.exists():
        prev = pd.read_csv(CACHE, dtype={"story_id": str})
        done = {r.story_id: r for r in prev.itertuples()}
        print(f"  докачка: {len(done)} тредов уже собрано")

    fresh = [t for _, t in threads.iterrows() if t.story_id not in done]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    header = not CACHE.exists()
    for k, t in enumerate(fresh, 1):
        r = {"date": t.date, "story_id": t.story_id,
             "n_comments": count_in(t.story_id, "")}
        for name, q in QUERIES.items():
            r[f"n_{name}"] = count_in(t.story_id, q)
            time.sleep(PAUSE)
        pd.DataFrame([r]).to_csv(CACHE, mode="a", header=header, index=False)
        header = False
        print(f"  [{k:3d}/{len(fresh)}] {t.date}: {r['n_comments']:>5} объявлений, "
              f"junior {r['n_junior']:>4}, senior {r['n_senior']:>4}", flush=True)

    d = pd.read_csv(CACHE, dtype={"story_id": str}).drop_duplicates("story_id")
    d["n_junior_any"] = d[["n_junior", "n_entry", "n_newgrad"]].max(axis=1)
    for c in ("junior", "entry", "newgrad", "senior", "junior_any"):
        d[f"pct_{c}"] = (d[f"n_{c}"] / d["n_comments"] * 100).round(2)
    d = d.sort_values("date")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT, index=False)
    print(f"\n✓ {OUT} — {len(d)} тредов ({d.date.min()} → {d.date.max()})")
    return d


def load() -> pd.DataFrame:
    if not OUT.exists():
        sys.exit(f"нет {OUT} — сначала `python src/fetch_hn_hiring.py`")
    d = pd.read_csv(OUT)
    d["ts"] = pd.PeriodIndex(d.date, freq="M")
    return d.sort_values("ts")


def report() -> None:
    d = load().set_index("ts")
    ann = d.groupby(d.index.year).agg(
        объявлений=("n_comments", "sum"),
        junior_pct=("pct_junior", "mean"),
        entry_pct=("pct_entry", "mean"),
        senior_pct=("pct_senior", "mean"))
    ann["junior/senior"] = (ann.junior_pct / ann.senior_pct).round(3)
    print("Годовые средние по тредам «Who is hiring?»:")
    print(ann.round(2).to_string())

    pre = ann.loc[2017:2019]
    cur = ann.loc[2023:]
    print(f"\nдо-ковидная база 2017-2019:  junior {pre.junior_pct.mean():.2f}%, "
          f"senior {pre.senior_pct.mean():.2f}%, отношение {pre['junior/senior'].mean():.3f}")
    print(f"2023 и позже:                junior {cur.junior_pct.mean():.2f}%, "
          f"senior {cur.senior_pct.mean():.2f}%, отношение {cur['junior/senior'].mean():.3f}")
    print("\n⚠ Полнотекстовый поиск: «no junior roles» тоже попадёт в junior-счётчик.")
    print("  Уровень доли из-за этого завышен; читать следует ДИНАМИКУ, не уровень.")
    print("⚠ Аудитория HN смещена в стартапы. Смещение примерно постоянно во времени.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--report", action="store_true", help="не пересобирать, только отчёт")
    args = ap.parse_args()
    if not args.report:
        build()
    report()


if __name__ == "__main__":
    sys.exit(main())
