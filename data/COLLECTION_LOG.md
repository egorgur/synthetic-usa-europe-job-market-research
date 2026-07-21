# Журнал сбора данных

Дата сбора: **2026-07-21**. Все файлы — в `data/raw/`. Формат хранения ссылок — `значение — дата — источник — ссылка` (см. `research_protocol.md`).
Обозначения источников: **★** первичный/официальный.

Ниже — что собрано автоматически моими инструментами (curl/API/выгрузки), и **честная граница**: где ручной или иной сбор даст лучший результат, чем мой парсинг.

---

## ✅ Собрано автоматически (машинный пул, один заход)

### A. Junior-занятость (ГЛАВНАЯ зависимая переменная) — Stanford Canaries [★]
*Скачано пользователем вручную с дашборда (выгрузка недоступна моим инструментам), помесячно, база `2022-11-01 = 100`. Каталог: `data/raw/Stanford Canaries Dashboard/`.*

Ключевые пакеты (каждый = index + YoY + annualized + data_dictionary.md):
- `canaries_software_developers_results/` — **Employment Index по возрастам для разработчиков ПО** (2021-06 → 2026-05). Ядро зависимой переменной.
- `canaries_age_by_exposure_results/` — возраст × квинтиль AI-exposure (300 строк) — прямой сигнал для RQ1.
- `canaries_by_age_results/`, `canaries_by_exposure_results/`, `canaries_composition_results/` — общие срезы.
- `canaries_customer_service_results/`, `canaries_home_health_aides_results/`, `canaries_stock_clerks_results/` — контрольные профессии.
- `canaries_anthropic_usage_*` — паттерны использования (augmentation/automation ratio) по возрасту.
- 2 PNG-графика (annualized rate; YoY as of May 2026).

> 📌 Свежий факт из данных (vintage 2026-06-18): у разработчиков индекс **Early Career 1 (22-25) = 78.8** на май-2026, тогда как Developing (31-34)=109.9, Mid-Career 2 (41-49)=120.4, Senior (50+)=108.8. Спад **сконцентрирован в junior**, старшие группы выше базы — согласуется со структурной рамкой (H1) из `CLAUDE.md`.

Дашборд: https://digitaleconomy.stanford.edu/project/indicators/canaries-dashboard/

**Эмпирический якорь (PDF, для цитирования):** `data/raw/pdf/Brynjolfsson, Chandar, Chen (2025) «Canaries in the Coal Mine?».pdf` — эффект −16% для 22–25 в AI-exposed. Скачан пользователем.

### C. Макро-контроли (H2) — FRED CSV [★]
| Файл | Ряд | Период | Частота | Ссылка |
|------|-----|--------|---------|--------|
| `fred_fedfunds.csv` | Federal Funds Effective Rate (FEDFUNDS) | 1954-07 → посл. | месяц | https://fred.stlouisfed.org/series/FEDFUNDS |
| `fred_indeed_softdev_us.csv` | Software Development Job Postings on Indeed, US (IHLIDXUSTPSOFTDEVE) | 2020-02-01 → посл. | дневная | https://fred.stlouisfed.org/series/IHLIDXUSTPSOFTDEVE |

Скачано напрямую через `fredgraph.csv?id=…` — ключ API не нужен, ряды готовы к пайплайну.

### B. Вакансии (зависимая переменная, прокси №2) — Indeed Hiring Lab GitHub [★]
Репозиторий `hiring-lab/job_postings_tracker` (ветка `master`). Дневной индекс вакансий (база = февр. 2020 = 100), разрез `new postings` / `total postings`. Диапазон **2020-02-01 → 2026-07-10**.

**US:**
- `indeed_US_job_postings_by_sector_US.csv` — 41 сектор, включая **Software Development** (+ Data & Analytics, IT Systems, IT Infrastructure). Ядро прокси вакансий.
- `indeed_US_aggregate_job_postings_US.csv` — совокупный индекс (макро-контекст).

**EU / GB (закрывает раздел E частично):**
- `indeed_DE_job_postings_by_sector_DE.csv`, `indeed_FR_..._FR.csv`, `indeed_GB_..._GB.csv` — секторные ряды с Software Development (Германия, Франция, Британия).
- Агрегаты: `indeed_EA_aggregate.csv` (**вся евро-зона**), + DE, FR, ES, IT, NL, IE, GB.

Источник: https://github.com/hiring-lab/job_postings_tracker

> ⚠️ Важно: у публичного трекера Indeed **нет разбивки по seniority/возрасту**. Это только секторный индекс. «Джуниор»-срез (age × AI-exposure) сюда не входит — см. Stanford Canaries ниже.

**`indeed_ai_postings_tracker.csv`** [★] — доля вакансий, упоминающих ИИ/GenAI. Дневная, **2019-01 → 2026-05**, 9 стран (US, DE, FR, GB, IE, IT, NL, CA, AU). Скачано 2026-07-21.
Источник: https://github.com/hiring-lab/ai-tracker

> 📌 US: доля выросла с **2.78% (май-2025) до 5.62% (май-2026)** — **удвоение ровно за тот год, когда отскакивали вакансии на разработку**. Независимо подтверждает «AI-fluent» половину тезиса Hiring Lab.
>
> ⚠️ Ограничение: показатель **общеэкономический**, разреза по секторам нет. Это не «доля AI-вакансий в разработке ПО», и подменять одно другим нельзя.

#### Проверка утверждений Hiring Lab (июль 2026) по нашим данным

Статья «AI and Job Postings: From Destruction to Creation?» — источник тезиса «71% прироста — senior». Проверяемые сопутствующие утверждения сверены с нашей копией ряда Indeed (май-2026, база фев-2020 = 100):

| Утверждение статьи | Наш расчёт | Итог |
|---|---|---|
| Разработка ПО на 27.5% ниже допандемийного | 74.2 → на **25.8%** ниже | сходится, расхождение 1.7 п.п. (сезонная корректировка) |
| Все вакансии ≈ уровень фев-2020 | **101.9** | сходится |
| Отскок разработки за год | +18.3% (62.7 → 74.2, май'25→май'26) | сходится |

Вывод: окружающие цифры источника воспроизводятся на наших данных. Сам разрез 71%/senior — **не воспроизводится**, см. ниже.

### D. Экономика инференса (H4 / модель M3) — Epoch AI [★]
- `epoch_aa_data_with_math5.csv` — цена `USD per 1M Tokens` по моделям + дата релиза + бенчмарки (MMLU/GPQA/HumanEval/MATH). Материал для тренда «цена за токен `p(t)`, ~10x/год».
- `epoch_epoch_ai_price_data_not_in_aa_with_benchmarks.csv` — доп. точки цены с бенчмарками.
- `epoch_epoch_ai_eval_data.csv` — **токены на задачу** (`input/output/total_tokens`) по Model × Task. ⚠️ Задачи = GPQA Diamond, MATH level 5, OTIS Mock AIME — это **reasoning-бенчмарки, НЕ агентные coding-задачи**. Полезно как ориентир порядка величины, но это **не тот `n`, что нужен M3** (см. честную границу ниже).
Источник кода/данных: https://github.com/epoch-research/llm-benchmark-efficiency · https://epoch.ai/data-insights/llm-inference-price-trends

### E. Возможности ИИ (тайминг H1/H4) — Epoch Benchmarking Hub [★]
- `epoch_benchmark_data.zip` → распакован в `epoch_benchmark_data/` (73 CSV, обновление бандла 2026-07-21).
- `epoch_benchmark_data/swe_bench_verified.csv` — **SWE-bench Verified**: 49 моделей, `mean_score` + stderr + дата релиза + организация + страна + training compute. Готовый ряд «способность решать реальные задачи по коду во времени».
- `epoch_benchmark_data/epoch_capabilities_index.csv` — сводный индекс способностей (ECI) по моделям/датам.
- Смежные агентные/coding-бенчмарки в бандле: `aider_polyglot`, `apex_agents`, `cursorbench`, `terminalbench`, `the_agent_company`, `deepswe`, `frontierswe`, `frontiercode`, `scicode`.
Источник: https://epoch.ai/benchmarks/swe-bench-verified · бандл: https://epoch.ai/data/benchmark_data.zip

---

## 🚧 Честная граница: оставлено на ручной / иной сбор (мой парсинг хуже)

### A. Junior-занятость — ✅ ЗАКРЫТО пользователем вручную
- ~~Stanford Canaries Dashboard~~ — **собрано** (пользователь снял выгрузку с дашборда); см. раздел A в «Собрано». JS-дашборд моими инструментами не парсился — сбор человеком оказался правильным путём.
- ~~Brynjolfsson, Chandar, Chen (2025)~~ — **PDF получен** пользователем, лежит в `data/raw/pdf/`.
- ~~CPS-контрлитература (Eckhardt & Goldschlag 2025; Dominski & Lee 2025)~~ — **✅ собрано** пользователем (оба PDF в `data/raw/pdf/`):
  - **Eckhardt & Goldschlag (2025)** — "AI and Jobs: The Final Word (Until the Next One)" — лагерь H3 (эффект мал), анализ CPS с 5 мерами AI-exposure.
  - **Dominski & Lee (2025)** — "Advancing AI Capabilities and Evolving Labor Outcomes" — лагерь H1 (структурный), анализ CPS с пятиуровневой шкалой AI-capability, динамическая Occupational AI Exposure Score; находит эффект на employment/unemployment/hours особенно для молодых, старых, college-educated.

### D* Экономика инференса (M3): `n` = токены на агентную задачу — ✅ БЛОКЕР ЗАКРЫТ
**`artificial_analysis_coding_agents.csv`** [★] — спарсено 2026-07-21 через браузерную автоматизацию (Claude in Chrome) из RSC-payload страницы; данные структурные, не сняты с картинок.

**44 агент-варианта**, колонки: `index_score`, `cost_usd_per_task`, `wall_time_sec`, `steps`, `input_tokens`, `cache_tokens`, `cache_write_tokens`, `output_tokens`, `cache_hit_rate`, `total_tokens`.

Бенчмарк-база индекса: DeepSWE (113 задач) + Terminal-Bench v2 (84) + SWE-Atlas-QnA (124), average pass@1 по 3 прогонам. Индекс v1.2.

> 📌 **Диапазон `n` (total_tokens на задачу), N=44:**
> min **1.1M** · Q1 **4.0M** · медиана **6.5M** · Q3 **10.1M** · max **25.9M** (среднее 7.8M)
>
> Это **втрое-вшестеро выше** ориентира из `data_sources.md` (~1–3.5M) — важная поправка для M3.
>
> **Стоимость за задачу** (N=40): медиана **$1.79**, диапазон **$0.04 – $11.72**.
>
> ⚠️ **Ключевое для M3:** `cache_hit_rate` в среднем **~0.90** — то есть `p(t)` нельзя брать как цену за токен «в лоб»: ~90% входных токенов billed по cached-ставке. Эффективная цена за задачу зависит от кэша не меньше, чем от прайс-листа. Это самостоятельный аргумент в мост H4.

Источник: https://artificialanalysis.ai/agents/coding-agents

**Дополнительно — первичные прогоны агентов (для retry-политики и исторического сравнения):**

**SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering** [★, arXiv 2312.XXXXX]
- На SWE-bench full (2,294 задач): решает 12.47% (286) при GPT-4 Turbo
- На SWE-bench Lite (300 задач): 18% (54)
- Успешный запуск: **$1.21 USD (медиан; 12 шагов)**
- Неудачный запуск: **$2.52 USD (медиан; 21 шаг)**
- Per-instance бюджет: $4 (автоматическая сабмиссия при перевышении)
- Retry: неявный (шаги внутри агента, обычно до кончилась бюджета)

**AutoCodeRover: Autonomous Program Improvement** [★, arXiv 2404.XXXXX]
- На GitHub issues (57 задач): ~4 минуты на задачу
- Средняя стоимость: **$0.43 USD**
- Retry limit: **3 попытки**
- Сравнение: человек 2.68 дня против $0.43 и 4 мин агента

> 📍 **Диапазон `n` (токены на агентную task):** конвертировать $ → токены через цены Epoch (USD/1M). E.g., при $0.03/1M токенов ($0.43 / $0.03 * 1M ≈ 14M токенов). Но логи агентов не дают явных token counts — рекомендация: запустить сами на демо-задачах с логированием, или достать полные логи из arXiv-сабмишнов (см. репозитории GitHub agentic-ai, openhands).

Источники кода/данных: 
- SWE-agent: https://github.com/princeton-nlp/SWE-agent · PDF: `data/raw/pdf/SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering.pdf`
- AutoCodeRover: https://github.com/nus-apr/auto-code-rover · PDF: `data/raw/pdf/AutoCodeRover: Autonomous Program Improvement.pdf`

### B* Разрез вакансий по seniority — ❌ ПУБЛИЧНО НЕДОСТУПЕН (поиск исчерпан 2026-07-21)

Нужен для центрального тезиса статьи «разворот идёт, но обходит джунов». **Закрыть не удалось.** Проверено:

| Источник | Что есть | Seniority? |
|---|---|---|
| Indeed Hiring Lab GitHub (6 репозиториев) | job_postings, ai-tracker, wage-tracker, remote-tracker, pay-transparency | ❌ нет ни в одном |
| Revelio Public Labor Statistics (RPLS) | вакансии, найм, увольнения — по occupation (SOC-2), sector (NAICS-2), state | ❌ разреза по seniority нет |
| Статья Hiring Lab (июль 2026) | 13 графиков | ❌ статические картинки, данные не извлекаются |
| Revelio COSMOS, Lightcast | разметка по seniority есть | ❌ коммерческие, не открытые |

**Причина:** разрез 71%/senior построен на внутренних данных Indeed уровня отдельной вакансии. Публично публикуется только агрегированный секторный индекс.

**Как обходим в статье:**
1. Цифру 71% цитировать как **вторичный источник [☆]**, не выдавая за собственный расчёт.
2. Опереться на то, что окружающие числа источника **воспроизводятся** на наших данных (таблица выше) — это повышает доверие к источнику, но не заменяет проверку самого разреза.
3. Собственное свидетельство в пользу тезиса — **косвенное**: расхождение двух прокси из M2 (вакансии отскакивают, занятость 22–25 продолжает падать). Прямого разреза по seniority у нас нет, и формулировки должны это отражать.
4. «AI-fluent» половину тезиса подтверждаем напрямую через `indeed_ai_postings_tracker.csv` (удвоение доли ИИ-вакансий за тот же год).

> ⚠️ Формулировка в статье не должна звучать как «мы показали, что отскок обходит джунов». Корректно: «отскок вакансий сопровождается продолжающимся падением занятости младшей когорты; по данным Indeed Hiring Lab, 71% прироста приходится на senior-роли — проверить этот разрез на открытых данных невозможно».

### C. Капитал / увольнения (вторичные, контекст)
- **VC-финансирование** — ⚠️ ЧАСТИЧНО СОБРАНО, см. блок «C*» ниже.
- **layoffs.fyi** — агрегатор, только как контекст; ручная выписка. Не собрано.

### C* VC-финансирование (H2) — ⚠️ ЧАСТИЧНО: 9 из 14 кварталов
**`vc_funding_quarterly_crunchbase.csv`** [☆ вторичный] — Северная Америка, 2023-Q1 → 2026-Q2, собрано 2026-07-21 через браузер.

**Источник выбран не PitchBook, а Crunchbase News.** У Crunchbase News есть структурированный индекс «VC Funding Reports» (`news.crunchbase.com/venture/`) — 27 отчётов, Q1 2023 → Q2 2026, по Global / North America / Europe, единая методология, без пейвола. Это полнее и однороднее рваных пресс-релизов PitchBook-NVCA.

**Заполнено 9 кварталов, 5 пропусков** (`2024-Q2, 2024-Q4, 2025-Q1, 2025-Q2` + итог за `2023-Q1`). Отчёты за эти кварталы существуют, но квартальный итог зашит в прозу вперемешку с H1-суммами и постадийными цифрами; надёжно не извлекается автоматом. **Пропуски оставлены как пустые, не интерполированы.**

**Ограничения (в статью обязательно):**
- Ряд разреженный — 9/14 кварталов; не суммировать в годовые итоги, не считать YoY через пропуск.
- Каждая точка из отчёта своего квартала → **разные vintage**. Crunchbase отдельно предупреждает, что seed доезжает с лагом недели-месяцы, то есть свежие кварталы систематически занижены.
- Deal count недоступен: лежит в Infogram-графиках (кросс-доменные iframes), в тексте его нет.

> 🚩 **Ключевая методологическая находка — совокупный объём VC НЕПРИГОДЕН как индикатор H2.**
> - 43% всех венчурных денег мира в H1 2026 — OpenAI и Anthropic вдвоём ($217 млрд). ~80% инвестиций Q2 2026 в NA — в ИИ.
> - Crunchbase прямым текстом: рекордные объёмы — следствие **гигантских раундов, а не роста числа сделок**; deal count заметно ниже прежних максимумов.
> - **Seed падает, пока итог растёт:** Q2 2026 seed = $4.9 млрд, −15% к кварталу, −27% к году.
>
> Значит «VC восстановился» ≠ «капитал доступен компаниям, нанимающим джунов». Общий объём измеряет концентрацию капитала в нескольких ИИ-лабораториях. **Индикатором H2 должен быть seed/early deal count, а не совокупный объём** — иначе H2 получит ложное подтверждение разворота цикла.

Источник: https://news.crunchbase.com/venture/

### A. Stack Overflow Developer Survey 2025 — ✅ ЗАКРЫТО (полный микро-датасет)
**`so_survey_2025_results.csv`** [★] — 135 МБ, **49,191 респондент × 172 колонки**, скачано 2026-07-21.

Оказалось, что датасет лежит обычным CSV в публичном репозитории StackExchange, а не ZIP за JS-кнопкой (ссылка «Data (CSV)» на архивной странице): `https://github.com/StackExchange/Survey/raw/refs/heads/main/packages/archive/2025/results.csv`

Релевантные колонки: `Age`, `WorkExp`, `YearsCode`, `DevType`, `Country`, `OrgSize`, `AISelect` (adoption), `AISent`, `AIAgents`, `AIAgent_*` (блок агентных инструментов).

**Готовый срез:** `data/processed/so2025_ai_adoption_by_seniority.csv`

> 📌 **Adoption ИИ по стажу (N=31,122 с непустым AISelect):**
> | Стаж | Пользуются ИИ | Ежедневно |
> |---|---|---|
> | 0–2 года | **83.0%** | **52.7%** |
> | 3–5 | 83.1% | 52.3% |
> | 6–10 | 81.9% | 50.8% |
> | 11–20 | 79.2% | 47.8% |
> | 20+ | **71.3%** | **39.7%** |
>
> Градиент монотонный: **чем младше, тем выше adoption** (+11.7 п.п. между крайними группами; ежедневное использование +13 п.п.).
>
> ⚠️ **Осторожно с интерпретацией.** Это НЕ доказывает вытеснение. Более высокое использование ИИ джунами совместимо и с H1 (их задачи автоматизируемы), и с комплементарностью (ИИ усиливает джунов). Ряд — самоотчёт, выборка SO не репрезентативна. Использовать как контекст adoption, не как сигнал механизма.
>
> По возрасту градиент тот же, но с изломом: 18–24 = 80.0%, пик 25–34 = 81.8%, далее спад до 50.1% у 65+.

### Литература для Zotero (PDF/текст, не данные)
Stanford ×3 заметки, Humlum & Vestergaard (NBER w33777), a16z «LLMflation», Gartner (2026-03-25) — цитирование, не пул рядов.

---

## Следующие шаги (предложение)
1. Написать `src/load_series.py`: собрать FRED + Indeed(US Software Dev) + Epoch(SWE-bench, price) в единый датафрейм `значение / дата / источник` (костяк M2).
2. Ручной сбор точек Canaries Dashboard и Coding Agents (значения для `n`) — требует человека/отдельного инструмента.
3. Литература → Zotero параллельно.
