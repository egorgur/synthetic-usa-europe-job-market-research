# Cyclical or Structural? Mechanisms of the Decline in Junior Software Developer Hiring in the US and the EU (2022–2026) and the Conditions for Its Reversal

E.A. Gurtyakin

Siberian Federal University

Krasnoyarsk, Russian Federation

---

**Abstract** — The public release of ChatGPT at the end of 2022 coincided with a pronounced decline in the relative employment of workers aged 22–25 in software development occupations. Whether this decline is primarily cyclical, driven by the end of cheap capital and the correction of pandemic-era overhiring and therefore reversible, or primarily structural, driven by the displacement of routine implementation tasks by generative models and therefore persistent, remains contested. Three research camps — the displacement camp, the macroeconomic camp, and the measurement-artefact camp — draw on partially overlapping data and rarely confront one another on a common set of observables.

This paper does not produce a new causal estimate. It contributes a diagnostic framework that maps each competing mechanism to an observable signal capable of discriminating it from its rivals, assembles those signals from open sources, and reports which of them survive scrutiny. Nine blocks of open data are integrated into a single reproducible pipeline: the Stanford Canaries dashboard built on ADP payroll records, the Quarterly Workforce Indicators of the US Census LEHD programme, IPUMS ACS microdata covering 81.2 million person-records across 25 years, Eurostat Labour Force Survey series, Indeed job postings for nine countries, a corpus of 181 monthly hiring threads, Federal Reserve macroeconomic series including the Senior Loan Officer Opinion Survey, the METR time-horizon benchmark, and agent execution traces from the SWE-bench leaderboard.

Two findings reframe the question. First, the decline in junior employment is not a decline of the occupation: in nationally representative microdata the occupation-wide total for ages 22–24 in the United States does not fall by anything approaching the sixteen percent recorded on the payroll panel, because a fall among technology-sector employers is offset by growth outside it. The corridor across weighting choices runs from 92.9 to 101.6, which spans a fall of seven percent and a rise of one and a half and is too wide to be called flat; what the data establish is its distance from the payroll figure, not its exact value. Both sources previously used to establish the decline are restricted, by construction or by sample, to the technology-employer side of that split. Second, the central open parameter of the cost-per-task bridge — tokens consumed per agentic task — is recovered as a time series from public execution traces for the first time: it exhibits no growth between April 2024 and August 2025, while the observed dollar cost per task falls by a factor of twenty-two — a figure that mixes falling token prices with a shift toward cheaper models, and that is established for tasks representable as an isolated repository issue, a class narrower than a junior developer's work.

The framework's principal negative result is stated as a result rather than as unfinished work. Both candidate signals capable of separating structural displacement from a post-pandemic hiring correction were constructed and both failed: the age profile of the dot-com episode is not qualitatively distinct from the present one once the industry is defined precisely, and the employer split, while establishing the asymmetry of the current episode, cannot resolve the historical comparison because the microdata of the 2001–2002 window are too thin. Attribution of the decline to artificial intelligence is therefore beyond the resolution of open data, and the paper delimits where that boundary lies.

**Keywords** — generative AI, junior developers, entry-level employment, labour market, diagnostic framework, inference economics, cost per task, scenario forecasting, QWI, ACS, conditional prediction

---

## Introduction

The release of ChatGPT in November 2022 is conventionally treated as the point at which large language models became a general-purpose technology available to corporate users at scale. Within the software industry the transition was accompanied by an unusually specific labour market pattern: relative employment fell for the youngest cohort of developers while remaining stable or rising for every older cohort. By May 2026 the Stanford Canaries employment index for workers aged 22–25 in software development stood at 78.8 against a November 2022 base of 100, while the same index for ages 31–34 stood at 109.9, for ages 41–49 at 120.4, and for ages 50 and above at 108.8.

The interpretation of this pattern is contested, and the disagreement is not merely one of emphasis. Three positions can be distinguished. The first holds that generative models automate the routine implementation tasks disproportionately performed by junior developers, producing a durable contraction in demand for them. The second holds that the pattern is a consequence of the interest rate cycle, the end of cheap capital, and the correction of pandemic-era overhiring, and will reverse as monetary conditions ease. The third holds that the measured effect is small, sensitive to the construction of exposure measures, and better described as reallocation within the technology sector than as a net loss of demand.

These camps rarely meet on a common set of observables. Studies in the displacement camp rely on firm-level payroll panels; the macroeconomic camp reasons from aggregate rate and capital series; the measurement camp works with nationally representative survey data whose cell sizes are an order of magnitude smaller. Where they do meet, the disagreement often turns out to be about instrument rather than about the world.

A separate literature studies the economics of model inference — the trajectory of the price per token, the growth of token consumption, and the aggregate cost of serving frontier models. That literature and the labour literature are almost entirely disjoint, although the mechanism that would connect them is straightforward: displacement of a worker by an agent is governed not by the price per token but by the price per completed task, and those two quantities can move in opposite directions when the number of tokens required per task grows faster than the price per token falls.

This paper makes three contributions, and it is explicit about what it does not attempt. It does not produce a new causal estimate: no microdata suitable for an identification design were available, and none of the results below should be read as establishing causation.

First, it synthesizes the three camps into a single diagnostic framework in which every competing mechanism is mapped to an observable signal, and the signals are then evaluated against open data. The framework's output includes the signals that fail, and the reasons they fail are treated as findings.

Second, it constructs the bridge between inference economics and junior hiring, formalized as a cost-per-task model, and closes its central open parameter empirically rather than by assumption.

Third, it delivers a set of leading indicators and a conditional scenario forecast that a reader can follow in real time on public dashboards, with thresholds derived from the noise properties of the underlying series rather than assigned by the authors.

## Problem Statement

Let the observation window be the period from November 2022, the public release of ChatGPT, to the most recent observation available in each series. The dependent variable is the relative employment and hiring of entry-level software developers, operationalized through three imperfect proxies used jointly rather than hierarchically: relative employment of workers aged 22–25 (or 22–24, where the source dictates the boundary) in software development occupations; the share and number of entry-level job postings; and the hiring rate, understood as a flow rather than a stock.

None of the three proxies is privileged. The age-based proxy is a coarse instrument for the concept of "junior", conflating age with career stage. The postings proxy measures announced demand rather than realized hiring. The hiring-rate proxy is available only where administrative flow data exist. The design accordingly examines agreement across proxies and treats disagreement as informative about the instruments.

Four hypotheses are considered. They compete; none is designated correct in advance, and the macroeconomic hypothesis in particular enters as a full scenario rather than as a nuisance to be controlled away.

**H1 (structural).** Generative models automate routine implementation tasks disproportionately performed by junior developers, producing a durable contraction in demand for them.

**H2 (cyclical).** The decline is caused by rising rates, the end of cheap capital, and the correction of pandemic-era overhiring, and reverses as the cycle eases.

**H3 (small effect or measurement artefact).** The observed pattern reflects sampling and measurement properties, or reallocation within and across sectors, rather than a net loss of demand.

**H4 (bridge: agentic inference economics).** The persistence of displacement depends on the trajectory of the price *per task* rather than the price *per token*. This hypothesis is evaluated separately and then connected to H1.

The research questions follow. RQ1 asks which hypothesis is most consistent with observed patterns. RQ2 asks through what economic mechanism artificial intelligence could displace junior developers, and whether the trajectory of inference cost supports the persistence of that displacement or its reversal. RQ3 asks which observable leading signals over a one-to-two-year horizon discriminate among the scenarios, and what conditional forecast follows from them.

The scope is bounded. Geographically the study covers the United States, where the data are richest, and the European Union as a secondary case with acknowledged thinner coverage. The forecast is conditional and scenario-based over a one-to-three-year horizon; no point date is offered.

## Data

All sources are open or secondary. No new causal estimate is produced on microdata; public data are used for calibration and comparison, not for identification. Every value in the pipeline is stored with its date, source, and link, and the collection log records the reasoning behind each inclusion and exclusion. The consolidated series file contains 18 051 observations across ten variable types spanning July 1954 to July 2026.

### A. Junior employment: payroll panel

The Stanford Canaries dashboard provides monthly relative employment indices by age group and by quintile of occupational AI exposure, normalized to November 2022, for software development and for three control occupations. The vintage used throughout is 18 June 2026. This source anchors the dependent variable but carries a systematic risk that cannot be assessed from within it: the composition of the underlying payroll client base over time is not published, and only a single November 2022 snapshot of the age-by-exposure composition is available.

### B. Junior employment: administrative records

The Quarterly Workforce Indicators of the US Census LEHD programme provide employment stocks and hiring flows by age group, industry, and quarter, derived from unemployment insurance wage records covering approximately ninety-five percent of private employment. Release R2026Q2 is pinned deliberately rather than tracking the latest release, so that results remain reproducible across quarterly updates. The national file covers 1994Q1 to 2025Q2 at two-digit industry detail; four-digit detail for NAICS 5415 (Computer Systems Design) and 5132 (Software Publishers) exists only in state files, which were collected for all fifty states and the District of Columbia and combined into a balanced panel of thirty-six states to defeat time-varying state coverage.

This source supplies two things the payroll panel cannot. It is nationally representative and independent of any single vendor's client base, and it provides a hiring flow alongside the employment stock, which removes the flow-versus-stock objection that weakens comparisons between postings and employment.

### C. Junior employment: occupation-by-industry microdata

IPUMS ACS microdata provide the only source in which occupation and employer industry are observed simultaneously. The extract comprises 81 207 246 person-records across twenty-five years: single-year American Community Survey samples for 2005–2024 (76 551 130 records), the thin experimental samples for 2001–2004 (4 656 116 records), and the 2000 Census five-percent sample. Developers are identified by harmonized occupation codes 1010, 1020, and 1030, and technology employers by harmonized industry codes 732 and 322.

A pilot on the Current Population Survey was run first and returned a negative result that is retained as a finding: the cell defined by age 22–24 and software development occupations contains on the order of one hundred and sixty unique persons per year, which is insufficient to support a further split by employer industry. This provides a concrete, power-based account of why nationally representative survey studies report weak and imprecise age-by-exposure interactions.

### D. Job postings

Indeed Hiring Lab publishes daily sector-level postings indices for nine countries, providing the second proxy for the dependent variable and partial coverage of the European Union. A seniority breakdown of postings is not available from commercial vacancy aggregators. As a substitute, the complete corpus of monthly "Who is hiring?" threads was assembled through a public search API: 181 threads spanning April 2011 to July 2026, with per-thread counts of postings matching junior and senior vocabulary.

### E. Macroeconomic controls

The federal funds effective rate is taken from FRED. To this is added the Senior Loan Officer Opinion Survey series on the net percentage of banks tightening standards for commercial and industrial loans, available quarterly from 1990Q2 and therefore covering the dot-com episode as well as the present one. The survey measures the *availability* of credit rather than its price, which is the quantity a firm deciding whether to hire a junior actually faces, and it is not subject to the objection that a given policy rate may still be restrictive.

### F. Inference economics

Two sources characterize the cost side. Cross-sectional cost and quality data for coding agents provide a contemporary anchor, with a median of 3.4 million tokens per task across forty-four agent variants; the correct construction excludes the double-counting of cached input that inflates the naive total.

The time-series dimension is recovered from agent execution traces published alongside SWE-bench leaderboard submissions. Six submissions from a single harness family, spanning April 2024 to August 2025, expose token and cost counters for twenty-five tasks common to all of them. An alternative route through archived snapshots of a commercial leaderboard was investigated and rejected: no snapshots exist prior to May 2026.

### G. AI capability

The METR time-horizon series measures the length of task, expressed as the time a human expert requires, that a model completes with fifty-percent probability. Because the evaluation is retrospective, the series is defined from March 2023 onward, covering all but four months of the decline window — as against a leaderboard-derived alternative that begins in November 2024 and leaves twenty-four of forty-two months uncovered.

### H. European Union

Eurostat Labour Force Survey series provide employment by age within two-digit industry J62, Computer programming and consultancy, the closest European counterpart to the US industry definition used above. The comparable window is 2021–2025; a methodological revision breaks comparability before it.

### I. Experience pipeline

Annual developer survey microdata for 2017–2022 and 2025 provide the distribution of professional experience, operationalizing the experience-pipeline mechanism as an observable trace.

## Methodology

The work is a synthesis, a simple model, and a scenario forecast. It is not causal econometrics, and the claimed contribution is stated accordingly.

### A. Diagnostic framework (M1)

For each hypothesis an observable signal is derived that distinguishes it from the others. Ten signals are specified, each with its predicted sign under H1 through H4, and each is then confronted with data. The framework's value lies as much in the signals it retires as in those it retains: a signal that cannot discriminate is removed from the tally rather than downgraded, because a downgraded signal continues to be counted alongside the others and creates an appearance of corroboration.

### B. Descriptive assembly of time series (M2)

Relative junior employment, entry-level posting shares, interest rates, credit availability, venture capital, AI adoption, inference prices, and capability measures are placed on a common time axis and examined for co-movement and timing. This block is explicitly descriptive. Correlations are interpreted with caution and are never presented as evidence of causation.

Three disciplines are applied throughout. Where a source publishes no standard errors, a noise floor is estimated from the series' own properties rather than assumed. Where a result depends on an analyst's choice — a normalization base, an occupation definition, an industry boundary — a specification curve is reported in place of a confidence interval, because the specification spread is typically several times wider than the sampling spread and a confidence interval would therefore convey false precision. Where an episode is compared with a historical analogue, the elapsed time from the peak is matched.

### C. Cost-per-task model (M3)

The cost of completing a junior-level task by agent is formalized as the product of the price per token, the number of tokens required per completed task, and an overhead multiplier for retries and human review. The cost of the same task performed by a junior developer is treated as approximately flat in real terms. "Task" here carries the meaning it has in the only data that can measure it: a self-contained repository issue with a written statement and a test that decides success. That class is narrower than the work of a junior developer, and the restriction is carried through to the conclusions rather than dropped once the model is parameterized. The question of interest is not the crossover date but the *direction*: whether the agent cost declines monotonically, in which case the price mechanism cannot bring junior developers back, or whether growth in tokens per task overtakes the decline in price per token, in which case a price argument in favour of juniors revives.

Two methodological requirements are imposed. Human review must be counted symmetrically: the output of a junior developer also requires review, usually more exacting review, and an asymmetric treatment produces a spurious parity region. And the token counter must be corrected for right-censoring: an agent run terminated by a harness budget cap reports tokens equal to that cap rather than to the requirement of the task.

### D. Conditional scenario forecast (M4)

For each scenario a window and a set of leading indicators are specified, with activation thresholds derived from the noise properties of the dependent variable rather than assigned. The forecast is conditional in form: if a specified signal is observed over a specified number of quarters, a specified scenario becomes more probable within a specified window.

![](figures/fig1_reversal_threshold.png)

*Fig. 1. The reversal threshold derived from the noise properties of the dependent variable. The shaded corridor separates a continuation of the current drift from a movement large enough to count as a reversal at the stated horizon. Source: own calculation on Stanford Canaries.*

---

*Sections to follow: Results, Discussion, Conclusion, References.*

## Results

### A. The dependent variable and the boundary of its generalization

The core pattern is a divergence of age cohorts within a single occupation. Indexed to November 2022, the employment of software developers aged 22–25 falls monotonically to 78.8 by May 2026, while every older cohort ends above the base. The divergence opens almost immediately after the base date and never closes.

![](figures/fig2_cohort_divergence.png)

*Fig. 2. Relative employment by age cohort in software development, indexed to November 2022. The cohort aged 22–25 diverges from every older cohort within months of the base date and the gap never closes. Source: Stanford Canaries, vintage 18 June 2026.*

This pattern is confirmed by an independent, nationally representative administrative source. Quarterly Workforce Indicators for ages 22–24 in the Information sector fall to 80.5 by 2025Q2 against a 2022Q4 base, compared with 83.7 for the payroll-panel series over the same window.

The strength of that agreement requires care in its measurement, and an earlier version of this paper measured it wrongly. The correlation of the two series in levels is 0.926, or 0.988 without the four-quarter smoothing applied to the administrative series — but each series individually correlates with a linear time trend at −0.96 and −0.98, so the statistic is largely a statement that both decline. Section E below rejects a level correlation as uninformative on exactly this ground, and the same standard must apply here. On changes the co-movement survives, but its magnitude depends on how seasonality is removed: quarter-on-quarter changes of the unsmoothed series correlate at +0.52, while year-over-year changes correlate at +0.98. The latter is computed on overlapping windows, which inflates any accompanying significance statistic, so the conservative figure is the one cited: the two sources agree in their changes at roughly +0.5, on eleven quarterly observations.

That is weaker than the level correlation suggests and sufficient for the claim being made, which is narrow. The principal systematic risk to the payroll series — drift in the composition of the vendor's client base — would produce a trajectory unrelated to that of an administrative source with national coverage. It does not, and so that risk does not account for the decline. The agreement is not, however, evidence that the two sources measure the same population, and the next paragraphs show that they do not.

The agreement of these two sources is narrower than it first appears. The administrative series is organized by employer industry, and the Information sector is by construction the technology side of the economy; a developer employed by a bank is classified under Finance and is invisible to it. Neither source measures the occupation across all employers.

Occupation-by-industry microdata resolve this. Between 2022 and 2024, employment of developers aged 22–24 with technology employers falls to an index of 84.0, while employment of the same age group outside technology rises to 114.2 — a gap of 30.2 points. The gap is specific to the youngest cohort: for ages 25–34, 35–44, and 45 and above it is −6.7, −5.6, and +5.6 points respectively.

The aggregate consequence is the more consequential finding. Summed across all employers, the number of developers aged 22–24 moves from 148 500 to 150 900 (index 101.6) on the design-correct population weights. Because the mean weight within the non-technology cell rises from 114.0 to 126.2 over the same period while the mean weight across the whole employed sample is stable, the result is checked without weights, as a share of the annual sample: the index is then 92.9. What survives both specifications is the decline among technology employers (84.0 weighted, 81.6 unweighted) and the sign of the gap (−30.2 and −19.4); what does not survive is the magnitude of the growth outside technology and the exact value of the total.

Care is required in stating what follows. A corridor from 92.9 to 101.6 spans a fall of 7.1 percent and a rise of 1.6 percent, and to summarize it as "flat" would claim a precision the weighting checks do not deliver; on the lower specification the occupation-wide decline is real, if modest. The claim that both specifications do support is comparative rather than absolute: whichever weighting is adopted, the occupation-wide total does not fall by anything approaching the sixteen percent recorded on the payroll panel, and the difference between the two figures is far larger than the spread within the corridor. It is the distance from the payroll estimate, not the level of the aggregate, that this test establishes.

A relative measure constructed to parallel the payroll index — the share of ages 22–24 among developers, normalized by their share of all employment — moves from 100.0 in 2022 to 99.5 in 2023 and 95.2 in 2024. The relative disadvantage of the youngest cohort is therefore real but of the order of five percent over two years rather than sixteen.

![](figures/fig3_employer_split.png)

*Fig. 3. Developers aged 22–24 in the United States by employer type, indexed to 2022 (left), and the tech-minus-non-tech gap by age group in 2024 (right). Employment falls among technology employers and rises outside them, leaving the occupation-wide total far above the payroll-panel decline; the gap is specific to the youngest cohort. Source: IPUMS ACS, population weights.*

Two consequences follow for the framing of the entire question. The claim "junior developer employment is declining" is supported only with the qualifier "among technology employers"; without it, the nationally representative data do not support it. And the divergence between sources is itself an unexplained observation: the administrative series is industry-restricted by construction, but the payroll series is occupation-based, and the industry composition of its client base is not published, so the natural reconciliation cannot be tested.

The window is a binding limitation. Single-year survey microdata end in 2024. The steepest phase of the payroll decline — from 84.1 in November 2025 to 78.8 in May 2026 — has not yet entered any nationally representative source.

### B. The cyclical hypothesis in its simple form

The federal funds rate peaked at 5.33 percent in August 2023 and fell to 3.63 percent by June 2026, a reduction of 1.70 percentage points. Over the same period the employment index for ages 22–25 did not recover; it continued to fall and the decline accelerated in 2026. On this measure the simple form of the cyclical hypothesis — cheaper money returns junior hiring — is not supported. The measure, however, turns out to be the decisive choice, and the remainder of this section is devoted to it.

A legitimate objection is that 3.63 percent may remain restrictive, so that easing is incomplete. The credit-availability series is not subject to this objection. The net percentage of banks tightening standards on commercial and industrial loans peaked at +50.8 in 2023Q3 and returned to +8.1 by 2026Q2: normalization is complete, not partial. Junior employment nonetheless continued to fall over that interval, from 93.3 to 78.8.

![](figures/fig4_rates_vs_juniors.png)

*Fig. 4. The federal funds rate and junior employment on a shared time axis. Two panels rather than twin scales, since superimposing a percentage rate and an index would distort the visual impression of co-movement. Sources: FRED, Stanford Canaries.*

The same series supplies a comparison the rest of the data cannot. The dot-com peak in credit tightening, +59.6 in 2001Q1, is of comparable magnitude to the present one. Along the credit channel the two episodes resemble one another, and whatever distinguishes them is not to be found there.

Both tests above are conducted on a stock, and a stock is the wrong instrument for this question. Employment continues to fall for as long as the inflow of new hires runs below separations, even after that inflow has itself normalized; asking whether hiring recovers as rates ease, while measuring employment, is asking a question of a variable that cannot answer it quickly. Administrative records supply the flow directly, on the same age-by-industry cells, and the answer changes.

Measured year over year on the same quarter, to remove the strong seasonality of hiring, the flow of new hires into the Information sector reached its trough in 2023Q3 — simultaneously for every age cohort and at almost the same depth: −38.2 percent for ages 22–24, −40.0 for 25–34, −36.7 for 35–44, and −34.2 for 45–54. That trough coincides to the quarter with the peak of the federal funds rate in August 2023 and with the peak of credit tightening in 2023Q3. By 2025Q2 the flow had recovered to between −3.3 and −7.9 percent for every cohort. The co-movement whose absence was treated above as evidence against the cyclical hypothesis is present on the flow.

![](figures/fig5_flow_vs_stock.png)

*Fig. 5. Hiring flow (upper panel) and employment stock (lower panel), Information sector, year-over-year by age cohort. The flow collapses and recovers together across all ages, with its trough at the rate and credit-tightening peak marked by the dashed line; the stock preserves an age gap that does not close. Source: QWI, release R2026Q2.*

What is specific to the youngest cohort is not the cycle but a weaker participation in the rebound, and it does not persist. The gap between ages 22–24 and 35–44, averaged over each year, runs −5.0 points in 2023, −12.3 in 2024, and +0.4 in 2025. Cumulated over 2023Q1 to 2025Q2 against the 2022 pace, hiring reaches 63.9 percent for ages 22–24 against 74.3 percent for ages 35–44: the junior deficit is deeper by roughly ten points, but it is a deficit of the same shape and timing.

This reconciles the flow with the stock. Junior employment continues to decline not because displacement is occurring at the time of observation, but because the stock integrates a deeper inflow deficit accumulated in 2023 and 2024. The simple form of the cyclical hypothesis is therefore not dismissed on the evidence: on the variable that responds first, its timing is met. What the cycle alone does not explain is why the junior deficit was deeper and why the youngest cohort participated least in the 2024 rebound. Both hypotheses predict what is observed, and this signal does not separate them.

Aggregate venture capital proved unusable as an indicator of the cyclical hypothesis. Quarterly totals for North America rose several-fold over the window while seed-stage volume did not, and a large share of the headline figure is attributable to a small number of AI laboratories. The quantity that would be informative — seed and early-stage deal counts — is not available in the open releases.

### C. The age-by-exposure gradient

The measurement-artefact hypothesis predicts the absence of a stable age-by-exposure gradient. The prediction fails. For the cohort aged 22–25 the spread between the least and most AI-exposed quintiles is 21.4 points, and in the least exposed quintiles the youngest cohort is growing; the decline is concentrated in the two most exposed quintiles. The spread decays with age: 21.4, 8.3, 3.5, 3.3, −1.3, and 1.4 points across successive cohorts.

![](figures/fig6_exposure_gradient.png)

*Fig. 6. Employment index by quintile of occupational AI exposure, all age cohorts, May 2026. The gradient is present only in the youngest cohort and decays to zero by age forty. The profile is not monotone across quintiles, so the claim is restricted to the spread between the extremes. Source: Stanford Canaries.*

Two qualifications are attached. The quintile profile is not monotone — the second quintile exceeds the first — so the claim is restricted to the spread between the extremes rather than to the shape of the curve. And the precise value is not citable: against a sampling noise floor of 0.2 to 0.8 points per cell the spread corresponds to a z-statistic of roughly 17, but varying the normalization base by ±5 months moves it between 16 and 23 points. The specification spread is several times the sampling spread, so the paper cites "approximately 20 points" and reports the specification curve in place of a confidence interval.

The binding uncertainty in this signal is neither of these. It is systematic, and it has two parts. The composition of the payroll panel over time is unpublished. And the exposure measure is not merely contested in its construction, which the literature discusses; it is also not independent of the competing explanation. Occupations and firms scoring high on AI exposure are disproportionately those that hired most aggressively in 2021 and 2022, that are venture-funded, and that cut costs hardest afterwards. Exposure therefore correlates with the treatment of interest and with the principal confounder simultaneously, so a gradient in exposure is not evidence about artificial intelligence specifically. The gradient does contradict the reading of the phenomenon as pure measurement noise, which is what it is used for here; it does not, and cannot, separate displacement from a correction concentrated in the same firms. Neither part of this uncertainty is expressible as a confidence interval, and neither shrinks with sample size.

### D. The control occupations and their pre-trends

The companion test to the gradient compares software development against occupations of differing exposure: customer support, also considered exposed, against home health aides and stock clerks as controls. The observed pattern is clean in direction — software at 78.8 and support at 82.3 against home health aides at 124.3 and stock clerks at 108.2. Read as evidence, this comparison assumes that the occupations would have moved in parallel absent artificial intelligence, and that assumption has not previously been tested here. It can be: the dashboard series begin in June 2021, seventeen months before the normalization date, and indexing to November 2022 conceals that history because every series meets at 100 by construction.

![](figures/fig7_pretrends.png)

*Fig. 7. The four occupations of the control comparison over the full available history, ages 22–25. The shaded band is the seventeen months preceding the normalization date, which the indexing to November 2022 conceals because every series meets at 100 there by construction. Home health aides diverges from the other three before the base date and fails the parallelism check; stock clerks tracks software development almost exactly. Source: Stanford Canaries.*

Fitted over the pre-period, the annual trend in the youngest cohort runs +10.1 points for software development, +7.6 for customer support, +3.6 for home health aides, and +10.8 for stock clerks. Two conclusions follow, and they point in opposite directions.

The first favours the signal. Averaged within groups, the exposed occupations were growing *faster* than the controls before the base date, by 1.6 points a year, and slower after it, by 9.6. The pre-existing divergence has the opposite sign to the one observed afterwards, so it cannot be the explanation; if anything it means the post-base gap is understated.

The second constrains it. The controls are not interchangeable. Home health aides grew at a third the rate of the other three occupations before the base date, having not participated in the 2021–2022 recovery at all, and it accelerates afterwards; its trajectory is demographic and it fails the parallelism check outright. Stock clerks, by contrast, is almost exactly parallel to software development before the base, differing by 0.7 points a year. It is the only control that passes, and it is therefore the one the comparison should rest on. Measured as the change in trend across the base date — the quantity a control licenses, since it does not depend on the level at which an occupation entered the window — software development swings by −14.8 points a year and stock clerks by −8.7, a differential of −6.2. The naive figure using both controls is −9.6, so roughly a third of the apparent effect is attributable to a control that does not qualify.

What this establishes is narrower than it may appear. The objection that the control occupations are arbitrary and unvalidated is answered: one control is disqualified on its own pre-trend, the other survives, and the signal survives with it at two-thirds of its naive magnitude. The objection that matters is untouched. Stock clerks did not experience a hiring boom of the kind technology did in 2021, so the differential swing measures whatever distinguishes software development from a warehouse occupation over this period — automation by language models and the correction of a sector-specific overhiring episode among them, in unknown proportion.

### E. Timing against AI capability

The signal that dynamics should follow AI capability rather than macroeconomic conditions was initially removed as unevaluable, because the natural capability series begins in November 2024 and leaves 24 of the 42 months of the decline uncovered. A retrospective evaluation resolves this: because models of every generation are scored on a common task set after the fact, the time-horizon series is defined from March 2023, leaving a blind spot of 4 months out of 42.

Restored, the signal does not support the structural hypothesis in its simple form, on two independent readings.

The first is the timing of capability thresholds. The capability frontier first reached a task length of one hour in February 2025, by which point the employment index had already completed 78 percent of its eventual decline. It reached eight hours — the scale at which "a junior's working day" becomes an apt description — only in February 2026, when the decline was essentially complete. The conclusion does not depend on the choice of threshold: it holds across the entire ladder from one to eight hours.

![](figures/fig8_capability_timing.png)

*Fig. 8. The AI capability frontier (log scale, upper panel) against junior employment (lower panel). Vertical lines mark the dates at which the frontier first reached one-hour and eight-hour task lengths; the hatched band is the four-month blind spot at the start of the window. Sources: METR time horizons via Epoch AI, Stanford Canaries.*

The second is the absence of co-movement in changes. The correlation of levels is −0.886, which is uninformative, since any two monotone series correlate in this way. The correlation of quarterly changes is +0.087, and across lags of zero to four quarters it lies in a corridor from −0.06 to +0.21. The mechanism would require a distinctly negative association at some lag; instead the association is indistinguishable from zero and slightly positive. An illustrative interval: between February and August 2025 the frontier tripled, from 39 to 120 minutes, while the employment index *rose* from 83.5 to 86.1.

This is not a refutation of the structural hypothesis. The decline may have been driven by expectations about artificial intelligence rather than by realized capability, in which case employment should react in advance of capability, which is what is observed. Expectations and the absence of an effect cannot be separated on these data. The retrospective nature of the capability series biases the result in the direction of the conclusion: present-day harnesses extract more from a 2023 model than was extracted at the time, so honest contemporaneous scores would place the threshold crossings later still.

The consequence for the framework is stronger than a weakened reading, and it is drawn here rather than left implicit. If capability that coincides with the decline would corroborate the structural hypothesis while capability that lags it is attributed to anticipation, the test cannot fail, and a test that cannot fail carries no information. The two branches — an expectations channel and no effect at all — produce the same observable trace, and nothing in the open data separates them. By the rule stated in the methodology, a signal that cannot discriminate is retired rather than downgraded; this signal is accordingly retired. It is recorded neither as support for the structural hypothesis nor as evidence against it, and an earlier version of this framework, which entered it as evidence against, claimed more than the same reasoning permits.

### F. Two candidate discriminating signals, and why both fail

Every signal surviving to this point shares a single alternative explanation. Technology firms overhired during 2021–2022 and subsequently corrected; juniors are cut first in such a correction, being the most recent hires, the cheapest to release, and the most expensive to train, while seniors are retained. This produces the same observable trace as structural displacement: juniors down, seniors up, concentration in technology, and no response to interest rates, because the driver is a stock of surplus staff rather than the price of capital. Two candidate signals were constructed to separate the two accounts.

**The age profile of a clean correction.** The dot-com episode of 2001–2004 was a correction without artificial intelligence, and administrative data cover it. Comparing episodes at matched elapsed time on the precise industry definition — Computer Systems Design, on a balanced panel of 36 states — the notch at ages 22–24 relative to neighbouring cohorts is −11.5 points in the dot-com episode against −16.1 today for employment, but −9.3 against −7.5 for hiring, where the present episode is the *shallower* of the two. In absolute terms the dot-com episode was worse on both measures: employment of the 22–24 cohort fell 33.5 points against 27.6, and hiring fell 35.9 points against 16.9. The sharper the industry definition, the more the episodes resemble one another. The candidate does not discriminate.

**The employer split.** The second candidate rests on the observation that an overhiring correction is localized where the overhiring occurred, whereas displacement by a general-purpose technology is not. The current episode does display the predicted asymmetry, and robustly: −30.2 points weighted, −19.4 unweighted, roughly 2.9 times its noise floor, with the sign identical across all sixteen specifications of the base year, occupation definition, and industry boundary.

The historical arm of the comparison, however, cannot be resolved. Matching elapsed time requires the 2000-to-2002 window, and the survey samples of 2001–2002 contain only 105 to 297 observations in the relevant cells, giving a noise floor of ±15.2 points on the gap. The point estimates for the dot-com gap are −0.2 weighted and −10.8 unweighted; both lie within that floor. The difference between episodes is −30.0 points weighted against −8.6 unweighted, against a combined floor of ±18.4. A further sobering coincidence: the unweighted totals for the two episodes are 92.6 and 92.9, on which measure they are indistinguishable.

What is established is the asymmetry of the present episode. What is not established is that the dot-com episode lacked one, and no public microdata of sufficient density exist to establish it. Moreover, employer industry is simultaneously a proxy for where overhiring occurred and for where AI tooling was adopted earliest; these two confounders are not separable on this split even with unlimited precision.

The framework therefore reports that attribution of the decline to artificial intelligence lies beyond the resolution of open data. This is presented as a result of the diagnostic exercise — a delineation of where the evidentiary boundary falls — rather than as an incomplete section.

### G. The cost-per-task bridge

By the price of tokens alone, the crossover has been passed by a wide margin: an agent completes a task at between 19 and 232 times less cost than a junior developer. This conclusion depends on no contested assumption and holds with three orders of magnitude to spare.

An earlier version of the model identified a parity region in which the junior is cheaper, and built the claimed contribution upon it. That region was an artefact of asymmetric accounting: review was added to the cost of the agent's task and not to the junior's. A junior's work also requires review, generally more exacting review. Under symmetric accounting the minimum of the sensitivity grid is 1.40 times — the agent is cheaper in every cell. A parity region reappears only if reviewing a junior's task costs less than roughly 60 percent of reviewing an agent's, and even then the only sub-parity cells require between 1 200 and 2 400 hours of senior review per junior per year, which exceeds a senior's working year. There is no price crossover along either channel.

A related structural finding survives the correction: at fifteen minutes of review per task, inference accounts for a single-digit percentage of the full cost of the task. Further deflation in the price per token barely moves the total. The token channel is saturated.

The central question of the model — whether growth in tokens per task overtakes the fall in price per token — was previously reported as unanswerable for want of a time series. Agent execution traces supply one. Across six submissions from a single harness family, on 25 tasks common to all of them, and after removal of runs terminated by a budget cap, tokens per task move 0.13, 0.11, 0.21, 0.12, 0.19, and 0.13 million between April 2024 and August 2025: no trend, and a spread of less than a factor of two without direction. Over the same interval the observed dollar cost per task falls from 2.03 to 0.09, a factor of twenty-two.

![](figures/fig9_tokens_and_cost.png)

*Fig. 9. Tokens per task (upper panel) and observed dollar cost per task (lower panel, log scale) across six leaderboard submissions of a single harness family on twenty-five shared tasks. The dashed series in the upper panel retains runs terminated by a budget cap and is not comparable across submissions. Source: SWE-bench execution traces.*

Growth in tokens per task therefore does not overtake the decline in price. Agent cost per task continues to fall, and the price mechanism is the weakest of the candidate mechanisms for a reversal. The protocol anticipated this outcome as likely but not predetermined; it now rests on a series rather than on an assumption.

Three qualifications bound the reading. Censoring by budget cap affects between 12 and 56 percent of runs across submissions, and uncensored runs are on average the easier tasks, so the token figure is a lower bound, most severely where censoring is highest; in mitigation, the censoring share varies non-monotonically while the series remains flat. The models differ across dates, so the fall in cost mixes the declining price of tokens with a shift toward cheaper and partly open-weight models, and is therefore not a clean price trajectory: it is what an adopter actually paid, not what a fixed model came to cost. And the level is not comparable with the cross-sectional anchor of 3.4 million tokens: the trace counter is cumulative billed input, in which cached context is re-sent and re-counted, whereas the anchor excludes repeated cache reads. Within the series the measure is constant, so the trend is interpretable and the level is not.

A fourth qualification is more fundamental than these and bounds what the model is about. The benchmark task is a self-contained repository issue: a written problem statement, a fixed codebase, and a test suite that decides success. The work of a junior developer contains such tasks but is not composed of them. It also contains eliciting what is actually wanted from someone who has not written it down, acquiring context that exists only in colleagues' heads, negotiating scope, deploying and watching what breaks, reviewing others' code, and absorbing the institutional knowledge that makes the next task cheaper. None of these appears in the benchmark, and there is no public series that prices them.

The claim of the cost-per-task model is therefore restricted accordingly. It holds for the class of tasks representable as an isolated repository issue, and that class is strictly narrower than a junior developer's work. Two consequences follow. The direction of the result is unaffected: for the tasks the model does cover, agent cost falls and no price crossover appears, and adding uncovered task types could only add cost to the agent side if agents cannot perform them at all — in which case the correct conclusion is not a price crossover but a scope limit, which is a non-price mechanism and belongs to the following section. But the magnitude does not transfer: the observed ratio between agent and junior cost is computed on the part of the job most favourable to the agent, and no inference about the cost of replacing a junior developer as such can be drawn from it. Where the literature reasons from benchmark cost to labour substitution, this step is usually left implicit; it is made explicit here because it is where the bridge is weakest.

### H. The European Union

Age-resolved employment within the European counterpart industry shows a divergence of the same sign, arriving roughly two years later. The gap between ages 15–24 and 25–49, measured as each group's share of the industry normalized by its share of the whole economy and indexed to 2022, moves 0.0, −3.5, −16.0, and −21.1 across 2022 to 2025 for the EU27 aggregate, and is negative in all six usable geographies by 2025. In the United States the equivalent divergence began immediately after November 2022.

![](figures/fig10_eu_age_gap.png)

*Fig. 10. Gap between ages 15–24 and 25–49 in the European computer programming industry, each group's share of the industry normalized by its share of the whole economy, indexed to 2022. Country series are shown thin, the EU27 aggregate in bold. Source: Eurostat, lfsa_egan22d.*

This is consistent with the postings evidence, in which the US index rebounded from a March 2025 trough while Germany and France continued to fall. The episodes are not synchronous, and the transfer of US conclusions to the European Union is not warranted.

Three constraints apply. The available age bucket is 15–24, which includes secondary and tertiary students and is therefore wider than the concept of a junior developer; only dynamics, not levels, are comparable with the US series. The frequency is annual, giving four to five points across the window. And country-level series are noisy year to year — Italy moves +30.2, +17.3, and −22.8 across the window, the Netherlands +10.5, +9.4, and −14.4 — so only the 2025 endpoint and the EU27 aggregate are stable.

This is also the only series in the study that runs through 2025 in full.

### I. Non-price mechanisms of reversal

Two channels of the price account are now closed and a third is not examined. Tokens per task do not grow and their price continues to fall, so the token channel is saturated; and under symmetric accounting for review there is no parameter configuration in which a junior is cheaper. What is not measured is the remainder of the cost of operating an agent in production — orchestration, integration, monitoring, security and compliance review, and the cost of failures that reach users. These enter the model only through a constant overhead multiplier, and no public time series exists for any of them. Should that remainder be growing faster than inference cost falls, a price argument could revive through a channel this study does not observe; the claim here is that it cannot revive through the channel it does observe, which is the one the displacement literature actually invokes.

Subject to that boundary, the remaining candidates for a reversal are non-price: the Jevons effect, the experience-pipeline problem, complementarity, and a ceiling on model capability. The last of these gains weight from the scope restriction established above: if the tasks an agent cannot represent as an isolated repository issue are precisely those a junior spends much of the day on, the ceiling is not a limitation of the model but a description of where the boundary of substitution lies. The first to be operationalized, however, is the experience pipeline, whose observable trace is the ageing of the experience distribution.

Developer survey microdata show the share of respondents with zero to two years of professional experience falling from 22.1 percent in 2019 to 16.5 percent in 2022, and the share with zero to two years of total coding experience falling from 8.9 percent in 2022 to 4.0 percent in 2025 — a halving within the study window.

This cannot confirm the mechanism, and the reason is worth stating precisely. The sample is the audience of a single developer forum rather than the labour market, and from 2023 onward juniors acquired a specific reason to leave that forum for conversational assistants, plausibly earlier than seniors did. The bias operates in the same direction as the hypothesis. A decline in the junior share is therefore uninformative; it is the *absence* of a decline that would have been evidence against the mechanism.

### J. The seniority composition of postings

No commercial vacancy aggregator publishes a seniority breakdown over time. A longitudinal corpus of monthly hiring threads was assembled as a substitute, covering April 2011 to July 2026. The share of postings mentioning junior vocabulary averages 3.04 percent across 2017–2019 and 2.05 percent across 2023–2026, a decline of roughly a third, while the senior share is essentially unchanged, at 25.95 and 26.59 percent.

The signal is nonetheless weak, for three reasons. The recent values do not leave the historical range: the junior share varied between 1.85 and 3.35 percent over 2011–2022, and the 2023–2026 range of 1.75 to 2.35 percent sits at the lower edge of it rather than outside it — the 2020 value was 1.94 percent. The senior share carries a strong secular trend, rising from 6.2 percent in 2011 to 38.2 percent in 2021, which reflects changing conventions in how postings are written rather than the labour market, and any ratio built on it inherits that trend. And the measure is a full-text match rather than a label, so a posting stating that no junior roles are available is counted as a junior posting.

Separately, posting volume in this corpus did not rebound at all, falling from 8 643 in 2022 to 6 012 in 2025, which diverges from the US commercial index and reflects the start-up skew of the audience. The widely reported claim that a large majority of the recent recovery in developer postings accrues to senior roles is therefore neither confirmed nor refuted by this series.

### K. Summary of signals

**Table I. Diagnostic signals and their verdicts**

The third column is the one that matters, and it is separated from the second deliberately. A signal may be consistent with the structural hypothesis and simultaneously be exactly what a post-pandemic overhiring correction would produce, in which case it corroborates nothing. Reporting only "consistent with H1" across several rows creates an appearance of accumulating support that the evidence does not carry.

**Table I. Diagnostic signals and their verdicts**

| Signal | Observation | Also predicted by an overhiring correction? | Verdict |
|---|---|---|---|
| S1 Junior decline persists as rates fall | On the stock, yes: rate −1.70 pp, credit tightening normalized, index 78.8. On the flow, no: hiring troughs in 2023Q3 for all ages together, at the rate peak, and recovers to −3.3 percent by 2025Q2 | Yes — and the flow matches the rate cycle directly | Splits by measure; H2 in simple form **not** dismissed |
| S2 Seniors stable or rising | Ages 41–49 at 120.4, ages 50+ at 108.8 against base 100 | Yes — seniors are retained in a correction | Consistent with H1, non-discriminating |
| S3 Age × exposure gradient present | Spread ≈ 20 points at ages 22–25, decaying to zero by age 40 | Yes — exposure is not independent of the confounder: exposed occupations and firms are those that hired hardest in 2021–22 and cut hardest after | Contradicts the artefact reading of H3; does not separate H1 from a correction |
| S4 Effect visible in nationally representative data | Sign depends on how the exposure measure is built | — | Does not discriminate |
| S5 Decline specific to AI-exposed occupations | Software 78.8 and support 82.3 down; care 124.3 and stock clerks 108.2 up. Pre-trends tested: care fails parallelism, stock clerks passes (0.7 pp/yr); on the passing control the trend break differs by −6.2 pp/yr against −9.6 naive | Yes — stock clerks had no 2021 hiring boom, so the differential mixes automation with a sector-specific correction | Consistent with H1; controls now validated, one discarded |
| S6 Postings recover, junior employment does not | Observed, but compares a flow with a stock at a lag of the same order | — | Does not discriminate |
| S7 Dynamics track AI capability | 78 percent of the decline complete before the one-hour threshold; change correlations −0.06 to +0.21 | — | Does not discriminate: an expectations channel and no effect are observationally equivalent here |
| S8 Seed activity rises, junior hiring does not | Seed flat while headline totals rise; deal counts unavailable | — | Not testable on open data |
| S9 AI cost per task rises | Cost per task falls by a factor of 22; tokens per task flat, on repository-issue tasks | — | Not supported — the token channel of H4 is saturated |
| S10 Review time per task rises | Review raises the cost of both sides of the comparison | — | Withdrawn — does not discriminate |

Two entries changed status in the course of this study and the reasons are recorded rather than absorbed. S1 was previously read as support for H1; measured on the hiring flow rather than the employment stock, its timing matches the rate cycle, and it no longer dismisses the cyclical account. S7 was previously recorded as reading against H1; because an expectations channel and the absence of an effect cannot be separated on these data, the framework's own rule — that a signal which cannot discriminate is retired rather than downgraded — applies to it as well. After both revisions no signal in the table separates structural displacement from an overhiring correction.

### L. Summary of hypotheses

**Table II. Hypotheses and evidence**

| Hypothesis | Evidence | Conclusion |
|---|---|---|
| H1 — structural displacement by AI | Two signals consistent (S2, S3), both also predicted by an overhiring correction; S1 splits by measure; S7 does not discriminate; no signal separates H1 from a correction | Consistent, not established |
| H2 — cyclical, reversing with the cycle | On the employment stock no recovery follows the easing; on the hiring flow the trough coincides with the rate and credit peaks and the recovery is nearly complete for every cohort; dot-com credit tightening of comparable magnitude | Not dismissed; the residual it fails to explain is the depth of the junior deficit, not its timing |
| H3 — small effect or reallocation | Age × exposure gradient present, contradicting the artefact reading; but occupation-wide totals fall far short of the payroll-panel decline, supporting the reallocation reading | Split: artefact reading not supported, reallocation reading supported |
| H4 — agentic inference economics | Tokens per task flat; cost per task down 22-fold on repository-issue tasks; no price crossover under symmetric review accounting; costs of production operation not measured | Token channel saturated; a reversal through the price channel the literature invokes is closed |

## Discussion

Four observations follow from the results, and each concerns the limits of what open data can settle.

The first is that the object under study was mis-specified at the outset, by this paper as much as by the literature it synthesizes. "The decline in junior developer employment" is, in nationally representative data, a decline among technology employers accompanied by growth elsewhere, with an occupation-wide total that falls far short of the payroll-panel figure and may not fall at all. The two sources conventionally used to establish the decline are both weighted toward the technology side of that split — one by construction, one plausibly by sample composition — and their agreement was therefore never the independent corroboration it appeared to be. This does not overturn the decline: among technology employers it is real and confirmed by three sources. It bounds the population to which the finding generalizes, and any policy or career inference drawn from the unqualified statement is drawing on a population the data do not cover.

The second concerns the identification boundary. The framework was constructed specifically to find a signal separating displacement from an overhiring correction, and it specified two candidates. The first failed because the episodes resemble each other more closely the more precisely the industry is defined. The second failed for a different and more instructive reason: the current episode's asymmetry is measured cleanly, but the historical comparison requires microdata from 2001–2002 whose cells contain 105 to 297 observations, giving a noise floor wider than the effect being sought. No amount of further work on open sources removes this, because the samples of that era were never collected at the required density. Compounding this, employer industry proxies simultaneously for where overhiring occurred and for where AI tooling was adopted first, so even unlimited precision would leave the two accounts confounded on this split. The honest conclusion is that attribution to artificial intelligence is beyond the resolution of the available evidence, and the value of the diagnostic exercise lies in locating that boundary precisely rather than in crossing it.

The third concerns the bridge to inference economics, which was the paper's most novel component and which returned a negative result. The price-based mechanism by which junior developers might return — agent costs rising until human labour becomes competitive again — is closed on every channel this study can examine. Tokens per task do not grow; cost per task falls by more than an order of magnitude; the token share of total task cost is already in single digits once human review is counted, so further deflation is inconsequential; and under symmetric accounting for review there is no configuration of plausible parameters in which a junior is cheaper. Two boundaries limit that result and are stated with it. The measurement rests on tasks representable as an isolated repository issue, which is the part of a junior's work most favourable to the agent, so the direction transfers but the magnitude does not. And the costs of running an agent in production — orchestration, integration, monitoring, compliance, the consequences of failure — enter only as a constant and have no public time series. What survives as a contribution is the demonstration that the token channel is exhausted, which matters because the displacement literature routinely reasons from the trajectory of inference prices, and that is the channel it reasons from. If a reversal occurs, it will proceed through non-price mechanisms: the Jevons effect, the experience-pipeline problem, complementarity, or a capability ceiling. Only the first of these has so far been given an observable trace, and that trace is contaminated by a bias operating in the same direction as the hypothesis.

The fourth concerns instrument-dependence as a recurring pattern rather than an incidental nuisance. It appears at every level of the study. The sign of the nationally representative test depends on how the exposure measure is constructed. The magnitude of the age-by-exposure gradient varies by a factor of nearly one and a half across normalization bases, a spread several times wider than sampling error. The aggregate employment result depends on whether population weights are applied. The token series depends on whether budget-capped runs are removed. A third of the apparent effect in the control-occupation comparison came from a control that fails its own pre-trend check.
 Most consequentially, the verdict on the cyclical hypothesis reverses between the employment stock and the hiring flow, two measures of the same phenomenon on the same administrative cells: the stock shows no response to the easing of rates, the flow shows a trough at the rate peak and a near-complete recovery. Neither measure is wrong, and the choice between them was, in the earlier version of this framework, made implicitly. In each case the reported quantity is a specification curve rather than a point estimate with a confidence interval, because a confidence interval would measure the smaller of the two uncertainties and thereby overstate precision. This is a methodological position, and it is one the underlying data force rather than one adopted for its own sake.

Several limitations bound the study as a whole. Survey microdata end in 2024, so the steepest phase of the decline is not yet observable in any nationally representative source; the next annual release is the single most informative future observation. The age proxy of 22–25, or 22–24 where the source dictates, is a coarse instrument for career stage. The European evidence rests on an age bucket of 15–24 and on four to five annual observations, and its country-level series are too noisy to read year by year. The agent trace series covers a single harness family over sixteen months and mixes falling token prices with a shift toward cheaper models. And the composition of the payroll panel over time remains unpublished, which is the single systematic risk that no amount of additional public data can address; it would be resolved by a data request to the publishing institution rather than by further collection.

## Conclusion

This paper assembled nine blocks of open data into a reproducible pipeline and applied a diagnostic framework in which each competing explanation of the post-2022 decline in junior software developer hiring is mapped to an observable signal.

Two findings are positive. The decline among technology employers is real and is confirmed by three independent sources, with the youngest cohort diverging from every older one and the divergence never closing. And an age-by-exposure gradient of approximately twenty points exists for the youngest cohort and decays to zero by age forty, which contradicts the reading of the phenomenon as a measurement artefact.

A third finding was expected to be positive and is not. Measured on the employment stock, junior employment fails to recover as rates fall and as credit availability normalizes, which was read as evidence against the cyclical account. Measured on the hiring flow — the variable that responds first, and which administrative records supply on the same cells — the trough falls in 2023Q3 for every age cohort simultaneously, coinciding to the quarter with the peak of the policy rate and of credit tightening, and the recovery by 2025Q2 is nearly complete for all of them. The stock continues to decline because it integrates a deeper inflow deficit accumulated in 2023 and 2024, not because displacement is occurring at the moment of observation. The cyclical explanation is therefore not dismissed; what it leaves unexplained is the depth of the junior deficit and the youngest cohort's weaker participation in the 2024 rebound, and neither of those separates it from the structural account.

Two findings reframe the question rather than answering it. In nationally representative occupation-by-industry microdata the occupation-wide total for ages 22–24 between 2022 and 2024 lies in a corridor from 92.9 to 101.6 across weighting choices — too wide to call flat, but far from the sixteen percent of the payroll panel — so the phenomenon is better described as a shift between employer types than as a contraction of the occupation. And the central open parameter of the cost-per-task bridge, recovered as a time series from public agent execution traces for the first time, shows no growth, while the observed cost per task falls twenty-two-fold — a figure that mixes falling token prices with a shift toward cheaper models, and that holds for tasks representable as an isolated repository issue rather than for a junior's work as a whole. Within that scope the price-based account of a reversal is closed.

The principal negative finding is reported as a result. Both candidate signals capable of separating structural displacement from a post-pandemic correction were built and both failed, the first because the episodes are alike under a precise industry definition and the second because the historical arm of the comparison cannot be measured at the required precision on data that exist. Attribution of the decline to artificial intelligence therefore lies beyond the resolution of open sources, and the contribution of the framework is to establish where that boundary falls rather than to claim a crossing of it.

Future work has three natural directions. The next annual release of nationally representative microdata will, for the first time, cover the steepest phase of the decline and will test whether the occupation-wide aggregate continues to diverge from the payroll panel. A request to the institution publishing the payroll panel for standard errors and for the time path of panel composition would resolve the one systematic risk that additional collection cannot. And the non-price mechanisms of reversal — the Jevons effect, complementarity, and the capability ceiling — remain without observable traces, which is now the binding constraint on the framework, since the token channel has been closed. A series for the cost of operating agents in production, were one to become available, would close the remaining price channel in either direction.

## References

1. Stanford Digital Economy Lab. Canaries Dashboard. https://digitaleconomy.stanford.edu/project/indicators/canaries-dashboard/
2. E. Brynjolfsson, B. Chandar, R. Chen. Canaries in the Coal Mine? Six Facts about the Recent Employment Effects of Artificial Intelligence, November 2025. https://digitaleconomy.stanford.edu/app/uploads/2025/11/CanariesintheCoalMine_Nov25.pdf
3. Stanford Digital Economy Lab. Canaries, Interest Rates, and Timing: More on Recent Drivers of Employment Changes for Young Workers, February 2026. https://digitaleconomy.stanford.edu/news/canaries-interest-rates-and-timinga-more-on-recent-drivers-of-employment-changes-for-young-workers
4. Stanford Digital Economy Lab. AI and Labor Markets: What We Know and Don't Know. https://digitaleconomy.stanford.edu/news/ai-and-labor-markets-what-we-know-and-dont-know
5. A. Humlum, E. Vestergaard. Still Waters, Rapid Currents: Early Labor Market Transformation under Generative AI. NBER Working Paper 33777, issued May 2025, revised March 2026. Circulated in an earlier version as "Large Language Models, Small Labor Market Effects". https://www.nber.org/papers/w33777 · https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5219933
6. J. Dominski, Y.S. Lee. Advancing AI Capabilities and Evolving Labor Outcomes. arXiv:2507.08244, submitted 11 July 2025. https://arxiv.org/abs/2507.08244
7. S. Eckhardt, N. Goldschlag. AI and Jobs: The Final Word (Until the Next One): Searching for Signs of Upheaval. Economic Innovation Group, August 2025. https://eig.org/wp-content/uploads/2025/08/EIG-AI-and-Jobs.pdf
8. US Census Bureau, LEHD. Quarterly Workforce Indicators, public-use files. https://lehd.ces.census.gov/data/qwi/ · schema: https://lehd.ces.census.gov/data/schema/latest/
9. IPUMS USA, University of Minnesota. American Community Survey and decennial census microdata. https://usa.ipums.org/
10. IPUMS CPS, University of Minnesota. Current Population Survey microdata. https://cps.ipums.org/
11. IPUMS Microdata Extract API, version 2. https://developer.ipums.org/docs/v2/apiprogram/
12. Eurostat. Employed persons by detailed economic activity (NACE Rev. 2 two-digit level), lfsa_egan22d. https://ec.europa.eu/eurostat/databrowser/view/lfsa_egan22d
13. Indeed Hiring Lab. Job Postings Tracker. https://github.com/hiring-lab/job_postings_tracker
14. Federal Reserve Bank of St. Louis, FRED. Software Development Job Postings on Indeed in the United States, IHLIDXUSTPSOFTDEVE. https://fred.stlouisfed.org/series/IHLIDXUSTPSOFTDEVE
15. Indeed Hiring Lab. AI and Job Postings: From Destruction to Creation?, 8 July 2026. https://www.hiringlab.org/2026/07/08/ai-and-job-postings-from-destruction-to-creation/
16. Federal Reserve Bank of St. Louis, FRED. Federal Funds Effective Rate, FEDFUNDS. https://fred.stlouisfed.org/series/FEDFUNDS
17. Federal Reserve Bank of St. Louis, FRED. Net Percentage of Domestic Banks Tightening Standards for Commercial and Industrial Loans to Large and Middle-Market Firms, DRTSCILM. https://fred.stlouisfed.org/series/DRTSCILM
18. Federal Reserve Bank of St. Louis, FRED. Net Percentage of Domestic Banks Tightening Standards for Commercial and Industrial Loans to Small Firms, DRTSCIS. https://fred.stlouisfed.org/series/DRTSCIS
19. Epoch AI. LLM Inference Price Trends. https://epoch.ai/data-insights/llm-inference-price-trends
20. Epoch AI. SWE-bench Verified benchmark series. https://epoch.ai/benchmarks/swe-bench-verified
21. METR. Measuring AI Ability to Complete Long Tasks, March 2025. https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/
22. Artificial Analysis. Coding Agents leaderboard. https://artificialanalysis.ai/agents/coding-agents
23. SWE-bench project. Leaderboard submissions and execution traces. https://github.com/SWE-bench/experiments
24. a16z. Welcome to LLMflation: LLM Inference Cost Trends. https://a16z.com/llmflation-llm-inference-cost/
25. Gartner. Press release, 25 March 2026, on the cost of inference for trillion-parameter models by 2030. https://www.gartner.com/en/newsroom/press-releases/2026-03-25-gartner-predicts-that-by-2030-performing-inference-on-an-llm-with-1-trillion-parameters-will-cost-genai-providers-over-90-percent-less-than-in-2025
26. Stack Overflow. Annual Developer Survey, public datasets. https://survey.stackoverflow.co/2025/
27. Hacker News search API (Algolia). https://hn.algolia.com/api
