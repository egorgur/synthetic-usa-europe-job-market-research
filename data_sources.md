# Источники данных (выверено, июль 2026)

Компаньон к `research_protocol.md`. По каждому источнику: какую переменную кормит, формат, метод сбора, надёжность. Формат хранения — как в протоколе: `значение — дата — источник — ссылка`.

Обозначения: **[API/CSV]** тянется программно · **[СКАЧАТЬ]** готовый датасет · **[РУЧНОЙ]** парсинг/выписывание значений · **[PDF/ТЕКСT]** первоисточник для цитирования, не для данных. **★** первичный/официальный · **☆** вторичный/блог — только как указатель, проверять по первоисточнику.

---

## A. Занятость и найм джунов (зависимая переменная)

**★ Stanford Canaries Dashboard** — относительная занятость по возрасту × AI-exposure, обновляется регулярно. Основной источник свежих точек. **[РУЧНОЙ]** (значения с дашборда; проверить, есть ли выгрузка).
https://digitaleconomy.stanford.edu/project/indicators/canaries-dashboard/

**★ Brynjolfsson, Chandar, Chen (2025), «Canaries in the Coal Mine?»** — эмпирический якорь (−16% для 22–25 в AI-exposed). **[PDF]**
https://digitaleconomy.stanford.edu/app/uploads/2025/11/CanariesintheCoalMine_Nov25.pdf

**★ Заметка «Canaries, Interest Rates, and Timing» (февр. 2026)** — прямо по RQ1: ставки vs AI-exposure. **[ТЕКСТ]**
https://digitaleconomy.stanford.edu/news/canaries-interest-rates-and-timinga-more-on-recent-drivers-of-employment-changes-for-young-workers

**★ Stanford, «AI and Labor Markets: What We Know and Don't Know»** — обзор с ссылками на контр-литературу по CPS (Eckhardt & Goldschlag; Dominski & Lee — отсюда идти к первоисточникам). **[ТЕКСТ]**
https://digitaleconomy.stanford.edu/news/ai-and-labor-markets-what-we-know-and-dont-know

**★ Stack Overflow Developer Survey 2025** — adoption ИИ (84%), есть разрез Early/Mid/Experienced Career; публикуется полный анонимизированный датасет под data-лицензией. **[СКАЧАТЬ]** + **[РУЧНОЙ]** для готовых срезов.
https://survey.stackoverflow.co/2025/ · раздел AI: https://survey.stackoverflow.co/2025/ai/

---

## B. Вакансии (второй прокси зависимой переменной)

**★ Indeed Hiring Lab — Job Postings Tracker (GitHub)** — сырые дневные данные по секторам, включая software development, обновляются еженедельно. Главный источник вакансий, есть международные ряды (частично закрывает EU). **[API/CSV]**
https://github.com/hiring-lab/job_postings_tracker

**★ FRED: Software Development Job Postings on Indeed (US)** — тот же ряд Indeed, но в FRED — тянется единым пайплайном с макро-контролями. **[API/CSV]**
https://fred.stlouisfed.org/series/IHLIDXUSTPSOFTDEVE

**★ Indeed Hiring Lab, «AI and Job Postings: From Destruction to Creation?» (8 июля 2026)** — КЛЮЧЕВОЙ анализ: отскок вакансий на разработчиков, 71% прироста — senior, совпадение с запуском агентных инструментов. Читать до старта. **[ТЕКСТ]**
https://www.hiringlab.org/2026/07/08/ai-and-job-postings-from-destruction-to-creation/

---

## C. Макро / циклические контроли (для H2)

**★ FRED: Federal Funds Effective Rate (FEDFUNDS)** — ставка ФРС, месячная, с 1954. **[API/CSV]**
https://fred.stlouisfed.org/series/FEDFUNDS

**★ FRED (главная) — евро-зона** — здесь же лежат Euro Short-Term Rate (€STR) и данные Eurostat; найти нужные серии через поиск FRED (ставка ЕЦБ, занятость евро-зоны). **[API/CSV]**
https://fred.stlouisfed.org/

**☆ VC-финансирование tech** — стандарт PitchBook-NVCA Venture Monitor (частично за пейволом; брать агрегированные квартальные цифры из публичных релизов). **[РУЧНОЙ]** — искать «PitchBook NVCA Venture Monitor» + квартал.

**☆ Увольнения в tech** — трекер layoffs.fyi (агрегатор, не официальная статистика — использовать как контекст, не как строгий ряд). **[РУЧНОЙ]** — искать «layoffs.fyi».

---

## D. Экономика инференса (для H4 / модели M3)

**★ Epoch AI — LLM inference price trends** — цена за единицу качества, ~10x/год. **[РУЧНОЙ/CSV]** (у Epoch есть выгрузки данных).
https://epoch.ai/data-insights/llm-inference-price-trends

**★ Artificial Analysis — Coding Agents leaderboard** — средняя pay-per-token стоимость за задачу по агентам; лучший непрерывный источник для `цены за задачу`. **[РУЧНОЙ]**
https://artificialanalysis.ai/agents/coding-agents

**★ a16z, «Welcome to LLMflation»** — первоисточник тезиса о 10x/год. **[ТЕКСТ]**
https://a16z.com/llmflation-llm-inference-cost/

**★ Gartner (25 марта 2026)** — прогноз: совокупные затраты на инференс растут, т.к. потребление токенов обгоняет падение цены. Опора для механизма M3. **[ТЕКСТ]**
https://www.gartner.com/en/newsroom/press-releases/2026-03-25-gartner-predicts-that-by-2030-performing-inference-on-an-llm-with-1-trillion-parameters-will-cost-genai-providers-over-90-percent-less-than-in-2025

**☆ Token-usage ориентиры** — агентные задачи SWE-bench-типа: ~1–3,5 млн токенов на задачу с ретраями (для параметра `n` в модели; проверять по первичным прогонам). **[РУЧНОЙ]** — плюс per-instance $-оценки из статей по агентам (SWE-agent, AutoCodeRover, e-Otter++ и др. на arXiv).

> ✅ **Ориентир подтверждён данными** (Artificial Analysis, N=44): медиана `n` = **3,4 млн**
> токенов на задачу. Считать надо `input + cache_write + output`; колонка `total_tokens`
> в выгрузке включает кэшированный ввод повторно и завышает `n` примерно вдвое.
> Разбор — в `data/COLLECTION_LOG.md`, раздел D*, и в `notebooks/m3_crossover.ipynb`, разд. 1.

> ✅ **ВРЕМЕННО́Й РЯД `n(t)` СОБРАН** (2026-07-22), а не одна точка. Источник —
> трассы сабмишнов SWE-bench: `github.com/SWE-bench/experiments` даёт даты,
> `s3://swe-bench-submissions` (листится публично) — трассы, у формата SWE-agent
> внутри `info.model_stats` со счётчиками токенов и стоимости.
> 6 сабмишнов одного семейства обвязок, апр-2024 → авг-2025, по 25 общих задач.
> **`n(t)` не растёт** (0.11–0.21 млн), **цена задачи падает в 22 раза** ($2.03 → $0.09).
> Обязательно снимать цензуру по `exit_status = exit_cost` (12–56% прогонов —
> упёрлись в бюджетный потолок обвязки, токены равны лимиту, а не потребности задачи).
> Уровень с 3.4 млн выше **не сопоставим**: там ввод без повторного счёта кэш-чтений,
> здесь кумулятивный оплаченный ввод. Сбор — `src/fetch_swebench_tokens.py`,
> разбор — `COLLECTION_LOG.md`, раздел D**, и `m3_crossover.ipynb`, разд. 5б.

---

## E. Возможности ИИ (для тайминга H1/H4)

**★ Epoch AI — SWE-bench Verified** — единый, методологически прозрачный временной ряд способности решать реальные задачи по коду (лучше разрозненных лидербордов). **[РУЧНОЙ/CSV]**
https://epoch.ai/benchmarks/swe-bench-verified

---

## Контр-литература (лагерь H3 «эффект мал») — для литобзора

**★ Humlum & Vestergaard, NBER WP w33777** — датские адм. данные, precise null effects (<2% через 2 года), включая early-career. Ранняя версия: «Large Language Models, Small Labor Market Effects» (апр. 2025); ревизия: «Still Waters, Rapid Currents». **[PDF]**
https://www.nber.org/papers/w33777 · https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5219933

**→ CPS-исследования (Eckhardt & Goldschlag 2025; Dominski & Lee 2025)** — точные ссылки достать через обзор Stanford (раздел A). Годы требуют сверки по первоисточникам.

---

## Порядок сбора (рекомендация)

1. Сначала **строка `токены на задачу`** (раздел D, Artificial Analysis + первичные прогоны). Если её не заполнить с приемлемым диапазоном — модель M3 повисает; узнать это надо в первый день.
2. Затем **машинно-тянущиеся ряды одним пайплайном**: FRED (FEDFUNDS, IHLIDXUSTPSOFTDEVE) + Indeed GitHub + Epoch. Это костяк временных рядов для M2 за один заход.
3. Потом **ручные точки**: Canaries Dashboard, SO-срезы.
4. Литература (Stanford ×3, Humlum-Vestergaard, CPS) — в Zotero, параллельно.

*Все ссылки проверены в июле 2026; дашборды и препринты обновляются — сверяй даты последней ревизии при цитировании.*
