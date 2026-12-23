# GP same-day appointments × online consultation panel — build notes

Built 6 July 2026. Companion to amcunningham/gp-oc-dashboard (cross-sectional Feb 2026 analyses).

## Files

- `panel_merged.csv` — practice × month panel, Mar 2023 – May 2026 (FE analysis window Apr 2023 – Mar 2026 where OC data exists). ~223,700 practice-months, 6,376 practices.
- `gpad_agg/gpad_<release>.csv` — per-release GPAD aggregates (intermediate).
- `panel_oc.csv` — OC submissions panel, Apr 2023 – Mar 2026 (from Oct 2024 + Mar 2026 releases; Mar 2026 preferred where months overlap).
- `agg_duck2.py` (in /tmp of sandbox; logic reproduced in repo notes) — DuckDB aggregation of GPAD Practice_Level_Crosstab CSVs.

## Panel columns

month, gp_code, total, same_day, next_day, book_unknown, gp, gp_same_day, f2f, phone, online, dna, attended (GPAD counts); supplier, oc_total, oc_clinical, oc_admin, oc_rate_1k, list_size, oc_capability, oc_usage (OC publication); imd_score, imd_quintile (repo practice_imd.csv); oc_tertile_feb26, region (repo full_oc_tertiles.csv); same_day_pct, gp_same_day_pct (derived).

## Sources

- GPAD: Appointments in General Practice, practice-level crosstabs, 13 releases May 2023 → May 2026 (each carries 3 months). NHS England Digital.
- OC: Submissions via Online Consultation Systems in General Practice, Oct 2024 release (Apr 2023–Oct 2024) + Mar 2026 release (Sep 2024–Mar 2026).

## CORRECTION (29 Sep 2026): GPAD exposure window realigned to GPPS 2026; audit 9 Oct 2026

**What was wrong.** `ingest_gpps2026.py` merged the GPPS 2026 outcomes (fieldwork January–April
2026) onto a base cross-section whose GPAD block had been frozen at April 2024–March 2025. The
operational exposures in `xsec_master_2026` were therefore a year out of step with the outcomes
they were modelled against.

**What changed.** `scripts/refresh_gpad_2526.py` recalculated the GPAD-derived fields from
`panel_merged.parquet` and `waits_panel.parquet` for **April 2025–March 2026**: same-day,
telephone, face-to-face and DNA shares; appointment volume and appointments per 1,000; GP/other
same-day and 15+-day shares; wait bands; `list_size`, `log_list`, `size_q`; per-10k workforce
rates (March 2025 FTEs over the refreshed list); `merged_recent`, `high80`.
`sd_share_prior_year` is April 2024–March 2025 and `max_jump` spans April 2024–March 2026.
Unchanged: raw workforce FTEs (March 2025), `oc_rate_12m` (April 2024–March 2025), all GPPS
fields, IMD, clinical, prescribing, geography and closure/merger flags. Practices with fewer than
12 GPAD months in the window keep their row with the whole GPAD block missing; partial years are
not annualised. Coverage: 6,007 practices, 5,994 complete, 13 newly missing (B81042, D81085,
D82004, G82809, G85020, G85047, G85084, G85711, K82049, M84043, N83045, Y02321, Y02933).
The refreshed file was promoted over the canonical `xsec_master_2026.{csv,parquet}` in commit
7511e60 (merged via PR #1); PR #2 removed the intermediate and backup files and added
safeguards to `ingest_gpps2026.py`, which now writes only a candidate file.

**Consequence.** The positive association between appointment volume and patient experience
reported before the correction does not survive. In the combined all-practices model (n≈5,912)
the coefficients for appointments per 1,000 patients per month became −0.05 (overall
experience, Q32), −0.13 (most recent contact, Q16) and +0.31 (phone ease, Q1), none
statistically significant (p = 0.77, 0.43, 0.16); previously +0.32, +0.27, +0.70. Other
coefficients moved by 0.05–0.20 points without changing the overall pattern. Before/after
estimates: `data/predictors_rerun_{before,after}_refresh.csv`; write-up: `predictors.html`.

**Audit of the practice lookup (9 Oct 2026).**
- Confirmed correct: `mypractice.html` and `explore.html` load the canonical
  `xsec_master_2026.parquet`, which is byte-identical to the refresh output. An independent
  recomputation from `panel_merged.parquet` matched `appts_12m`, `same_day_pct_12m` and
  `f2f_pct_12m` for all 5,994 complete practices in the April 2025–March 2026 window and for
  none in the April 2024–March 2025 window. Non-GPAD columns are identical to the
  pre-correction file; the CSV twin matches the parquet.
- Confirmed error, fixed: `data/xsec_supplement.csv` (159 practices served on the lookup's
  reduced page) still carried April 2024–March 2025 `sd_share` and appointment counts, so those
  practices were compared with peers on the new window. `scripts/refresh_supplement_gpad_2526.py`
  realigns `list_size`, `appts_percap`, `sd_share` and `gp_per10k` with the same rules. 128
  practices have 12 months in the window; missing values rise from 18 to 31 (`list_size`), 21 to
  31 (`appts_percap`, `sd_share`) and 39 to 45 (`gp_per10k`). All other cells are unchanged.
- Confirmed description errors, fixed: the lookup labelled the fallback list size a "2024/25
  average" and described appointments per 1,000 as "from May 2026"; both are now the April
  2025–March 2026 average. `explore.html` schema text and source label and `README.md` described
  the old window.
- Not yet re-run (may be affected; not established): analyses run before 29 Sep that take
  GPAD-derived controls (`list_size`, `log_list`, per-10k workforce rates) from the cross-section:
  `did_anima.py`, `f2f_increasers.py`, `icl_cascade.py` (results dated 20 Jul) and the
  13 Aug `change_model_2526.py` rerun. These use the fields as covariates, so shifts are likely
  small, but their reported estimates predate the correction.

## CORRECTION (6 Jul 2026, evening build)

An interrupted unzip truncated the Mar-2026 OC north-regions file in the first build, dropping
~60k practice-months (region×month chunks, mostly northern practices in recent months). All
figures below are from the corrected rebuild. Adoption landscape (corrected): Apr 2023 —
4,857/6,361 practices (76%) already had OC capability, 4,537 some use, 1,871 at ≥20/1k;
Mar 2026 — 6,099/6,143 (99%) capability, 6,023 any use, 4,834 at ≥20/1k. The event-study
"adopters" (n=2,202; 1,627 with ≥6 months pre+post) are only practices crossing a strict
low(<5/1k)→high(>20/1k) threshold WITHIN the window — most practices adopted before Apr 2023
and cannot appear as events.

Corrected headline numbers: two-way FE β = 0.0060 (SE 0.0009). Event study: pooled bump +0.5pp
at k=0 fading by ~k=+11, same pre-trend. Supplier split (mean of k=+6..+12 vs k=−1):
Accurx (n=669) +0.6pp, flat pre-trend; TPP/SystmConnect (n=148) +2.4pp sustained, steep
pre-trend from −6.5pp; eConsult (n=102) ~0, noisy.

## First results (prototype, 6 Jul 2026 — superseded by correction above; qualitative story unchanged)

Sample: practice-months with OC data and ≥200 appointments; n = 164,130; 6,305 practices.

- Two-way fixed effects (practice + month FE, SEs clustered by practice):
  same_day_pct on oc_rate_per_1k → **β = 0.0048 (SE 0.0010, p < 0.001)**.
  i.e. +100 submissions/1,000 patients/month ≈ +0.5 pp same-day. Median within-practice
  SD of OC rate is 16.6/1k → typical OC variation shifts same-day % by ~0.08 pp. Effectively nil.
- Pooled (month FE only, no practice FE): β = 0.0124 — the between-practice association is ~2.6× the
  within-practice one, and still modest.
- Interpretation: cross-sectional differences in same-day provision are a property of the practice's
  access model, not driven by changes in OC volume. Consistent with OC being usable for advance
  booking as much as same-day triage.

## Event-study feasibility

- 1,335 practices show a low→high OC adoption event (3-month max <5/1k → 3-month min >20/1k).
- 4,211 practices record >1 supplier over the period (check: supplier field may reflect multiple
  concurrent systems, not a clean switch).

## Known caveats

- GPAD is official statistics *in development*: no national data-entry standards; time-from-booking
  partly reflects slot configuration (same-day share reflects booking configuration and recording, not experienced speed (r~-0.1 with GPPS Q20); WHY they diverge is not established - recording/triage-logging and capacity differences are plausible but undemonstrated; NB triage/OC use does NOT imply same-day dominance (see OC findings; Exeter examples)).
- October same-day % dips every year (flu/COVID clinics booked in advance inflate denominator) —
  month FE absorbs national seasonality but not practice-specific vaccination volume.
  Consider excluding "Planned Vaccination" national category in a sensitivity build.
- Practice-level GPAD only from Oct 2022; pre-COVID comparison must use sub-ICB geography.
- OC participation is voluntary; ~73% of practice-months have OC data, growing over time —
  selection into the OC collection is itself non-random.
- Practice mergers: gp_code panel is unbalanced (6,373 → 6,139 practices); no successor-code
  handling yet (ODS epraccur/successor file needed).
- From 2026/27 the contract requirement to record clinically urgent same-day care will change
  recording behaviour — treat Apr 2026+ as a separate regime.

## Cross-sectional models (added 6 Jul 2026, evening)

Dataset `xsec_2025.csv` / `xsec_model_data.csv`: one row per practice. Exposure = same-day %
averaged Apr 2024–Mar 2025 (12m to end of GPPS 2025 fieldwork). Linked: GPPS 2025 practice
weighted CSV (gp-patient.co.uk) — `overallexp.pcteval` (satisfaction) and
`localgpservicesprefhpsee.pcteval` (continuity: % seeing/speaking to preferred HCP);
GP Workforce Mar 2025 practice high-level CSV (FTE by staff group per 10k);
NHS Payments 2024/25 practice CSV (rurality, dispensing); merger proxy = any month-on-month
list-size jump >15% during Apr 2023–Mar 2025 (n=150). GPPS sentinel codes (<0, e.g. −97
suppressed) set to missing. GPPS models weighted by responses, robust (HC1) SEs, region dummies.

A. Predictors of same-day % (n=6,007, R²=0.067): deprivation +0.12pp/IMD point; rural −1.6pp;
log list +1.1; GP FTE/10k +0.10; nurse FTE/10k −0.22; recent merger −2.0pp; OC rate +0.016.
Low R² = structure/demographics explain little; access model looks like a practice choice.

B. Satisfaction ~ same-day %: unadjusted −0.096 (p=1e−12) → adjusted −0.032 (p=0.011).
10pp more same-day ≈ −0.3pp satisfaction. The published negative association largely reflects
confounding (size, deprivation); the residual effect is trivial.

C. Continuity ~ same-day %: unadjusted −0.236 → adjusted −0.147 (p=7e−15).
10pp more same-day ≈ −1.5pp continuity. Robust but modest. Continuity's dominant predictor is
practice size (−11.7 per log unit; small-vs-large quartile means 50.4% vs 34.3%); deprivation
−0.25/point; dispensing practices +4.8pp.

## Change models 2024→2025 (added 6 Jul 2026, late)

GPPS 2024 practice weighted CSV pulled (identical variable names to 2025; the 2023 wave used the
pre-redesign questionnaire and is NOT comparable for these measures — only 2024→2025 change
possible). `change_2024_2025.csv`, n=5,994. Exposure change: same-day % (Apr23–Mar24) →
(Apr24–Mar25), SD of change 5.3pp. Weighted by min(responses), HC1 SEs, region + covariates.

- Δsatisfaction ~ Δsame-day: +0.027 (p=0.21) — null.
- Δcontinuity ~ Δsame-day: −0.011 (p=0.77) — null.
- ΔOC rate predicts neither.

Read with the cross-section: the continuity–same-day association (−0.15) does not appear in
1-year within-practice changes. Candidate explanations: stable confounding (access model proxies
stable practice traits), effects too slow for a 1-year window, and attenuation from GPPS
practice-level sampling noise in difference scores. A 2026-wave extension (fieldwork Jan–Mar
2026, due ~Jul 2026) would give a 3-wave panel and better power.

## Analytic framework note (per AMC)

Cancer detection is an OUTCOME of the access model, not a predictor of same-day %. Framework:
predictors/structure (rurality, deprivation, list size, staffing mix, recent merger, OC/CBT
tooling) → access model (same-day %, triage, mode mix) → outcomes (satisfaction, continuity,
cancer detection/TWW conversion via Fingertips, potentially A&E attendance).

## Cancer outcomes + mode/volume (added 6 Jul 2026, late)

Fingertips (API, GP practice level, 2024/25): 91347 detection rate (% new cancers via USC
referral), 91845 conversion rate (% USC referrals → cancer), 91882 USC referral crude rate.
File `xsec_with_cancer.csv`. Weighted by indicator denominator, HC1, full controls as before.

- Detection rate (mean 52.7%): unadj −0.047 (p=9e−5) → adj −0.012 (p=0.29). NULL after controls.
- Conversion rate (mean 6.1%): unadj −0.027 → adj −0.0056 (p=0.023). 10pp same-day ≈ −0.06pp. Trivial.
- USC referral rate: unadj −13/100k → adj −3.2 (p=0.11). Null.
Raw negative associations are confounding (deprived/urban practices do more same-day and have
lower CDR). No evidence same-day access models help or harm cancer detection.

Mode & volume vs same-day % (cross-section, adjusted):
- phone share +0.146 per pp (r=+0.20); F2F share −0.214 per pp (r=−0.29) — same-day models are
  more telephone-based.
- consultation volume: +0.026pp same-day per appt/1k/mo (r=+0.20) — higher-volume practices do
  more same-day (or same-day capacity enables volume).
- DNA rate: strongly negative (adj −1.56 same-day pp per DNA pp; r=−0.12) — same-day models have
  fewer DNAs, plausibly mechanical (less time to forget).

## Wait-band (longer timescale) analyses (added 7 Jul 2026)

Re-aggregated all 13 GPAD releases with full booking-interval bands → `waits_agg/waits_<REL>.csv`,
39 continuous months 2023-03 → 2026-05. Cross-section `xsec_waits.csv` (12m to Mar 2025, n=6,007).

National trend (chart `wait_bands_trend.png`): polarisation. Same-day 43.2%→44.9%; >14-day waits
16.6%→18.3%; the 1–7-day middle squeezed (27.1%→23.7%). Practice-level corr(same-day %, 15+day %)
= −0.50.

Determinants of % waits 15+ days (R²=0.245 — far more structurally determined than same-day's
0.067): rural +2.0pp; log list +2.0; affluent (IMD −0.16/point); nurse FTE/10k +0.22;
recent merger −0.7; dispensing +0.7. Long-wait practices = rural, affluent, larger, nurse-heavy —
the booked-ahead model.

GPPS outcomes with BOTH extremes in the model (reference = 1–14 day middle):
- Continuity: same-day −0.205 (p=1e−20) AND 15+day −0.153 (p=2e−7) — both extremes worse than
  the middle. Continuity is highest where care is booked days-to-2-weeks ahead.
- Satisfaction: same-day −0.039 (p=0.007), 15+day −0.020 (p=0.29 ns).
Decile table: raw continuity falls monotonically with same-day % (47.3%→37.5% across deciles)
but deciles conflate falling long-wait share; the joint model separates the two.

## GP vs other-staff wait mix (added 7 Jul 2026)

Files: `gp_vs_other_waits_trend.csv` (national monthly), `xsec_gp_vs_other.csv` (12m to Mar-25).

National: GP appointments are majority same-day (55.4%→56.5%, stable) with ~12% at 15+ days
(stable). Other-staff appointments drive the national polarisation: same-day 31.9%→35.4% AND
15+ days 21.2%→23.3%. GPs do today's work; nurses/DPC hold the booked-ahead book.

GPPS outcomes with staff-specific wait mixes + GP share of appointments (n=6,000, weighted, HC1):
- Continuity: GP same-day −0.145 (p=6e−20); GP 15+ null; other-staff 15+ −0.128 (p=8e−7);
  GP share of all appointments +0.192 (p=5e−18). The continuity cost of same-day models lives
  specifically in the GP appointment mix; GP-delivered share is the strongest positive predictor.
- Satisfaction: GP 15+ POSITIVE +0.049 (p=0.004) — booked-ahead GP care associates with higher
  satisfaction; other-staff 15+ negative −0.046; GP share +0.083 (p=7e−8).

## No-booking cohort + QOF (added 7 Jul 2026)

Cohort: GP same-day % (12m to Mar-25) ≥80% → 332–342 practices (5.5%); ≥90% → 43; ≥70% → 17%.
Persistent trait: 163/342 at ≥80% in all three years; gp_sd correlates 0.77 two years apart.
Profile vs rest: smaller, more deprived (IMD 28 v 23), urban, Midlands/London-heavy, phone-heavy,
other-staff appts also more same-day. Unadjusted continuity −2.7pp, satisfaction −3.0pp.

QOF (Fingertips ind. 295, % points achieved, 2024/25, mean 93.9, ceiling-skewed): NULL on all
specifications. gp_sd continuous +0.0004 (p=0.92); high80 cohort +0.01pp (p=0.96); OR for
bottom-quartile QOF 0.89 (p=0.39). Raw 1pp gap (93.0 v 94.0) is entirely composition. QOF is
delivered via recall/booked systems regardless of access model. Caveats: ceiling effects,
personalised-care adjustments, partial income protection in recent years compress variation;
domain-level QOF might still differ. File `xsec_qof.csv`.

## Cancer emergency admissions (added 7 Jul 2026)

Fingertips 91355 (NDRS): emergency admissions WITH cancer, crude rate/100k registered, practice
level, 2024/25 (mean 522). NOTE: measures any emergency admission of a cancer patient — mixes
route-to-diagnosis with crisis care of known cancer; NOT the same as % diagnosed via emergency
presentation (now available: see 2026-12-14 note below). Added % 65+ (workforce census age bands) as
control — dominates (β≈20/100k per pp, model R²=0.48). File `xsec_cancer_em.csv`.

- GP same-day % : full model −0.36/100k per pp (p=0.03) — 10pp more GP same-day ≈ −3.6/100k
  (~0.7% of mean). Borderline, slightly favourable to same-day access; treat as null-to-marginal.
- No-booking cohort (high80): null (−3.8, p=0.71).
No evidence same-day-dominant models increase cancer emergency admissions.

General ED attendance/admissions NOT published below sub-ICB (patient side) / provider (hospital
side); ECDS holds GP_PRACTICE_CODE_TRACED so practice tabulations need DARS, OpenSAFELY, or CPRD.

## 2026-12-14: continuity and emergency presentation of cancer (Joyce et al. 2021 replicated; not for the A&E analysis)

Placed with the July cancer sections. Not pertinent to the A&E question (it concerns route to cancer diagnosis, not attendance volume), so kept here only.
Joyce et al. 2021, J Public Health, doi:10.1093/pubmed/fdaa142 (practice level, England 2017/18).

Correction to the note above: Fingertips now publishes practice-level counts of cancers diagnosed via emergency
presentation (and other routes), 2024/25 (`data/fingertips_cancer_emergency_practice.csv`).
Script: `scripts/cancer_emergency_presentation_continuity.py`.

- 5,951 practices (≥5 cases), ~327,600 new cancers; 17.0% diagnosed via emergency presentation.
- By fifth of GPPS 2025 continuity (lowest to highest): 17.7%, 17.6%, 17.0%, 16.5%, 15.9%. GPPS 2026: 17.8% to 15.9%.
- Quasi-binomial GLM (Pearson scale ~1.28), OR per 10pp continuity:
  unadjusted 0.974 (0.967–0.980); adjusted for IMD, % 65+, log list size, rurality 0.984 (0.977–0.990);
  GPPS 2026 0.986 (0.979–0.992); 3-year mean 0.978 (0.970–0.985).
- Adding overall experience of contacting the practice (GPPS Q16, `access_satisfaction`): continuity 0.998
  (0.990–1.006); contact experience 0.966 (0.958–0.974) per 10pp. Correlation with continuity r = 0.64. Q16 may
  partly reflect getting the preferred clinician (a mediator), so this adjustment may remove part of the
  continuity effect; it does not show continuity adds nothing.
- Waiting-time measures (GPPS 2025, each per 10pp, alongside continuity and the base covariates):
  - same-day appointment (Q20, `pt_same_day`): 1.010 (0.995–1.026); continuity 0.983 (0.977–0.990)
  - felt they waited too long (Q21, `wait_too_long`): 1.020 (1.011–1.030); continuity 0.990 (0.983–0.997)
    (r = −0.49 with continuity)
  - immediate next step after contact (Q13, `nextstep_immediate`): 1.005 (0.998–1.012); continuity 0.983 (0.976–0.990)
  - both Q20 and Q21: continuity 0.989 (0.982–0.996); same-day 1.017 (1.002–1.033); waited too long 1.022 (1.013–1.032)
  Speed of being seen is not associated with fewer emergency presentations (same-day slightly higher in the joint model); the continuity association is not
  explained by it. Feeling the wait was too long is associated, and attenuates continuity by about a third.
- Caveats: ecological, cross-sectional; GPPS continuity noisy (year-to-year r ~0.65), which attenuates.
- Trust (GPPS Q28, "Did you have confidence and trust in the healthcare professional?" at the last appointment;
  extract `data/gpps_trust_practice.csv` from the GPPS 2025 and 2026 practice files, gp-patient.co.uk).
  `trust_def` = % "Yes, definitely" (mean 64.4%, SD 10.5); `trust_any` = % any yes (mean 92.6%, ceiling).
  Correlations of trust_def with continuity 0.57, contact experience 0.74, overall satisfaction 0.80, waited too long −0.61.
  - EP share by fifth of trust_def 2025 (lowest to highest): 18.4%, 18.0%, 16.8%, 16.1%, 15.8% (mean IMD 27.4 to 19.3).
  - OR per 10pp, adjusted for base covariates: trust_def 2025 0.955 (0.945–0.966); trust_def 2026 0.963 (0.953–0.974);
    trust_any 2025 0.910 (0.888–0.931).
  - With continuity: trust_def 0.958 (0.946–0.971), continuity 0.996 (0.989–1.004).
  - + waited too long: trust_def 0.964 (0.951–0.978), continuity 0.997, waited too long 1.009 (0.999–1.019).
  - + contact experience: trust_def 0.973 (0.957–0.988), contact experience 0.980 (0.968–0.992), continuity 1.001.
  Trust is the strongest and most robust association tested; with it in the model, continuity adds nothing,
  consistent with continuity working partly through trust (the two cannot be separated at practice level).
  Caveat: trust correlates 0.80 with overall satisfaction, so it may partly be a general "well-regarded practice"
  signal; survey respondents are mostly not the patients later diagnosed with cancer.

## Critique: Jamieson, Gravelle & Santos (Health Policy 2025) — avoidable ED attendance (added 7 Jul 2026, per AMC)

Paper: 10.16M adult attendances, 144 Type 1 EDs, 2018/19 HES A&E (NOT ECDS), attendance-level
LPM/logit with ED fixed effects. Exposures include GPPS patient-reported "can book same-day"
(NOT GPAD). Finding: higher same-day proportion → attendance less likely avoidable.

AMC's critique (confirmed from deposited full text): both avoidability definitions are partly
DISPOSITION-BASED — admission ⇒ not avoidable (Disposal domain), ambulance arrival ⇒ urgent,
NHS definition also requires discharge home/GP + only minor treatments/investigations.
Consequences:
1. Circularity via ED behaviour: admission/investigation thresholds vary by bed pressure,
   4-hour-target management, and patient type. Older/deprived patients admitted at lower
   thresholds ⇒ mechanically "unavoidable" — their demographic gradients are partly artefact.
   ED fixed effects absorb between-ED threshold differences only, not within-ED differential
   handling.
2. Exposure can reach outcome through the wrong path: poor practice access → later, sicker
   presentation → admission → classified unavoidable → practice looks BETTER. Direction of
   bias on the same-day association is indeterminate.
3. Fragility: kappa between their own two definitions = 0.44.

Openings for our work / a York approach: (a) rates, not conditional-on-attendance shares;
(b) GPAD supply-side access measures vs their GPPS perception measure; (c) ECDS chief-complaint
data would allow a PROSPECTIVE avoidability definition (they name this as future work);
(d) GP clinical input on triage-recording artefacts. Pitch = complementary collaboration,
not correction.

## Perception vs supply + GPPS access-experience variables (added 7 Jul 2026)

Files `perception_vs_supply.csv`, `gpps_access_experience.csv`; questionnaire reference
`GPPS_2025_questions.md` + PDF. Key measurement finding: patient-experienced same-day
(Q20 lastgpapptwhen_1, mean 52%) correlates −0.10 with GPAD same-day SHARE and only +0.05 with
per-capita same-day supply; +0.18 with total appts per capita. share = percap/total, so the
three measures are near-collinear; clean spec = share + total capacity.

Clean spec results (z-outcome ~ z_share + z_capacity + controls, weighted, HC1, n≈6,000):
outcome              share      capacity
pt same-day (Q20)    −0.149***  +0.181***
wait too long (Q21)  −0.246***  −0.045**
next step immediate  −0.204***  −0.128***
contact fail (Q12)   +0.047***  −0.138***
phone failed (Q11)   +0.034*    −0.082***
A&E after fail (Q15_8, among failed) −0.034*  +0.004
A&E after fail, population approx    −0.015   −0.070***

Reading: CAPACITY protects — fewer failed contacts, fewer A&E fallbacks, more experienced
same-day. CONFIGURATION (high same-day share) conditionally reduces experienced same-day and
raises "come back tomorrow" contact failure (rationing signature) — BUT strongly reduces
"waited too long" among those seen. Tension between Q20 and Q21 worth exploring (expectation
management by triage systems? conditional-on-appointment speed?).
Policy point: the GPAD same-day % metric (2026/27 contract) tracks configuration, not the
capacity that actually predicts patient-experienced access and A&E avoidance.
NB: gpcontactoutcome = Q11 (phone outcome); gpcontacthandlerequest = Q14 (corrected mapping).

## Remaining covariates linked: ethnicity + ODS-validated mergers (added 7 Jul 2026)

Ethnicity: GPPS dv_ethnicityband_1 (White) → nonwhite % (survey respondents; skews older —
caveat). Mean 24.6%. Independently predicts lower continuity (−0.050/pp, p=2e−5) and
satisfaction (−0.056/pp, p=2e−11), partially attenuating IMD. Same-day coefficients survive
(continuity −0.141, satisfaction −0.026).

Mergers: ODS succ file useless for practices (44 practice rows ever). Built from epraccur
closures instead: 703 org closures Apr23–Mar26, 190 were practices seen in OC data with a PCN.
Flags: closure_exposed = same-PCN practice within ±2 months of a closure (n=212 in analysis
set); merger_recipient = closure_exposed AND ≥5% list jump (n=7 — tiny). Results:
closure_exposed → satisfaction −2.1pp (p=0.016), continuity −2.2pp (p=0.06);
merger_recipient → continuity −12.5pp (p=0.03) but n=7, fragile. The old 15%-jump proxy
(n=150) goes null once these are included — it was mostly noise (boundary/registration churn).
Local practice closure looks like a real patient-experience shock; needs the full closure list
(many closures absent from OC data) for a proper estimate.

## Workload / case-mix and prescribing (added 7 Jul 2026)

Sources: Fingertips 241 diabetes QOF prevalence (2024/25 via parent_area_type=66; mean 8.3%);
NHSBSA EPD API (datastore_search_sql, EPD_202503): antibacterial items (BNF 0501) and total
items per practice, Mar 2025. File `xsec_workload_rx.csv`. NB OpenPrescribing API is behind
Cloudflare — NHSBSA open-data API is the scriptable route.

Case-mix → access model: diabetes prevalence and items/patient strongly predict CAPACITY
(appts per capita: dm_prev +10.0/pp, items/pt +56.8, R²=0.30 — provision tracks need) but NOT
same-day SHARE (dm_prev p=0.63; R² unchanged at 0.06). Configuration is a choice; capacity is
need-driven.

Antibiotics (items/1k/month, age-adjusted with %65+, diabetes prevalence controlled; crude —
no STAR-PU): capacity +0.119*** (more consultations → more scripts, expected); same-day share
+0.080*** (10pp share ≈ +0.9% of mean — small but real: same-day-dominant models prescribe
slightly more abx); phone share −0.031** (remote-heavy practices prescribe slightly FEWER —
against the 'remote consulting drives antibiotics' concern). Caveat: prescription month
attribution, no STAR-PU, single month.

## GP staffing and cancer detection (added 7 Jul 2026, evening)

Direct model (prompted by explorer testing): cdr ~ gp_per10k + nurse_per10k + dpc_per10k +
IMD + %65+ + log list + rural + region (n~6,000, HC1). Raw corr 0.094 (negligible-to-weak).
Adjusted: GP FTE/10k +0.081pp detection (p=0.005) - SURVIVES adjustment, unlike the same-day
share associations; nurse staffing null (-0.098, p=0.17). Going from 9 to 15 GP FTE/10k ~
+0.5pp on mean CDR 52.7%. Fits the recurring pattern: GP-delivered care shows small positive
associations (satisfaction, continuity, detection) where nurse/DPC staffing does not.

## Nurse staffing and cancer pathway measures (added 7 Jul 2026, evening)

Raw corr nurse FTE/10k vs TWW conversion = +0.27, vs referral rate +0.17. Both collapse with
adjustment (conv: +0.012, p=0.26; ref_rate: -10.0, p=0.08). Mechanism is age confounding:
nurse-heavy practices serve older lists (r=0.36 with %65+), and %65+ correlates 0.57 with
conversion (older patients' urgent referrals are more often cancer). Nurse staffing also null
for detection rate. Contrast: GP staffing vs detection survives adjustment (+0.081, p=0.005).

## Method note: the explorer as a hypothesis-generating loop (added 7 Jul 2026)

The NL-to-SQL explorer (explore.html) has functioned as more than an access layer. The working
loop during development: the tool surfaces a raw association -> a clinically-informed reader
challenges it (wrong variable, wrong frame, confounding suspected) -> the adjusted model is run
-> the result is added to these notes and to the tool's grounding summary -> both the query and
narrative routes of the tool improve. Three findings in these notes (GP staffing vs detection;
nurse staffing vs conversion = age confounding; capacity vs configuration glossary) originated
as explorer questions. Failure modes observed and fixed during testing are documented in the
prompt design: nulls spun as support, findings transplanted across exposure-outcome pairs,
variables misdefined by guess, units guessed, direction left ambiguous. The general lesson:
LLM interfaces over health data need (a) visible, editable SQL; (b) a grounding summary of
adjusted findings scoped to exact exposure-outcome pairs; (c) an independent second route
(notes-based) that can audit the first; (d) a sceptical domain expert in the loop.

## Covariate linkage status (all planned covariates now linked)

- Rural/urban: ONS Rural-Urban Classification via practice postcode (epraccur → LSOA → RUC).
- Staffing: GP Workforce practice-level monthly (FTE GP/nurse/DPC per 1,000).
- Mergers/closures: ODS epraccur close dates + successor organisation file.
- Satisfaction: GPPS practice-level (annual) — overall experience, access items.
- Fingertips: ethnicity of practice population, cancer detection (TWW conversion/detection rates) —
  annual, practice-level, via fingertips API.

# ============================================================
# SESSION 3 FINDINGS (added 8 Jul 2026, evening block)
# Written retrospectively; every result below was prompted by
# AMC's questions and survived her adversarial review.
# SAMPLE LEDGER (applies throughout): "full sample" = ~6,000
# practices with GPPS 2025 (gpps_n>=50 where survey outcomes
# used); "CBT sample" = ~3,970 practices also reporting cloud
# telephony (larger, less deprived [-0.4 SD], more southern,
# heavier OC [+0.4 SD]; access-model variables representative).
# Anything involving rush shapes, call volumes or answer rates
# is CBT-sample only.
# ============================================================

## 3.1 Satisfaction anatomy (full sample)

New columns: access_satisfaction (GPPS Q16, % good experience of
contacting the practice, mean 71.8) and phone_easy (Q1, % easy to
get through by phone). Q32 overall satisfaction correlates:
Q16 +0.90, phone ease +0.78, waited-too-long -0.71, contact
failure -0.68, continuity +0.60, experienced same-day (Q20) +0.32
[all same-survey; shared-source inflation, ordering robust].
Cross-source (uninflated): GP FTE/10k +0.27, appts per capita
+0.16, GP-delivered share +0.10, same-day share -0.10.
Q16 itself: phone ease +0.87, Q20 +0.31, capacity +0.13, share
-0.10. Reading: overall satisfaction is dominated by access
experience, then continuity; configuration irrelevant; of hard
measures GP staffing leads. NB Q20 is a behavioural report (last
appt was same-day), NOT access satisfaction - distinct constructs
(AMC point); Q16 is the purpose-built access-satisfaction item.

## 3.2 The two 8am rushes vs experience (CBT sample)

Phone-rush concentration (rush_pct, % of weekday calls 8-10am)
is UNRELATED to satisfaction measures (+0.03..+0.07). OC-rush
concentration (oc_rush_pct) is negative throughout: raw -0.21
satisfaction, -0.25 access satisfaction, -0.31 phone ease.
Population-adjusted (IMD, age, ethnicity, rurality, size, region
- deliberately EXCLUDING downstream access-model variables per
over-adjustment risk, AMC): -2.3 / -3.2 / -5.3 pp per SD, all
p<0.001; adding capacity changes nothing; adding OC VOLUME to the
model: volume null on satisfaction and access satisfaction (mild
negative on phone ease only, -1.4/SD), rush shape keeps full
effect. THE PENALTY FOLLOWS THE SHAPE OF INTAKE, NOT THE TOOL OR
THE VOLUME.

Mechanism candidates tested:
- Platform caps: morning concentration is near-identical across
  recorded suppliers (34-37%) -> not a platform default; but ALL
  platforms can be closed at capacity (AMC), so practice-
  configured windows remain candidate. Discriminating test
  proposed: code practices' published OC opening hours from their
  websites vs oc_rush_pct.
- Under-capacity: oc_rush_pct is orthogonal to every supply and
  demand observable (GP FTE +0.02, capacity +0.07, calls -0.07,
  dm_prev +0.07, IMD 0.00) -> looks like intake DESIGN/behaviour,
  not resourcing. BUT see 3.6: the under-capacity reading is
  vindicated for the rush's toxic OUTPUT (deflection), which IS
  resource- and need-patterned.
- Allocation rule: BOTH rushes carry the same provision
  signature - same-day allocation models (gp same-day share
  ~+0.20 each; null vs volume/staffing/booked-ahead). AMC
  formulation adopted: where today's care is allocated today,
  early submission is RATIONAL; the perception "get in early or
  miss out" tracks the allocation rule, not scarcity.

## 3.3 Resolution timing (Q13; CBT sample; NB Q13 is asked only
of respondents who GOT a next step - the race's losers are
routed past it to Q15)

"Knew next step there and then": phone rush +0.28 (adjusted
+1.2/SD) - the phone race resolves instantly; OC rush -0.22
(-2.0/SD); OC VOLUME -0.66 raw / -9.1pp per SD - the largest
activity correlation in the project, but largely definitional
(forms are asynchronous). Full Q13 distribution: OC volume's
loss of "there and then" reappears almost entirely as "later the
SAME day" (+0.63), modest leakage to next-day (+0.31). OC-rush
practices' same-day resolution (cat 1+2) is +0.08 - normal.
So: OC limbo is hours not days and is NOT the harm (volume is
satisfaction-null); the OC-rush harm is not slow verdicts but
MORE OUTRIGHT LOSERS (see 3.4). Mediation NOT modelled
(satisfaction ~ rush + Q13 rejected as over-adjustment: Q13 is
downstream; controlling a mediator amputates the pathway and
invites collider bias).

## 3.4 Failure decomposition (full sample; contact_fail was a
composite - AMC required the split)

Q12_3 "told to contact again another day" (DEFLECTION, mean
8.7%) vs Q12_4 "couldn't contact at all" (mean 1.2%).
- Deflection: OC volume -0.19 (forms accept the request), OC
  rush +0.21, phone rush +0.16 (both races deflect); vs access
  satisfaction -0.70 (largest same-survey weight found).
- Couldn't-contact: OC volume +0.15 (phone deprioritised /
  digitally excluded tail), vs access satisfaction -0.37.
Patients punish the ANSWERED REJECTION far more than the
unanswered phone. Heavy OC trades deflection down for a smaller
excluded tail - first clearly pro-OC experience finding.

## 3.5 Deflection determinants (full sample) - THE INVERSE CARE
LAW, LOCATED

Adjusted, pp per SD on mean 8.7%: capacity -0.95, GP FTE -0.83,
GP same-day share +0.63, deprivation +0.158/IMD point (~+2pp
across IQR); all p<1e-14. Unlike the rush shapes, deflection IS
need meeting resources - deprivation drives it net of supply,
i.e. unmet demand invisible to supply measures shows up as
rejections (AMC's under-capacity hypothesis vindicated HERE).
The most-deflected are the least equipped to re-race tomorrow.

## 3.6 Call volumes and answering (CBT sample)

Call volume/1k = the missing DEMAND proxy: +0.32 diabetes
prevalence, +0.26 IMD, +0.20 age65+; unrelated to same-day share
(-0.01); OC substitution -0.33; satisfaction mildly POSITIVE
adjusted (+0.43/SD) - busy phones are a reachable practice in
use, not distress. AMC: total inbound conflates demand with
redial frustration -> split via CBT indicators (inferred:
CBT001 inbound, CBT003 answered, CBT004 abandoned-in-queue;
VERIFY vs metadata xlsx before publication).
ANSWER RATE (mean 60%): +0.49 with patient-reported phone ease
(strongest cross-source correlation in project), +0.38 access
satisfaction, +0.30 satisfaction, -0.28 deflection; UNRELATED to
deprivation (-0.04), GP staffing (+0.04), capacity in every
decomposition (all-staff, GP-delivered, other-staff), OC use,
AND admin/non-clinical FTE per 10k (-0.01 raw; -0.13/SD adj, ns;
caveat: category lumps receptionists with secretaries/managers;
deployment unmeasured). LIST SIZE -10.0pp per log unit
(p=1e-156), ~-7pp answer rate per doubling, NOT explained by
admin per capita. Answering = operations, degraded by scale.

## 3.7 Anima / Continuum Health (full sample; AMC identified
Continuum = Anima's company name, from practice websites:
Rushden + Higham Ferrers = Anima, The Mounts = Accurx, all
total-triage front doors; all three in the bottom-20 continuity
list, a Northamptonshire cluster)

Cohort: 313 practices with Continuum/Anima recorded supplier by
Mar 2026. Their GPPS-2025 scores: satisfaction -5.0pp, continuity
-5.7pp, access satisfaction -6.0pp adjusted (all p<1e-7),
highest contact-fail (11.9%), despite affluent profile.
CRITICAL TIMING: only ONE practice carried the label by the
GPPS-2025 fieldwork window -> these are PRE-ADOPTION baselines.
Reading: struggling-access practices adopt Anima (selection),
not (yet) platform effect. Residual: adoption date vs
reporting-start date indistinguishable in the supplier field
(Wealden Ridge held Continuum with zero submissions), so some
true adopters may predate fieldwork - calibrate with website/
announcement dates.
PROSPECTIVE DESIGN READY: 313 identified adopters, pre-scores
banked (GPPS 2025), post-scores due imminently (GPPS 2026,
fieldwork Jan-Mar 2026): adopters vs matched non-adopters DiD on
satisfaction/access/continuity/contact-fail. Effectively
pre-registered by this note.

## 3.8 Continuity extremes (full sample, gpps_n>=50)

ELITE (>=80% continuity): 143 practices
(continuity_elite_80plus.csv). Profile of top-100: list 6,000 vs
10,300; 50% rural; 50% dispensing; IMD 18 vs 24; 65+ 24% vs 18%;
same-day share LOWER (36 vs 43); satisfaction 93.2 vs 76.9.
23 elite practices are urban AND IMD Q4-5 - mostly tiny personal
lists (eponymous single-handers). Two refute the same-day/
continuity trade-off outright: Moss Way L11 (IMD 49, 72.9%
same-day, 84.7 continuity, 90.6 satisfaction) and Dr Kulshrestha
B18 (IMD 51, 69.7% same-day, 82.8, 96.1). At personal-list scale
same-day and continuity are the same thing.
DESERTS (<15%): 288 practices. Bottom-100 profile: list 15,000;
OC 88.5/1k (heaviest of any cohort, an UNDERCOUNT given 3.7);
GP share 41.9 vs 46.7; deprivation IDENTICAL to average (23.7 vs
23.5) - continuity destruction is ORGANISATIONAL, not social
(contrast deflection, 3.5). Zeros (5 practices at 0.0%) carry
small Q7 bases and some entrants are atypical access services -
manual clean needed before publication. Satisfaction in the
basement spans 33-86: Wish Park (Hove) 0% continuity / 79%
satisfaction - convenience clientele; forgiveness flows both
ways (see 3.9).
Response-rate note: Reeth 60.1% response (highest in England;
mean 29.1) but resprate is demographics (age +0.85, nonwhite
-0.76, IMD -0.60, rural +0.51) - GPPS hears affluent old rural
England loudest; deflection gradients likely UNDERSTATED.

## 3.9 Case studies

ST LEONARDS PRACTICE, Exeter (L83042; the Pereira Gray
continuity practice): highest continuity in its PCN (60.1 vs
54.8) and RISING (+6.8pp yr-on-yr) while same-day share ROSE
44->52% - within-practice refutation of reading the cross-
sectional trade-off causally. Model: Accurx-heavy morning OC
funnel (61% of OC 8-10am), 51% phone delivery, 34% more
capacity than PCN peers, easiest contact (1.7% fail) - but
lowest PCN satisfaction (71.8 vs 83.5, improving) and highest
waited-too-long. Phone-first same-day triage organised FOR
continuity; satisfaction penalty plausibly mode/expectations.
WEALDEN RIDGE (G81088; AMC's origin practice, Visiba-linked):
prediction test - AMC guessed few deflections; WRONG in an
instructive way: deflection 13.7% (vs 8.7) with 0.0% couldn't-
contact, 72.8% instant verdicts, no morning race either channel,
below-avg capacity, booked-ahead model. Access satisfaction 66
(below avg) yet OVERALL satisfaction 90: the 0.90 access/overall
coupling DECOUPLES where in-room strengths dominate - full GPPS
profile shows health-confidence +1.28 SD (their most distinctive
score), records/being-known +0.78, listening +0.44, preferred-
professional +0.44; weakest: WEBSITE -0.81 (= the digital front
door, plausibly Visiba UX), care-planning, mental wellbeing.
Their triage traffic is essentially invisible in national OC
data (Continuum record, zero submissions; token Accurx) - the
hidden-workload thesis embodied. Calls 470/1k (37th pct), rush
19% - flat, orderly, analogue-preferred.

## 3.10 Typologies and the cross-tabulation

SUPPLY TYPOLOGY (k-means, k=5, CBT sample n=3,964; features =
what practices DO: gp_sd, oth_sd, d15plus, phone share, GP
share, log OC rate, both rush shapes, answer rate; outcomes and
demographics excluded by design). Silhouette 0.11-0.12 at all k:
practices are a CONTINUUM; types are map segments, not species
(relativises the BJGP two-cluster paper). Types (satisfaction
order): Bookable (n=1091; most booked-ahead, rural-ish; 78.8 /
continuity 43.0); GP-answers-today (1009; GP share 58%, phone-
first, best answer rate 65%; 77.7/41.5); Engaged-tone (570;
minimal OC, worst answer rate 47%, biggest call rush; 76.1/37.6);
MDT triage (750; GP share 33%, heavy OC, biggest lists;
75.8/37.1); 8am form race (544; OC 104/1k, OC rush 56%;
72.9/33.7). Both worst types share contact-fail 12.1 - the two
failure modes. Demographics near-flat across types: organisational
speciation, not population sorting. HONESTY: eta-squared of type
on outcomes 3.0-4.4%; within-type SD ~11 vs between-type range
~6 - types differ reliably in aggregate, predict individual
practices poorly. Non-CBT practices allocated by nearest centroid
on 6 shared features (supply_typology_all6k.csv): engaged-tone
share doubles (14->33%) in the analogue third (label there =
"low-digital"); profiles replicate out-of-sample (form race
72.3/33.7).

PATIENT-EYE TYPOLOGY (k=5, full sample n~5,530; features = what
patients REPORT: contact-channel mix Q10, channel ease Q1-3,
verdict timing Q13, failure Q12, experienced same-day Q20, wait
verdict Q21; satisfaction EXCLUDED from clustering). Better
separation (silhouette 0.16-0.23). Types: Phone-works (1297;
76% phone, everything functions; satisfaction 88.3, continuity
56.8, lists 7.4k); Digital-works (654; 35% online; 81.5/42.2);
Phone-adequate (1891; 78.1/40.4); Digital-fails (768; 67.5/29.0;
biggest lists); Unanswerable-phone (920; fail 20%; 63.5/28.8;
most deprived 27.5). Channel x functioning: functioning dominates
(same-channel pairs differ ~20pp satisfaction; same-functioning
cross-channel ~5pp). Circularity caveat: types built partly from
experience items; satisfaction gaps partly constructed; the
continuity gradient (57->29) is the non-circular signal.

CROSS-TAB (supply x patient types; full sample n=5,526; Cramer's
V=0.20): every configuration produces every experience; odds
differ ~2x at extremes. Form race: 7% phone-works, 47% failing
front doors (28% digital-fails, highest cell). Bookable: 33%
phone-works. MDT triage: most likely digital-works (21-25%).
Engaged-tone: 24-26% unanswerable, ~1-2% digital-works (nowhere
to fail into but the queue). HEADLINE: configuration doubles or
halves the odds of a working front door and never settles them.

## 3.11 Files added this session

cbt_answer_rates.csv; continuity_elite_80plus.csv;
practice_typology_k5.csv (CBT); supply_typology_all6k.csv;
patient_typology_k5.csv; rush_both_sameday.csv (earlier);
xsec_master gains: access_satisfaction, phone_easy,
satisfaction_2024, continuity_2024, sd_share_prior_year,
statins_per1k, cdr/conv/ref_rate, geography columns.
TO DO: cohort files + typologies into repo data/ and explorer
schema; verify CBT indicator labels vs metadata; GPPS 2026 DiD
(3.7) on release; OC window-policy website survey (3.2);
Northants cluster local history; manual clean of desert cohort;
letter to NHSE OC publication team re supplier-field opacity
(Anima-as-Continuum, Visiba invisibility).

## 3.12 Late-evening additions (8 Jul 2026): demand levers, antibiotics, long-interval composition

EMPOWERMENT: healthconfidence (GPPS Q42) vs IMD -0.52 raw; adjusted -0.30pp/IMD point
(p~1e-153) net of age/ethnicity/rurality/region - the self-management reserve is scarcest where
demand pressure is highest. Confidence -> calls/1k -7.3 per SD (p=.049, cross-source) - the only
demand-side lever with the predicted sign vs a machine-measured outcome. Continuity showed NO
demand reduction in delivered appointments (throughput-capped instrument - delivered volume
cannot reveal demand under capacity constraint; patient-level literature unchallenged).

ANTIBIOTICS vs CONTINUITY (counter-literature, robust): practice-level +1.06..+1.15 items/1k/mo
per SD continuity, p<1e-17, surviving: full age bands (85+, 75-84, 65+, 0-4), diabetes
prevalence, deprivation, ethnicity, dispensing, urban-only restriction. AMC: %85+ never a
volume driver (small population share). DISPLACEMENT test: deflection -0.84 (p=4e-11) with
continuity +0.75 in same model - consistent with low-access practices EXPORTING prescriptions
to OOH/ED (practice-attributed data blind to them); continuity practices capture their own
infections. Candidate explanations ranked: displacement; ecological reversal (within-practice
continuity may still reduce prescribing - Simpson); residual case-mix/care homes; NOT dispensing
or rurality (tested). Person-level adjudication = NI GPIP (see protocol annex).

LONG-INTERVAL COMPOSITION (AMC challenge: '28-day bookings may be reviews = continuity'):
CONFIRMED - planned-category share rises monotonically with booking interval: 7.3% (same-day)
-> 54.3% (>28 days; Planned Clinics + Procedures + SMR top the band); May 2026 release.
Long-interval growth CANNOT be read as queue inflation; honest horizon-drift gauge = growth in
UNPLANNED long-interval bookings only (requires category-kept re-aggregation - TODO).
Two-gauge capacity dashboard rev.2: deflection rate + unplanned-horizon drift.

RACE-AS-CHOICE demoted to unresolved: oc_rush orthogonal to measured supply/need BUT correlates
+0.21 with deflection (the imbalance thermometer); invisible imbalance cannot be excluded;
adjudication = window-policy ground truth (PACT access-systems questionnaire > website scrape).

NI PROTOCOL LINKAGE: AMC's prior protocol v0.7 (funding/deprivation/continuity/unplanned care;
GPIP consultation-level with clinician IDs; HBS linkage) receives England-derived pre-specified
hypotheses via Annex A (drafted 8 Jul 2026): displacement (all-source antimicrobial
attribution); within- vs between-practice continuity-antibiotic association; continuity as
contact-demand efficiency (GPIP observes contacts, not throughput); access-model exposure gap
patched by PACT questionnaire census (~316 practices; NO booking timestamps in GPIP -
consultation-recorded, per AMC). PACT Accessing Continuity (Dineen/Mahoney, Bristol) =
complementary ground-truth instrument; collaboration email drafted.

## 3.13 OC submission timing: caps do not exist, the race is clinical, and the clinical/admin split is broken for whole platforms (8 Jul 2026, night)

Source: OC Submissions day/time supplementary file, Mar 2026 (per-practice weekday x hour-band
counts, CLINICAL/ADMIN/TOTAL). All results weekday-only, practices with >=100 weekday submissions
(n=5,054) unless stated.

**Noon-cap census (AMC: "which practices cap ie receive no OC after 12pm... cause i don't think
that is happening").** She was right. Only 2 of 4,402 practices receive <2% of submissions after
noon; median practice receives 40% after noon. Hard morning windows essentially do not exist in
the data. The morning concentration documented in 3.2 is therefore BEHAVIOURAL (patient response),
not an imposed cap. Consequence: briefing v0.2 language about "morning-capped windows" / "intake
design" was wrong and removed in v0.3. Working hypothesis: where today's care is allocated today,
early submission is rational - a scarcity response, mirroring the 8am phone race.

**Clinical vs admin time-of-day split.** Clinical requests race, admin requests don't: 42.9% of
clinical submissions arrive 8-10am vs 27.7% of admin. Joint model (access satisfaction on both
rush measures + usual controls): clinical-rush -2.16pp/SD vs admin-rush -1.20pp/SD. The
experience association attaches to the clinical race specifically - consistent with the
scarcity-response reading, since admin requests face no same-day allocation pressure.

**Wealden Ridge re-check.** All 163 weekday submissions are ADMIN, zero clinical, evening-peaked
(18:00 band = 17%). No race because no clinical intake is recorded at all - the Visiba triage
activity is invisible at origin, confirming 3.9's data-completeness case at the practice itself.

**"Next to no clinical digital" census (AMC) - CORRECTED after AMC caught my error.** First
pass reported 436 practices as "admin-only". AMC opened the file and spotted that adm was also
0 ("so confused cause all labled 0 for admin") - correct: I had ignored the file's fourth
category column, UNKNOWN_OTHER. The corrected picture splits into two very different cohorts:

(1) NO-SPLIT REPORTERS (n=409, >=90% of submissions uncategorised): whole platforms return no
clinical/admin code at all - Evergreen Health Solutions 183 (Wigan/Gtr Manchester cluster),
Silicon Practice Ltd / FootFall 130. Near-average OC volumes; a supplier data-pipeline gap, not
a practice behaviour. Nationally 899k of 9.5M weekday submissions (9.4%) are uncategorised, so
"% clinical" is 65.9% of total but 72.8% of categorised - denominator matters.

(2) ADMIN-DOMINANT WITH REAL SPLIT (n=22, <10% clinical of categorised, >=100 categorised):
the true "invisible clinical triage" cohort - the split is populated but contains almost no
clinical. Wealden Ridge (Accurx, 163 admin / 0 clinical) sits here, alongside a visible Klinik
Healthcare cluster (Stratford Health Centre, The Forest Practice, The Simpson Centre - all
0 clinical) and several Accurx practices. These are practices where clinical triage demonstrably
happens on a platform but is recorded as zero.

Implications: (a) 3.2's clinical-rush models excluded cohort 1 via the clinical-volume filter,
# ============================================================
# SESSION 4 (9 Jul 2026): THE 2026 SURVEY WAVE AND THE
# FOURTEEN-YEAR FILE. Written same-day. Every headline below
# was reshaped by AMC's challenges; her corrections are credited
# inline. Wealden Ridge is deliberately excluded from commentary
# in this session's notes (single identifiable practice).
# ============================================================

## 4.0 Plain-language summary

The 2026 patient survey (fieldwork 2 Jan - 13 Apr 2026, published 9 Jul) shows modest national
improvement: contacting practices got easier, and "call back tomorrow" fell from about 9 in 100
patients to 7 in 100. Improvement was slightly larger in deprived areas, which remain far behind.

Practices that moved to full online triage in the past year did worse than everyone else while
the country improved. This attaches to the intake model, not any one company's product. The
contact-experience penalty looks temporary (practices a year in have mostly recovered); the loss
of seeing your usual GP does not fade on average - BUT it is not inevitable: nearly half of
adopters IMPROVED continuity, some dramatically, across all suppliers. How the practice
configures routing matters more than the software. Adopters were also already struggling - their
survey scores had been sliding relative to peers for a decade before they switched - so the
switch cannot be cleanly blamed for their position, and almost none switch back.

The practices that deflect the most patients have been the hardest-to-contact practices since at
least 2012, worsening steadily, hit hardest by the post-COVID demand surge. About a hundred
escaped the deflection tail this year, with big satisfaction gains; escapers built up online and
phone intake. The two hundred still stuck are poorer-area practices. Meanwhile, the ~2,300
practices that closed over the decade were small (median 3,600 patients, half the size of
survivors) and scored close to the national average until the end: closure removes small,
adequate practices, while large struggling ones persist because their patients have nowhere to
go. Ordinary list growth does no measurable harm; the fastest-growing fifth (median +83%,
i.e. merger-scale growth) now scores worst.

## 4.1 Ingest and infrastructure

ingest_gpps2026.py ran on publication morning (integrity check passed). New xsec_master_2026
columns: *_2026 for satisfaction, continuity, access_satisfaction, phone_easy,
nextstep_immediate, wait_too_long, gpps_n; deflection_2026 and couldnt_contact_2026 (Q12
categories). deflection_2025/couldnt_contact_2025 banked retroactively from the re-downloaded
2025 raw file after AMC caught that the 2025 extraction had never been saved. pt_same_day_2026
QUARANTINED (r=0.33 with 2025; suspected Q20 category-mapping problem; excluded from explorer
schema). Fieldwork windows comparable (2025: 30 Dec 2024 - 1 Apr 2025).

The long file: gpps_long.csv/.parquet - 120,370 practice-wave rows, 2012-2023 (nine biannual
publications 2012-06..2016-07 + seven annual waves), satisfaction (Q28_12pct), phone_easy
(Q3_12pct), continuity (Q9_12pct), identified by chained practice-level correlations and
validated against published national figures (July 2016 matches the NHSE bulletin exactly:
85.2 / 70.1). Breaks documented: 2016->17 biannual->annual, 2017->18 sampling, 2024 = new
series (file deliberately stops at 2023). practice_list_history.csv/.parquet - real registered
list sizes, April snapshots 2013-2026, 98,277 rows, national totals validated (56.0M -> 63.7M),
includes since-closed practices. Both added to the explorer as views (history, lists) with
series-break and era-confounding guards in the schema prompt.

## 4.2 National picture 2026

Access satisfaction +2.6pp, phone ease +3.5pp, satisfaction +1.2pp, continuity +1.5pp on 2025.
Deflection 8.8% -> 7.1% (first true change reading; 2025 value banked this session). Change
pro-poor (most-deprived quintile d_acc +3.25 vs +2.54 least) but level gap ~7pp and deflection
still doubles across the IMD gradient (4.9% -> 9.7%). Largest practices improved most (+3.3 vs
+1.9 smallest) despite the size penalty in levels. SW and NE&Yorkshire lag on every delta.
Distributions NARROWED (satisfaction sd 11.3->10.8, access 13.5->12.4, deflection 6.7->5.6):
the year's improvement was the bottom tail shrinking, not the top pulling away. Candidate
mechanism (CBT rollout completion?) not yet tested.

## 4.3 Total-triage adoption (AMC reframe: "probably a function of total triage", not Anima)

Change models 2025->2026 (controls: baseline outcome, IMD, list, GP FTE, region).
Supplier-agnostic exposure - OC intake surge >=+100 subs/1k/month between fieldwork windows,
n=1,350: satisfaction -1.0, access -1.7, continuity -3.0 (all p<0.001) against a rising tide.
Per-platform between-wave adopters: Anima/Continuum (n=149) -1.6/-2.9/-5.0; SystmConnect access
-1.2; Accurx (n=284) and eConsult (n=42) null. Anima retains -2.6 access controlling for surge -
consistent with intensity-of-model (dose), though vendor effects can't be excluded.

EXPOSURE-DURATION SPLIT (prompted by AMC asking for the fieldwork dates): access penalty fades
with exposure (7-12m -0.8 / 4-9m -1.5 / 1-4m -2.2) = largely transitional; continuity penalty
does NOT fade (-2.1/-3.2/-2.9, flat). Anima's access penalty also does not fade (-3.15 at
7-12m).

PRE-TRENDS (the fourteen-year file): adopters were already declining -0.5 to -0.6pp/yr relative
to non-adopters across 2017-2023 (p<0.05), gap -2.0 (2017) -> -5.9 (2023, Anima cohort);
continuity gap -4 -> -7 pre-adoption. Parallel trends VIOLATED: adoption is selected by
struggle. The one-year penalty is ~3x the historical slope and shows as failure-to-bounce
given baselines, but all change estimates are UPPER BOUNDS on causal harm. Size decomposition
(AMC asked): adopters are bigger (13.2k vs 9.8k); size explains ~1pp of the 2023 gap of -5.8,
deprivation/region ~0.7pp; the divergence survives full adjustment (-0.35pp/yr, p=0.044).

BOUNCE-BACK (AMC): 2024->25 digital-heavy fallers (>=3pp) recovered in 2026 at the same rate as
all fallers (regression to the mean; adjusted recovery gap +0.5pp ns) and remain 2-3pp below
their 2024 baseline. DE-ADOPTION: of 1,350 surge adopters, 5 reversed - effectively a one-way
door; practice-level "try it and see" is not reversible in practice.

## 4.4 Continuity under triage is configurable (AMC: "triage might mean that people are
definitely matched to usual hcp - check")

She was right to challenge the mechanism claim. 46% of surge adopters IMPROVED continuity >2pp
(vs 49% of non-adopters) - the -3pp mean is a shifted distribution, not a universal effect.
Largest adopter gains are +38 to +51pp (from single-digit baselines to 51-81%), across Accurx,
PATCHS, Silicon AND one Anima practice - so no platform, including the worst-on-average one,
precludes rebuilding continuity. Adopter continuity-risers also gained MORE access satisfaction
(+4.6) than continuity-fallers (+1.1) - no observed trade-off. Caveats: risers had lower
baselines (29 vs 42; mean-reversion on a noisy conditional measure inflates extremes), and the
continuity question's denominator (patients with a preferred GP) can shift. Banked conclusion:
the average continuity loss under total triage is real but ROUTING-DEPENDENT - implementation
choices dominate the software.

## 4.5 Deflection: replication and the LLR test

The 3.5 inverse-care-law anatomy REPLICATES on the independently banked 2026 measure: IMD
+0.147/point (2025: +0.158), capacity -0.53/SD, GP FTE -0.69/SD, list +0.60/SD, corr with
access satisfaction -0.64. New: OC volume -0.83/SD - heavier online intake predicts LESS
deflection net of capacity. Now a two-wave replicated result.

LLR/Shepherd hypothesis (AMC: LLR ICB weighted funding toward deprived practices - is their
deflection-deprivation gradient flatter?): NO on 2026 data - level +2.4pp higher than expected
(p=0.07), gradient interaction ns, rank 31/42 ICBs; proxies agreed. Caveats: implementation
date unknown; ICB funding may not reach practice level; survey response bias. Re-test as a
gradient TREND when the 2027 wave lands.

## 4.6 The deflection tail: escape and the fourteen-year arc

Of 421 practices deflecting >=20% in 2025: 108 escaped (<10% in 2026), 200 stuck (>=15%).
Escape flow was one-directional (108 out, 15 in) - the year's improvement was tail-drainage.
Escapers vs stuck (within-tail logit): OC growth OR 1.58/SD, established OC base OR 1.64/SD,
cloud telephony OR 2.15; raw appointment growth ns once intake controlled. Escapers gained
d_acc +12.2 / d_sat +7.0 vs stuck +5.3 / +2.5 (mean-reversion inflates both; the escaped-vs-
stuck contrast is the fair one). HETEROGENEITY NOTE: OC surges predict worse experience overall
(4.3) but escape and large gains within the failing tail - digital intake helps where the front
door was already failing, and coincides with harm where it wasn't.

The stuck are more deprived than escapers (IMD 32.7 vs 27.9). Fourteen-year arc: today's stuck
cohort was already -8.4pp phone ease in June 2012, eroding monotonically every wave to -14.6
(2016), -16 (2017), -25 (2022) - no kink, a steady slide through the funding squeeze, then the
2022 demand shock landed disproportionately on them. Escapers by contrast held a FLAT mild
deficit (-4.8 to -6.6) until 2022 shocked them into the tail, and dug out in 2025-26.
LEVEL TELLS YOU WHO IS IN THE TAIL; TRAJECTORY TELLS YOU WHO GETS OUT. 194/200 stuck and
106/108 escaped trace to 2012 - the history is near-complete.

## 4.7 Whole-population trajectories

Per-practice 12-year slope of phone-ease gap vs national (>=10 of 16 waves, n=5,964): the
distribution is polarised - 2,180 practices in steep relative decline (<-0.5pp/yr), 2,619 in
steep relative rise, only ~1,150 stable. Twelve-year trajectory correlates +0.40 with 2026
satisfaction and -0.28 with deflection - among the strongest single predictors of present-day
experience we have. Steep decliners are bigger (12.0k vs 8.9k) and slightly more deprived.
Being big predicts decline (-0.85pp/yr per log-list); becoming big does not explain it (4.8).

## 4.8 Closures and growth, on real list sizes

Registered-list history (April 2013-2026) replaced the invalid survey-based size proxy (see
4.9). CLOSURES: 2,304 practices present in June 2012 no longer exist. They were SMALL - median
3,608 patients in 2013 vs 7,114 for survivors; 68% under 5k vs 29% - and their size at final
April (median 3,552) was essentially unchanged from 2013: they did not wither. Their survey
event-time profile: satisfaction gap -0.24 four years pre-disappearance, -2.0 at last
observation; phone ease ABOVE average (+3.5 -> +1.3) throughout. Practices that vanish are
small and near-average; the fourteen-year decliners persist. Failure has no exit in this
system - it accumulates in large practices that cannot close - while closure removes small,
adequate ones. (Why they closed is not observable here.)

GROWTH: 2013->2023 real list growth has no adverse association with trajectory across four of
five quintiles (shrank/flat/modest/strong all fine); only the top quintile (median +83% -
merger-scale growth) declines (traj -0.44pp/yr) and now scores worst (satisfaction 75.8,
continuity 40.2). Linear: -0.034pp/yr per +10% growth (p=6e-9) - small. The being-big gradient
survives growth control (-0.83 -> -0.75), so scale's penalty is mostly not a legacy of growing.

## 4.9 Corrections and retractions ledger (this session)

(1) "436 practices record all OC as admin" (first census) - WRONG, caught by AMC ("all labeled
0 for admin"): the file has an UNKNOWN_OTHER category I ignored; 409 practices report NO
clinical/admin split at all (Evergreen 183, Silicon/FootFall 130 - supplier pipeline gap);
only 22 have a real split that is admin-dominant. 9.4% of national weekday submissions are
uncategorised; "% clinical" is 65.9% of total but 72.8% of categorised.
(2) "Anima effect" - reframed to total-triage/intake-model effect after AMC's challenge;
per-platform tests confirmed (4.3).
(3) "Queue doesn't know your doctor" mechanism - WRONG as universal claim; AMC's challenge led
to 4.4 (continuity configurable).
(4) Surveys-distributed as size proxy - INVALID (AMC queried the "floor" claim; distributed is
~constant across all list sizes, r=-0.04 with list size; probably tracks response-rate
targeting). The interim "growth dilution dead" and "growth buys the destination penalty"
claims from that measure are both WITHDRAWN and replaced by 4.8 on real lists.
(5) 2025 deflection extraction had never been banked - now saved (4.1).

## 4.10 Files added this session

xsec_master_2026.{csv,parquet} (90 cols; explorer now serves this), wave3_gpps.csv,
gpps_long.{csv,parquet}, practice_list_history.{csv,parquet}, admin_only_oc_cohort.csv
(431 rows, two-cohort category column), did_anima_results.csv, ingest_gpps2026.py.
Explorer: six views, 2026 schema + KEY_FINDINGS 9-11, portrait template with both waves and
deflection, series-break/era-confounding guards, example chips incl. AMC's closure and merger
questions. PENDING: KEY_FINDINGS 9 amendment (exposure fade + pre-trend caveat) drafted,
awaiting AMC sign-off; CBT/phone-ease mechanism test; graveyard cause-of-closure unknowable
from these data; 2027 wave: LLR gradient trend, adopter stabilisation test (does the adopters'
gap stop widening).

## 4.11 Adoption is selected, vintage-graded, and forecastable — [moved to drafts/ on 20 Jul 2026]

_This 'PUBLICATION TRACK' section and the per-practice adoption-risk score (`adoption_risk_2027.csv`) were moved out of the public repo to `drafts/` (gitignored) on 20 Jul 2026 — internal/RCGP-first, pending a release decision. Held in `drafts/panel-notes-4.11-adoption-publication-track.md`._

## 4.12 Weighting conventions and late additions (10 Jul 2026)

WEIGHTING: published national GPPS headlines weight each PATIENT equally (survey-weighted
evaluative bases). AMC upgraded ingest_gpps2026.py to extract these bases (*_basew columns);
weighting practice estimates by gpps_n (responses) instead runs ~1.5pp HIGH vs published
figures (e.g. satisfaction 78.3 response-weighted vs 76.7 published, 2026). Use *_basew for
any figure quoted against national publications. Same-day press check: GPonline reported the
2025 baseline correctly (75.4); Pulse attributed the 2024 figure (73.9) to 2025, doubling the
apparent one-year improvement.

LATE ADDITIONS: website_easy and app_easy banked for both waves (Q2/Q3 pcteval; England means
52.1->57.6 website, 52.2->56.6 app - the survey's largest movers alongside phones, and the
items NHSE's public attribution of the 2026 improvement leans on). deflection_2025/
couldnt_contact_2025 re-banked after the ingest re-run regenerated xsec_master_2026 (the
ingest script does not yet carry them - add to QSET if re-running). Practice workload from
always-open online intake is NOT observable in any dataset here - patient experience and
practice workload need separate evidence; noted in briefing v1.1.

## 4.13 Deprecation: the "no-booking cohort" (high80) as any kind of model marker (10 Jul 2026)

The tool's notes route cited the high80 cohort (>=80% GP same-day) when a visitor asked what
proportion of practices run total triage. AMC: wrong adjacency - same-day dominance is a
booking-pattern outcome that neither implies nor is implied by triage-first working (heavy-
triage practices can book ahead extensively; recording practices can produce high80 without
any triage at all). high80 removed from the explorer schema and deprecated in the README;
retained in the data file and in earlier notes sections as historical record. The honest
answer to triage prevalence, added as KEY_FINDINGS 12: no national data identifies the model;
nearest proxy is online-intake volume (2,771/6,144 practices at >=100 subs/1k/month, Jan-Mar
2026; 58% at >=50, 29% at >=200), which misses telephone-based triage and includes non-triage
heavy users. The contract's request-level data provisions (26/27 para 15) are the first
mechanism that could make the question answerable.

AMENDMENT to 4.13: per AMC, prevalence framing reworked from arbitrary thresholds to TERTILES
(her Substack convention, consistent with oc_tertile_feb26). Jan-Mar 2026, n=6,144: low third
<33 subs/1k/month (median 15), middle 33-178 (median 76), high >178 (median 257). Presented
as a continuum, not a classification. KEY_FINDINGS 12 updated accordingly.

## 4.14 Online intake and phone volumes: partial substitution, concentrated in the 8-10am
window (10 Jul 2026; AMC's hypothesis and qualifications)

DATA: cbt_rush_panel.csv (weekday inbound calls + 8-10am calls per practice-month, Oct 2024 -
May 2026, from CBT By Day and Time files; 2024-11 and 2025-04 missing - corrupt at source) and
cbt_volumes_panel.csv (monthly totals, all 19 months). The CBT PUBLICATION began Oct 2025 but
NHSE's supplementary "historic practice level data" release extends the practice-level series
back to Oct 2024 (AMC challenged this - verified against published Oct 2025 totals, 31.44M
match). Early months cover ~2,800-3,100 practices vs ~5,000 now: the analysis sample is the
EARLY-ONBOARDED CBT estate, a supplier-patterned selection.

DESIGN: within-practice change, seasonally matched year-pairs (Jan-Mar 2025 vs Jan-Mar 2026,
n=2,839; replication Apr 2025 vs Apr 2026, n=3,005). Window choice was forced by OC data
availability at first run and retained for the seasonal match and GPPS-window alignment; the
April pair became possible when the May 2026 OC release (25 Jun) supplied the full back-series.
Exposure: OC intake tertile shift / continuous change. Controls: baseline calls/1k, IMD, list,
region.

RESULTS: tertile-up practices' weekday calls fell 81/1k/month (Jan-Mar pair; 96 April pair)
more than stable practices; tertile-down practices' calls ROSE (+20 / +8) - substitution runs
in both directions. Over half the excess fall is in the 8-10am window (-43 of -81) from a
window carrying 29% of calls; morning-rush share fell 3.1pp in tertile-up practices. Dose:
-58.6 (Jan-Mar) and -58.5 (April) calls per +100 submissions/1k - identical to one decimal.

AMC'S QUALIFICATION (central): substitution is ~0.6:1 overall and ~0.3:1 in the morning window
- roughly 40 of every 100 additional submissions are NET ADDITIONAL recorded contact volume,
not displaced calls. Cannot distinguish previously unmet demand, induced demand, and shifted
walk-ins. This is the quantitative footing for the practice-workload concern about always-open
intake, and rhymes with Newbould 2017 (telephone-first: 12-fold phone rise, +28% total
consultations). Mechanism links: explains the escape route from the high-deflection tail (3.6/
4.6), and contributes to national phone-ease improvement (+3.5pp) without workforce growth.

VISIBA WATCH: the May 2026 OC release's supplier field contains NO Visiba entry anywhere -
the platform remains wholly absent from the national collection >1 year after first
documented, while the collection has broadened (Rapid Health, Sensely now present). Wealden
Ridge shows only Accurx at 7-9 subs/1k. May 2026 OC data flagged incomplete by NHSE for Blinx,
Evergreen Life, iPlato, Silicon and PATCHS (partial submissions) - avoid May as an exposure
month.

DIARY: 30 Jul 2026 - CBT June edition adds the two contract call-waiting metrics with
practice-level time series; next OC release same week. Re-run substitution with waiting-time
outcomes; first contract-quarter read.

---

> **Sections 4.15–4.34.1 merged from NOTES_BATCH_DRAFT.md on 20 Jul 2026.** Section B (4.15–4.31) is banked unchanged; the companion-session additions were renumbered and de-duplicated — the companion "warning signs before exit" folded into **4.27** (its fuller version kept, the earlier stub dropped), and FFT / rebuild-data-quality / deprivation-gradient appended as **4.32–4.34.1**. The Explorer KEY_FINDINGS 14–17 and the RCGP capacity amendment remain **pending AMC sign-off** and stay in the residual file.


## 4.15 Calls ended within the IVR: the national layer, and deflection performed by a recording (10 Jul 2026)

DEFINITIONS (CBT metadata): CBT001 inbound; CBT002 ended within the IVR prior to joining the
queue (counted "dealt with"); CBT003 answered; CBT004 ended in the queue (counted "not dealt
with"); CBT005 callback requested. The abandonment boundary is the queue join: giving up in
the menus is a success statistic, giving up on hold is a failure statistic. Reconciliation:
April 2026 components sum to inbound within 1% for 100% of practices.

NATIONAL: share ended within IVR flat at 26–29% monthly (Oct 2024–May 2026) while coverage
grew from ~2,800 to ~5,300 practices. Practice distribution May 2026 (n=4,845 after quality
filters — ≥200 inbound, IVR<95% of inbound):

| p10 | median | p90 | max |
|---|---|---|---|
| 14.8% | 24.0% | 35.8% | ~94% (single practice-month outlier; p99 51%) |

PREDICTORS of IVR share (one model, ~4,800): list size +2.8pp/SD; calls per patient +2.7/SD
(reverse-causality warning: heavy IVR may suppress or inflate measured calls); non-white %
+0.7/SD net of IMD; IMD itself non-monotonic (AMC's observation); OC volume null (r=0.005,
checked both raw and per-1,000). R²=0.18 — structure explains little; the residual is
configuration choice.

EXPERIENCE: adjusted for answering, capacity, staffing, OC, IMD, size, region: phone ease
−3.3pp/SD, contact experience −1.8, deflection +0.8. (Superseded scale: the 11 Jul final
specification, §4.22–4.23, retains an independent IVR term on all outcomes.)

TIME-OF-DAY (May 2026 day/time files, bank-holiday Mondays excluded): the typical practice
ends more calls in the IVR outside the 8–10am rush (median tilt −4.1pp) — the automation
signature. About one practice in five shows the opposite, morning-heavy pattern (>5pp excess
at 8–10). In that group the morning excess tracks demand: Monday-morning IVR share exceeds
Wednesday-morning by 2.9pp median (under 1pp elsewhere); in the original March analysis the
Monday premium was +4.9pp (mean; median +3.4pp) vs Wednesday in the morning-excess practices
(re-derived 11 Jul from cbt_daytime_mar26). Mid-morning message-switching was tested and refuted: IVR rates fall after the
rush rather than rising, deflection operates at 8am itself; secondary observations: a lunch
bump (12–14h) and an 18:00–18:30 spike of 33–36% (national pooled 34.6%) within core hours. A fixed
prescription-line IVR has no reason to know what day it is; a message that changes when the
day's capacity is gone does. Capacity-responsive messaging is the parsimonious mechanism —
deflection performed by a recording, counted nationally as dealt with. Limits: outcomes
observed, not message content; confirmation would need mystery-calling or supplier data.
(11 Jul addendum: mypractice.html now invites morning-heavy practices to report what their
menus play; and §4.24 finds no same-day capacity difference in GPAD for this group.)

## 4.16 Queue answering, and what predicted the 2025→2026 improvement (10 Jul 2026)

LEVELS: queue-answer rate runs 45% (bottom practice decile) to 95% (top); phone ease 47→75%
across those deciles. Predictors: size −6pp per doubling; IMD −0.2/point; OC +1.5/SD; IVR
share −2.4/SD. Admin staffing per patient: null (β≈0, p=0.98), flat across the entire
staffing range (developed further 11 Jul, §4.18–4.19). Cross-tab: heavy-IVR poor-answerers
(n=734, mean list 14,000) 48% phone ease vs light-IVR good-answerers (n=749, mean list 7,500)
77%.

CHANGE 2025→26 (one model, 2,751 practices, Dec 2024–Dec 2025 workforce aligned to
fieldwork): adoption of triage-first intake −1.8 to −2.3pp (the event; marginal volume
neutral); Δanswering +0.5pp contact experience, −0.2pp deflection; ΔIVR −: +1.0pp phone ease;
Δadmin +0.5pp phone ease (survives all controls). ΔGP +0.2–0.3pp/SD in-year; 7-year ΔGP
+0.6pp/SD; nurses/DPC null at both horizons. Pre-specified interaction: adoption × baseline
deflection +0.75/SD — transitions cost most where the front door already worked.

METHODS LESSONS (AMC corrections): fieldwork alignment matters — the misaligned 14-month
window attenuated the GP effect (+0.15 ns → +0.23 p=0.036 when Dec–Dec aligned); admin
mediation — practices growing admin also answered better, and admin's satisfaction effect
collapses when Δanswering enters (+0.29 → +0.14 ns), while its phone-ease effect survives.

WORKFORCE CORRECTIONS (verified): fully-qualified GP FTE per patient −6.4% (2019→Mar 2025),
+2.5% (2025→May 2026), net −4.0% vs 2019; the rise recovers 37% of the fall in one year.
Sensitivity to September-2019 list denominators: −5.9/−3.6. 2019 figures are the archived-
methodology series. Withdrawn en route: a "4–6%" hedge and a "small uptick" characterisation
(2.5% against a 6.4% fall is not small).

ATTRIBUTION: NHSE's public claim that expanding online access drove the 2026 rise is
unsupported at practice level; operational phone changes and the rescue of previously-failing
practices carry the improvement.

## 4.17 Monday supply flex, contacts per appointment, and levels of inference (10 Jul 2026)

SUB-ICB DAILY (GPAD daily, sub-ICB only): Monday demand index 1.40 vs supply 1.12 (same-day
bookings 1.34 act as the shock absorber). Areas whose supply flexes least show the largest
Monday answering collapses (r=+0.41 with the flex gap); the chain does not reach area-level
satisfaction. Practices whose answering collapses run afternoon gaps of −14.5pp at 1.37×
volume (~3× national) — consistent with the exhaustion hypothesis (answering stops when slots
are gone); the discriminating data (slot exhaustion time) is unpublished.

CONTACTS PER APPOINTMENT (May 2026 build: CBT inbound + OC submissions ÷ GPAD appointments):
median 1.48 (Mar) / 1.47 (May); practice-level associations (−1.26 phone ease/SD) die at area
level. (11 Jul: in the final specification with calls per 1,000 separated, CPA shows no
independent relationship with any outcome — reclassified on mypractice.html from flag to
demand diagnostic; the capacity-proxy intent failed.)

PROVENANCE/LEVELS: CBT is practice×day; GPAD daily is sub-ICB only; GPAD practice data is
monthly; supply→answering inference is area-level only. Area aggregation validated: national
GPPS reproduced to 0.05pp with base weights; ICS approximate (36 rows = ICB mergers;
geography vintage ±1pp).

## 4.18 Admin staffing in levels: unrelated to answering; related to satisfaction only in small and medium practices (11 Jul 2026; AMC challenge)

[As approved in chat 11 Jul, with the amended reading]

DATA: May 2026 CBT (queue-answer = answered/(inbound−IVR), capped 100; ≥200 inbound,
IVR<95%); xsec admin_fte per 10,000 (GP Workforce Mar 2025); satisfaction_2026, gpps_n≥30.
Admin fifths (per 10,000): ≤17.5 / 17.5–21.7 / 21.7–25.3 / 25.3–30.0 / >30.0.

ANSWERING (median queue-answer rate; grid cells n=148–240):

| | Fewest admin | 2nd | Middle | 4th | Most | Most−fewest |
|---|---|---|---|---|---|---|
| All | 84.1 | 82.6 | 81.0 | 81.4 | 81.8 | −2.3 |
| Smallest fifth | 86.3 | 88.5 | 87.3 | 87.7 | 88.5 | +2.2 |
| 2nd | 85.8 | 84.7 | 83.2 | 85.3 | 81.6 | −4.2 |
| Middle | 82.5 | 82.0 | 82.0 | 83.2 | 80.1 | −2.4 |
| 4th | 82.4 | 81.7 | 80.0 | 78.5 | 79.1 | −3.3 |
| Largest | 79.5 | 77.2 | 73.1 | 69.5 | 70.1 | −9.4 |

SATISFACTION (mean % good overall experience; cells n=189–330):

| Size fifth | Fewest | 2nd | Middle | 4th | Most | Most−fewest |
|---|---|---|---|---|---|---|
| Smallest | 78.5 | 79.4 | 80.8 | 82.7 | 83.0 | +4.5 |
| 2nd | 77.8 | 78.9 | 78.7 | 80.8 | 81.9 | +4.1 |
| Middle | 76.3 | 77.6 | 77.5 | 79.5 | 79.1 | +2.8 |
| 4th | 75.4 | 77.4 | 77.1 | 77.0 | 76.6 | +1.2 |
| Largest | 74.2 | 76.3 | 76.7 | 74.6 | 73.9 | −0.3 |

WHAT HIGH-ADMIN LARGE PRACTICES ARE (largest fifth by admin fifth; medians, n=181–206):

| | Fewest | 2nd | Middle | 4th | Most |
|---|---|---|---|---|---|
| GPs/10k FTE | 9.1 | 11.1 | 11.9 | 12.1 | 12.5 |
| Nurses/10k | 3.0 | 4.2 | 5.2 | 5.9 | 7.3 |
| Other clinical/10k | 2.6 | 4.0 | 5.1 | 5.7 | 8.8 |
| Appts/1k/month | 386 | 442 | 464 | 490 | 539 |
| Inbound calls/1k/month | 384 | 414 | 438 | 450 | 486 |
| Callback requests % | 6.6 | 6.3 | 7.4 | 7.7 | 9.5 |
| IMD | 20.8 | 17.4 | 17.3 | 20.1 | 21.2 |
| Queue-answer rate | 79.5 | 77.2 | 73.1 | 69.5 | 70.1 |

READING: among the largest practices, admin staffing marks overall intensity — more staff of
every kind, more appointments, more calls per patient at similar deprivation. AMC's
substitution hypothesis (more admin, fewer doctors) is rejected by the first row. Their flat
satisfaction (−0.3) fits resources absorbed by demand. In smaller practices admin accompanies
satisfaction (+2.8 to +4.5) without accompanying answering — candidate channels (reception
interactions, administrative reliability, marker of resource) indistinguishable here.
CAVEATS: ecological; Mar 2025 census vs May 2026 phones; no role breakdown.

## 4.19 The admin residual: a null-hunt, and the scale question it opened (11 Jul 2026)

Conditional on co-staffing and circumstances, admin flips negative (alone +0.97/+0.85 →
combined −1.06/−1.11 on Q32/Q16; −0.39/−0.34 in the final specification with patient-reported
measures). Candidate explanations tested and rejected:

| Test | Result |
|---|---|
| Phone workload: add calls per 1,000 to model | admin −0.84 → −0.87 (unmoved); calls/1k itself +1.14 |
| Reception quality: Q4 helpfulness (median 87.3%, p10 73.9, p90 95.8) | admin→helpfulness +1.00 alone, −0.18 ns conditional; adding helpfulness moves admin −0.84 → −0.67 only |
| Admin × OC processing (AMC hypothesis) | ns on experience (−0.18/−0.09); marginal on answering only (−0.42, p=0.039, multiplicity), vanishes with calls/1k controlled |
| Admin × size | −0.29 (p=0.011) / −0.53 (p<0.001) — concentrated in large practices — but dissolves once continuity enters (§4.20: −0.01/−0.19 ns) |

Side-findings: conditional on answering, the strongest operational correlate of patients
calling the reception team helpful is the answer rate (+1.48); helpfulness↔overall experience
+7.9 (R² 0.26→0.69) is common-source and not treated as causal.

SCALE: the answering disadvantage of size (−6pp/doubling) is not attenuated by staffing,
call volume, or deprivation, and is present in practices without recorded local closure
exposure (weak proxy — ODS succession data is unusable; closure_exposed n=212, true absorbers
n=7; absorbed/exposed large practices answer worst of all — largest fifth 64.3% vs 74.1%
organic, n=49 vs 1,152 — but are too few to carry the gradient). Queueing theory predicts the
opposite at equal staff-to-demand ratios (pooled queues are more efficient; citation to be
verified before external use). Resolution came from §4.20: with continuity and the phone
measures controlled, size ≈ 0 — the scale disadvantage decomposes into lost continuity and
unanswered calls, and little else.

## 4.20 Continuity enters the models — and dissolves the size and online-intake disadvantages (11 Jul 2026; AMC: "we have lost continuity out")

Q6 "Is there a particular healthcare professional you usually prefer to see?" (% yes; median
32.4%) and Q7 "How often do you get to see or speak to your preferred healthcare professional
when you ask to?" (% always/a lot; median 41.5%, p10 20.9, p90 66.6).

| (Q32 / Q16) | Alone | In full model |
|---|---|---|
| Q7 see preferred clinician | +5.80 / +7.06 | +4.45 / +5.44 (pre-deflection spec) |
| Q6 have preferred clinician | +2.26 / +2.39 | +1.17 / +0.61 |
| R² | | 0.27/0.30 → 0.44/0.47 |

What moved: size −1.59/−2.24 → −0.28 ns/−0.78; OC −1.54/−2.10 → −0.38/−0.84; same-day share
flips positive (+0.38/+0.44); admin×size dissolves. Mediation reading (cautious): much of the
cost of being large, or of moving intake online, is the continuity that tends to be lost with
both — and continuity is an allocation choice (cross-ref event-study sections: 46% of
online-movers improved it, on every platform). Common-source caveat: Q6/Q7 share respondents
with the outcomes.

## 4.21 Training practices score higher than their circumstances predict (11 Jul 2026; AMC variable)

Derivation: trainee FTE = all-GP FTE − fully-qualified FTE, March 2025 census; "training
practice" = trainee FTE > 0.25 (59% of practices; a placement snapshot, not accreditation —
misses accredited practices between placements). GP staffing split into fully-qualified and
trainee per 10,000.

| (Q32 / Q16 / Q1 phone ease) | Alone | Together | + patients report |
|---|---|---|---|
| Training practice | +1.68 / +0.76 / −4.09 | +2.37 / +2.65 / +2.66 | +1.86 / +1.96 / +1.94 |
| Trainee GPs per 10k | +1.49 / +1.36 / +0.90 | +0.37 / +0.30 ns / +0.29 ns | +0.69 / +0.60 / +0.66 |
| Fully-qualified GPs per 10k | +3.00 / +2.96 / +3.40 | +1.74 / +1.61 / +1.63 | +0.92 / +0.67 / +0.54 |

The alone/together reversal on phone ease (−4.09 → +2.66) is size: training practices are
large, and being large pulls raw scores down. Twist: trainee staffing predicts LOWER
continuity (−1.16/SD; fully-qualified +2.01) — the training advantage is not through
continuity but despite it. Reading: accreditation marks organisational quality the other
variables cannot see. Prior: Ahluwalia et al., BJGP 2014, doi:10.3399/bjgp14X677545 —
training status (29% of practices, 2011/12, accreditation-defined) predicted doctor-care and
overall-satisfaction GPPS domains. mypractice.html shows each practice its designation and
invites correction.

## 4.22 Deflection enters the models: the strongest term, and deprivation's disappearing act (11 Jul 2026)

Q12-derived: % told to contact the practice again another day.

| (Q32 / Q16) | Alone | Full model (with continuity + everything) |
|---|---|---|
| Deflection | −6.22 / −8.00 | −4.20 / −5.93 |
| R² of model | | 0.540 / 0.621 (n=4,715); all-practices 0.535/0.609 (n=5,871) |

DEPRIVATION COLLAPSE: IMD −2.29/−2.45 alone → −0.57/−0.77 with the patient-reported measures
in. Deprived-area practices score worse substantially because more of their patients report
being turned away — relocating much of the deprivation gap from demography to demand meeting
capacity. SIZE (final): −2.31/−3.33 alone → −0.38/−0.93.

NOT CAPACITY-DETERMINED: deflection spread among the most pressured practices:

| Reported deflection 2026 | p10 | median | p90 | n |
|---|---|---|---|---|
| All practices | 1.2% | 5.8% | 15.0% | 5,941 |
| Fewest-FQ-GPs fifth | 2.2% | 7.8% | 16.6% | 1,189 |
| Fewest GPs AND most deprived | 3.4% | 8.9% | 19.0% | 326 |

A tenth of the most pressured practices keep it below the national median; a tenth exceed
19%. What separates them is unmeasured (the survey does not record what is offered when no
slot is left).

## 4.23 Do patients' reports measure what the machines measure? (11 Jul 2026)

CONVERGENT VALIDITY — phone data alone (answering, IVR, morning pattern, calls/1k, size)
predicting each reported phone question (n=4,550):

| Outcome | R² | answering | IVR share |
|---|---|---|---|
| Phone ease (Q1) | 0.370 | +6.53 | −4.20 |
| Deflection (Q12) | 0.101 | −0.97 | +0.99 |
| Couldn't contact at all | 0.049 | −0.17 ns | +0.23 |

Phone ease is the survey's mirror of the telemetry — validating both datasets at once.
Couldn't-contact is floored (median practice 0.0%) and unusable at practice level. Deflection
is only weakly phone-shaped; everything external predicts R²=0.210 of it (full table on
predictors.html), led by IMD +1.10, answering −0.90, IVR +0.70, FQ GPs −0.47 — patients
partly report what the machines record, plus desk behaviour no dataset measures. Notable
sign: the morning-heavy IVR pattern predicts LESS reported deflection (−0.25), not more —
fits redirection rather than told-to-call-back.

OVER-ADJUSTMENT EXHIBIT: adding phone ease as a predictor of experience inverts the
operational coefficients (answering −0.75, IVR +0.46, size +0.78; R² 0.69/0.80) — absurd, and
diagnostic: it re-measures the phone construct, so it serves as an outcome, never an input.
Q12/Q7 predict legitimately because they record events no machine sees. R² caution: models
containing same-source reported measures roughly double R² (0.275→0.54+); the 0.275 from
purely external data is the demanding benchmark.

## 4.24 Morning-heavy IVR practices do not lack recorded same-day capacity (11 Jul 2026; AMC hypothesis, informative null)

| May 2026 medians | Morning-heavy (n=924) | Even (n=1,734) | Rest-of-day (n=2,212) |
|---|---|---|---|
| Same-day GP appts /1k | 107.7 | 103.0 | 107.5 |
| GP same-day share | 54.3% | 52.5% | 55.7% |
| All same-day /1k | 183.7 | 178.7 | 182.9 |
| Calls /1k /month | 549 | 473 | 538 |
| % calls at 8–10am | 27.6% | 24.2% | 27.0% |

Adjusted (size, IMD, GP staffing): morning excess ↔ same-day GP appts +0.005 SD (p=0.72);
Monday-morning IVR premium ↔ same: −0.004 (p=0.78). Either the messages are less
capacity-triggered than the timing suggests, or — more likely — GPAD measures appointments
DELIVERED, not slots OFFERED: a book exhausted at 8:40 and one with noon slots free deliver
identical same-day counts. The discriminating variable is slot-exhaustion time, which exists
only in practice appointment books: the first question this programme cannot answer from
public data, and the concrete case for Tier 2 of the practice tool.

## 4.25 Data-quality incident: the corrupt panel CSV and the 96 missing practices (11 Jul 2026; found via AMC's N81086 report)

xsec_master_2026 silently excludes 96 practices with usable 2026 survey records (base ≥30) —
N81086/Wilmslow among them (overall experience 88.8% → 81.2%, full CBT and GPAD histories).
ROOT CAUSE: build_xsec.py reads panel_merged.CSV, not the parquet. The CSV was doubly broken:
~4,100 rows had unquoted commas in supplier names (splitting columns), and the file was stale
and truncated — at discovery it parsed to 83,870 rows / 2,208 practices against the parquet's
242,345 / 6,386. Practices whose exposure-window rows fell on broken lines dropped below the
build's 1,000-appointment threshold and out of the universe. All analyses in these notes used
the parquet directly and are unaffected; the damage is confined to cross-section membership
(all model n's ~2% short). ACTIONS: (a) CSV regenerated from the parquet with proper quoting,
11 Jul; (b) mypractice.html given a supplement file (xsec_supplement.csv, 159 practices from
the raw GPPS + panel) so affected practices get a reduced page with an honest banner instead
of an error; (c) at the 30 July rebuild, build_xsec.py switches to the parquet, the
cross-section is rebuilt survey-first with left joins, and the predictors page reruns.
LESSON: never maintain a CSV twin by separate writes; derive it from the parquet or not at all.
DESIGN PRINCIPLE (AMC): absence of a survey year is never a failure condition. The rebuilt
cross-section's universe is the union of sources (GPPS any year, GPAD, CBT, workforce, ODS),
with every join a left join and every comparison degrading gracefully. Practices with no
survey at all still get their operational page — which requires a practice-name source
independent of the survey files (ODS epraccur) in the rebuild.

## 4.26 Medicus joins Visiba: the invisible-supplier watch (11 Jul 2026; AMC local knowledge via N81086)

N81086/Wilmslow ran Accurx at 280–320 submissions/1,000/month (among the heaviest in England)
until May 2025, then shows "No Data" in the OC collection for twelve consecutive months —
coinciding, per AMC, with a move to Medicus. Over the same period their weekday calls per day
roughly halved (430→260 Mondays) and Monday queue answering rose 66.7%→81.7%: the substitution
signature of §4.14 operating at full strength while the national collection records zero.
The mechanism differs from Visiba's (AMC correction). Visiba is a dedicated OC platform that
never joined the OC collection. Medicus is a core clinical system — a named, participating
GPAD supplier alongside EMIS and TPP (GPAD May 2026: "EMIS, TPP, …, Medicus, Evergreen Life
and Archvale") — that includes OC functionality within the core system. Wilmslow's move was a
clinical-system migration, not an OC-platform switch, and their appointment data flowed
uninterrupted through it. The blind spot this exposes: as core systems absorb OC functionality, that
activity can leave the collection — the undercount growing with exactly the practices making
the deepest digital moves. It is not structural: TPP's built-in OC (SystmConnect) reports to
the collection and appears throughout our event studies (AMC's observation) — so core-system
OC is onboardable, and Medicus's absence is an onboarding gap, not an impossibility. Enumerating the Medicus estate needs a supplier-per-practice source;
check whether the GPAD practice files expose one at the 30 July release. NATIONAL SCAN:
practices with recorded OC in Jan–Apr 2025 and ≥7 of 8 dead months Sep 2025–Apr 2026 — 18
total, 6 of them previously ≥100/1,000 (5 ex-Accurx, 1 ex-Klinik at 323/1,000). Small so far,
but each such practice enters every model as zero online intake while actually running a heavy
online front door — a misclassification that attenuates OC coefficients and, at scale, would
corrupt the national series. WATCH: recount at each OC release; the tool's transition card and
OC covariates treat "No Data after recorded intake" as missing, not zero, from the rebuild.

## 4.27 Warning signs before practice exit: a pre-closure satisfaction slide (11 Jul 2026; COMPANION SESSION)

Event study on gpps_long (2012-2023 per-practice satisfaction/phone/continuity). 1,987 practices
exited (last year present < 2023; closure OR merger OR sub-threshold). Gap vs same-year national
approaching exit: satisfaction -0.8 (t-3) -> -0.6 -> -1.4 -> -2.1 (final year, p<1e-16) — a monotone,
widening deficit. Phone (+3.3->+1.6) and continuity (+2.8->+0.9) sit ABOVE national throughout
(exiters are small; small = easier phones / better continuity) but erode toward exit. The satisfaction
slide runs AGAINST the small-practice advantage, so it is robust. Corrects an LLM "no warning signs"
result that was a windowing bug: the national mean was computed AFTER the group filter, so each group's
gap was a deviation from its own mean -> 0.0 by construction (survivors ~= national ~= 0). Complements
closure_exposed (neighbour-shock, sec 4-ish / line ~266): this is the exiting practice's OWN trajectory.
Consistent with the 2025->2026 spot check (gone-by-2026 practices -4.1pp satisfaction, p=0.02).
Caveats: exit pools closure/merger/list-recode; population-level signal, not an individual predictor;
gpps_long has no list size (size inferred).

## 4.28 Practices raising f2f against the national tide gained satisfaction (10 Jul 2026; COMPANION SESSION)

Cohort n=884 (f2f_increaser_cohort.csv); windows Jan–Feb 2024 vs Jan–Feb 2026,
fieldwork-aligned. Satisfaction gains robust to Δappointments/patient AND ΔGP-FTE/10k
(corr(Δf2f, ΔGP-FTE) = −0.01 — not a staffing artefact); GP capacity retains its own separate
positive effect. Horse race: GP-delivered f2f +0.42/SD against other-staff f2f +0.28/SD, both
independently significant. Two-wave check (2025 vs 2026): driver set essentially unchanged
(GP FTE +, deprivation −, size −, phone-ease dominant; same-day share a non-predictor both
years); continuity +1.5pp nationally while has-preferred fell −0.9pp — the pool wanting
continuity is shrinking.

## 4.29 Anima/Continuum adoption DiD: selection on trajectory, not demonstrated harm (10 Jul 2026; COMPANION SESSION)

Three estimators (unadjusted / adjusted / propensity-matched; did_anima_results.csv). Matched
DiD suggested worse satisfaction/access/continuity, BUT parallel trends fail: adopters were
already declining pre-adoption (satisfaction PRE −1.6 vs POST −0.9; continuity PRE −1.9 vs
POST −2.8). Honest read: selection on trajectory; no demonstrated satisfaction harm;
continuity may take an incremental hit on an already-falling path. Adopter flag
(latest-month Continuum) likely misclassifies mixed-supplier practices — supplier-field
opacity again (cf. §4.26).

## 4.30 Workforce panel data note (10 Jul 2026; COMPANION SESSION)

workforce_panel.{csv,parquet}: per-practice GP/nurse/DPC/admin FTE + patients, 32 quarters
2018–2026, 7,352 practices. CAVEAT: its gp_fte is TOTAL GP FTE (including registrars and
locums); fully-qualified (EXRL) is captured only for 2018 (NHS renamed the column). National
total GP FTE/10k rose 4.8→6.0 over the panel — registrar-driven, consistent with §4.21. This
file is DISTINCT from practice_workforce_2019_latest.csv (used for §4.21's fully-qualified/
trainee split); do not mix their GP definitions. LOCUM BOUNDARY (11 Jul, AMC query): the
census's fully-qualified GP FTE — and therefore our models — INCLUDES regular locums (vacancy/
absence/other cover; ~580 FTE nationally, <2% of fully-qualified) and EXCLUDES ad-hoc locums
entirely, which NHS England reports only in national annexes. Ad-hoc locum reliance is
invisible at practice level in all published data. Optional test (detailed practice file has
TOTAL_GP_LOCUM_*_FTE): whether locum-heavy FTE predicts lower continuity per GP — 30 July list.

## 4.31 GP composition: partners, salaried, locums, trainees (11 Jul 2026; AMC — locum query led here)

DATA: March 2025 census detailed practice file. Partners = senior partners + partner/providers;
salaried incl. salaried-by-other-orgs + retainers; regular locums = vacancy/absence/other cover
(ad-hoc locums NOT published at practice level — invisible everywhere, §4.30); trainees = all
training grades. Medians per 10,000: partners 2.55, salaried 1.56, locums 0.00, trainees 0.90.
Only 10% of practices carry >0.25 FTE regular locum (median 0.73/10k where present).

ALONE (bivariate, CBT sample n=4,736):

| per SD FTE/10k | Q32 | Q16 | Q1 phone ease | Q7 continuity* |
|---|---|---|---|---|
| Partners | +2.55 | +2.60 | +3.79 | +3.68 |
| Salaried | +0.93 | +0.79 | −0.17 ns | −0.98 |
| Regular locums | −0.30 ns | −0.21 ns | +0.47 ns | +0.10 ns |
| Trainees | +1.44 | +1.29 | +0.73 | — |
(*continuity alones from the first-pass sample n=5,919)

FULL MODELS (page specification; Together = external only; +Report adds Q6/Q7/Q12):

| | Q32 Tog / +Rep | Q16 Tog / +Rep | Q1 Tog / +Rep |
|---|---|---|---|
| Partners | +1.68 / +0.55 | +1.53 / +0.31 | +1.71 / +0.32 ns |
| Salaried | +1.42 / +0.96 | +1.29 / +0.71 | +1.19 / +0.52 |
| Regular locums | +0.28 ns / +0.15 ns | +0.21 ns / +0.05 ns | +0.19 ns / +0.01 ns |
| Trainees | +0.12 ns / +0.65 | +0.09 ns / +0.63 | −0.00 ns / +0.70 |
| Training flag | +2.79 / +1.89 | +3.05 / +1.90 | +3.41 / +2.06 |
All-practices replication (n=5,913): same pattern throughout.

CONTINUITY (Q7) AS OUTCOME, full external spec (n=4,790, R²=0.233): partners +2.45, salaried
+1.03, locums +0.33 ns, trainees −2.07, training flag +2.16.

READINGS: (1) Regular locums null on every outcome in every specification — but a thin variable
with the ad-hoc invisibility caveat; absence of evidence. (2) Partners and salaried GPs
near-equal on experience gross but travel by different roads: partners' association collapses
when continuity is controlled (+1.68→+0.55) — partners deliver experience through being
seeable-again — while salaried persists (+1.42→+0.96). (3) Trainee FTE adds nothing beyond the
training flag externally; the flag was carrying the §4.21 trainee story. (4) The continuity
model's paradox: training practices are continuity-POSITIVE (+2.16) while trainee FTE drags it
(−2.07) — organisational quality showing twice. (5) Composition sentence for the wider
argument: as the workforce shifts from partners toward salaried and sessional models, the thing
specifically at risk is continuity — the strongest single correlate of overall experience.
PAGES: predictors.html rebuilt on the composition split (n=4,736/5,913); mypractice.html
capacity card now shows each practice its GP mix vs the typical practice.

## 4.32 Friends & Family Test monthly layer (11 Jul 2026; COMPANION SESSION)

Built fft_gp_panel (296k practice-months, 6,502 practices, Jul 2022-May 2026) from the monthly GP FFT
xlsm files (england.nhs.uk; scripts/fetch_fft.py pulls 47 months, layout-robust parser). Per practice:
fft_pct_positive (% would-recommend), fft_responses, fft_pos_roll3 (3-mo rolling); peer line =
same size-fifth x IMD-fifth over xsec UNION xsec_supplement (so supplement practices get a peer);
eng line; all response-weighted. DELIBERATELY OUT of the analytical model: self-selected, ceiling-bound
(England ~92%), gameable, ~39% of practice-months non-submission (nulls kept as gaps, never interpolated),
correlates only ~0.4 with GPPS satisfaction (0.45 at >=50 responses). Use = timeliness/monitoring between
annual GPPS waves. England %positive 87.2 (Jul22) -> 92.3 (May26), mirroring the GPPS access recovery.
Surfaced in explore.html (fft view + schema paragraph) and mypractice.html (SVG trend: you/similar/England).

## 4.33 Data-quality findings from the reproducible cross-section rebuild (11 Jul 2026; COMPANION SESSION)

Rebuilt the cross-section from CURRENT corrected sources (scripts/build_xsec_full.py -> data/xsec_master_rebuilt.csv;
see XSEC_REBUILD_PROPOSAL.md). Three findings:
1. WORKFORCE FTE DOUBLED in the live xsec_master: gp_fte / dpc_fte / admin_fte are EXACTLY 2x the corrected
   workforce_panel (Mar 2025 — A81001: 7.41 vs true 3.71). Original build summed the workforce file's total
   AND its component rows. So gp_per10k/nurse_per10k/etc. and any displayed staffing figure are ~2x too high;
   standardised model coefficients are unaffected (uniform scaling) but absolute staffing is wrong.
   FIX: use the corrected workforce_panel values (or halve). **[Update 20 Jul 2026: finding 1 (workforce ×2) was fixed on 14 Jul, commit `8bbe440`, and re-verified — `xsec_master_2026` now matches the corrected `workforce_panel` and `xsec_master_rebuilt` to 6 dp; live pages serve corrected figures. Retained here as the record.]**
2. contact_fail provenance PINNED: contact_fail = deflection_2025 + couldnt_contact_2025 (Q12_3 "told to
   contact again another day" + Q12_4 "couldn't contact at all"); corr 1.0, mean 9.9, zero diff.
3. CROSS-SECTION BUILD GAP: ~159 practices sit in xsec_supplement rather than the main master. 126 are
   spurious drops (incl A82071 Burnett Edgar) recoverable by rebuilding against the corrected panel_merged
   (the original build used a stale GPAD extract); 33 legitimately fail inclusion (21 absent from the current
   panel, 4 <=1000 appts, 8 no IMD). The rebuild reproduces 72/98 columns EXACTLY (corr 1.0); 26 columns
   need external re-linkage (NHS Payments, Fingertips, NHSBSA EPD, ODS epraccur) — in progress; not switched over.

## 4.34 The deprivation gradient: deflection + diversion, and a need-vs-capacity decomposition (11 Jul 2026; COMPANION SESSION — individual-level equity companion to §4.22)

Individual-level national crosstabs (GPPS analysis tool, by IMD quintile) + practice-level decomposition.
Purpose: decide which experience items are worth showing (see §4.32/decision) AND probe the access-model equity story.

DEPRIVATION-GRADIENT MAP (individual-level, most vs least deprived, GPPS 2026, all 27 questions screened):
- Service-experience measures uniformly but MODESTLY worse in deprived (~3-7pp): website +7, contact exp +6,
  continuity +6, reception +5, listening +5, overall exp +5, involved +5, phone/app +3, trust/info +3.
- The BIG gaps are patient need/capability, NOT service: confidence to self-manage +13 (71 v 84),
  enough support to manage conditions +11 (64 v 75), conditions-limit-daily-life -18 (71 v 53; more in
  deprived = the morbidity gradient itself).
- Mental wellbeing (Q26) FLAT (75 v 75) -- cross-validates the practice-level r=-0.03; the one experience
  item not deprivation-confounded (see §4.32: the fair item to feature).
- Reversed: appointment-was-remote HIGHER in deprived (29 v 23) -- deprived get more remote, less f2f.
- Dental strongly inverse-care (got appt +9, experience +8) -- pattern spans services the GP does not run,
  supporting the pharmacy/dental-as-respondent-disposition control idea.

DEFLECTION + DIVERSION (practice-level, by IMD quintile): "booked an appointment" is FLAT (72->73, r+0.05)
despite ~1.5x morbidity. The shortfall is rationed two ways, BOTH ~doubling with deprivation:
  DIVERSION (told pharmacy/111/urgent care) 6.5 -> 13.5% (r +0.37);
  DEFLECTION (told to contact the practice again another day) 5.0 -> 9.8% (r +0.31).
Combined deflect+divert 11.5 -> 23.3% (least -> most deprived). Self-care advice 12.6->16.2, prescribing
19.5->24.1 also rise. Least-deprived diversion is likely OFF-survey (private care), so the true gradient is
if anything understated.

NEED-vs-CAPACITY DECOMPOSITION of deflection (practice-level, n=5,558): corr(deflection, deprivation)=+0.30,
corr(deflection, diabetes prevalence)=+0.25 (deprivation~morbidity 0.49). BOTH survive partialling:
morbidity|deprivation +0.13, deprivation|morbidity +0.21. Joint standardised model: deprivation +1.11,
morbidity +1.06, GP-FTE/10k -0.61, appts-per-capita -0.83. => deflection is the pressure valve that opens
when NEED (morbidity + deprivation, each independent) outruns CAPACITY (GPs, appointments). ECOLOGICAL
caveat: cannot show whether LTC patients THEMSELVES are deflected vs the practice deflecting everyone when
swamped -- needs the individual crosstab Q12 x deprivation x LTC status (Q38/Q41). PENDING.

NEED vs SUPPLY context (practice-level, by IMD quintile): diabetes 6.7->10.0% (1.5x) but appts/capita 1.01x
and GP-FTE/10k 0.89x (corrected) -- supply flat/lower where need highest. Deprived populations are YOUNGER
(65+ 22->13%) yet SICKER. Equal provision for unequal need = the inverse care law. And deprived PRACTICES do
MORE care planning (Q44/Q45 reversed at practice level, QOF-driven) yet deprived PATIENTS report LESS
confidence/support (Q42/Q43): more activity, still less met need.

NOVELTY: the general inverse-care-law-in-general-practice literature is deep (Tudor Hart 1971; Mercer/Watt
Deep End; Health Foundation "Tackling the inverse care law"; consultation-length BJGP 2021). Under-explored
and likely novel here: the DEFLECTION metric (GPPS Q12, added only in the 2024 questionnaire redesign)
quantified by deprivation; the paired deflection+diversion mechanism; and pharmacy/dental ratings as a
respondent-disposition control for GP satisfaction (practice GP-sat correlates +0.27/+0.37 net of deprivation
with pharmacy/OOH -- a ~halo component the practice does not control). VERIFY with a proper scoping search
before claiming novelty in the briefing/a paper.

## 4.34.1 Deflection is need-targeted; diversion is not (individual-level, 11 Jul 2026; COMPANION SESSION) — resolves the §4.34 pending item

GPPS analysis-tool crosstabs, national, exact rates computed from count/base (the tool rounds display to
1dp; bases are tens of thousands per cell -> reliable). "Deflection" = Q12 "told to contact the practice
again another day". "Diversion" = Q14 told pharmacy + 111/other NHS + urgent care.

DEFLECTION x deprivation x NEED — the sickest, in the poorest areas, are deflected most, and the need-penalty
CONCENTRATES in deprived areas:
- has-any-LTC (Q38): most-deprived 9.82% (LTC) vs 7.62% (no LTC), gap +2.19; least-deprived 5.15 vs 4.71,
  gap +0.44. So the LTC penalty is ~5x larger in the most-deprived fifth than the least.
- limiting condition (Q41): gap +2 to +4pp, bigger than any-LTC -> SEVERITY drives it.
- vulnerabilities (Q37), most-deprived: two-or-more-falls 15%, feeling isolated 14%, mobility 11%, none 8%.

DEFLECTION x CONDITION (Q39) — the pattern is the headline. Ranked deflection %:
  learning disability 11.0 (most-dep 13.1), autism 9.4, mental health 8.7, kidney/liver 8.5, neurological 8.3,
  lung 7.9 ... vs no-LTC 6.5, high BP 6.4, heart 6.7, dementia 6.0 (small base), CANCER 5.5 (lowest).
  => the COGNITIVE / COMMUNICATION / MENTAL-HEALTH conditions (learning disability, autism, mental health) are
  deflected MOST; clear-cut acute physical (cancer) LEAST. The patients least able to navigate phone triage /
  "call back tomorrow", and who most need relational continuity, are the ones most often turned away. Worst
  cell in the whole analysis: learning disability x most-deprived = 13.1%, vs cancer x least-deprived 4.4% (~3x).
  Deprivation stacks within every condition. Caveat: Q39 multi-response (conditions co-occur, not isolated);
  per-contact rate; "come back" is occasionally an appropriate "book a proper appointment", but that can't
  explain why it is worst for learning disability/autism specifically.

DIVERSION x deprivation x need (Q41): diversion RISES with deprivation (least ~4.3 -> most ~8.5, ~doubles) BUT
is NOT need-targeted -- limiting vs non-limiting gap is ~0-1pp and ESSENTIALLY ZERO in the most-deprived
(8.52 vs 8.40). So diversion tracks area/capacity (and request type) but is blind to patient morbidity --
consistent with appropriate signposting (pharmacy suits the presenting minor ailment, not the person's LTCs).

CONCLUSION for the briefing: do NOT lump deflection and diversion. DEFLECTION is the discriminatory mechanism
-- it lands specifically on the highest-need patients (learning disability, autism, mental health, limiting
conditions), hardest in deprived areas. DIVERSION is need-neutral and largely appropriate triage. The access
model's inequity is concentrated in "come back another day", not in "go to the pharmacy".

## 4.35 Briefing-session analyses: size–continuity, deflection dynamics, online access tested (21 Jul 2026; AMC signed off for banking; single-session, not yet re-run through repo scripts)

Produced for the capacity/continuity briefing (project 5; document in drafts/, gitignored). Full
methods note: drafts/briefing-analysis-notes-2026-07-21.md. Weighted GPPS bases, HC1, standard
controls (IMD, log list, %65+, rural, dispensing, region); list denominator = list_jul26 snapshot.

CONTINUITY x SIZE (2026, n=5,996, weighted): <4k/4–6k/6–10k/10–14k/14–20k/20k+ =
55.7/50.1/43.8/39.4/39.3/37.4%. MONOTONIC — no mid-size peak. Adjusted spread smallest-vs-largest
~21pp (raw ~18): deprivation confounds AGAINST small practices (mean IMD 28.1 <4k vs 20.5 20k+), so
adjustment widens the gap. Holds within IMD Q4–5 (51.8 -> 31.5 across bands). Elite >=80% cohort
median list 4,588 vs national 8,824. Unmeasured patient selection into small practices not excluded.
CONCENTRATION: patients in >14k practices 15.4% (2013) -> 40.0% (2026); >20k 3.7 -> 18.9; <6k 25.2
-> 10.5 (practice_list_history).

WORKFORCE REPLICATION (resolves the amendment check): practice_workforce_2019_latest.csv
gp_fq_fte_latest == May-2026 composition FQ exactly; 2019 column = archived-methodology series.
Per 10k: 4.70 (2019) -> 4.41 (Mar 25) = −6.2%; -> 4.52–4.54 (May 26) = +2.4–2.6%/yr; net −3.4 to
−4.0% — the §4.16 −6.4/+2.5/−4.0 figures replicate from held files. Panel gp_fte_fq (4.53/10k,
201903) is a different definition (§4.30); gives −2.7%; do not mix.

CONTINUITY x DEFLECTION (n=5,674): raw weighted r = −0.38 (diversion −0.14). Adjusted (+GP FTE,
appts/capita): −6.2pp continuity per SD deflection (p~1e−109), holds in every size band (−4.7 to
−7.0); diversion −0.9 (p=0.001, fragile). Deflection-quartile continuity 51.5 -> 32.7. Both are
capacity symptoms — co-occurrence, not a lever. CROSS-LAGGED (n=5,896): lagged continuity ->
deflection −0.091 SD (p=3.5e−15); lagged deflection -> continuity −0.129 SD (p=2.3e−28); prior-change
model null; stability r~0.6 both. Mutual, small, consistent with shared capacity driver.

REMOTE DELIVERY (Q22 practice-level, n~5,200): remote share by IMD quintile 22.7 -> 28.6%;
telephone-led (19.8 -> 25.3; video/text/message ~3% flat). corr(remote, GPAD phone share) +0.44;
corr(remote, OC rate) +0.08; IMD gradient unchanged controlling OC. Survey-vs-GPAD mode agreement is
also a validation point.

ONLINE ACCESS TESTED (extends KF15/16; CBT 2025=Mar+May, 2026=Mar–May; OC windows from
panel_merged): (a) OPERATIONAL GAINS — Δanswer-rate ~ ΔOC +1.05pp/SD (p=2e−7); ADOPTION EVENT null
(−0.14, p=0.84); ΔIVR null both. (b) DEFERRAL — cross-section deflection ~ OC −0.83pp/SD (p=1e−37),
diversion null; WITHIN-PRACTICE Δdeflection ~ ΔOC −0.19pp/SD (p=0.002), adoption null; SELECTION
runs the other way: baseline deflection -> OC growth +0.186 SD (p=6e−37) and -> adoption +3.7pp/SD —
failing front doors move online (cf. KF16 rescue), so the negative association is not favourable
selection. AMC correction applied: Q12 is patient-reported regardless of channel, so form-closure
deferral IS capturable — the "invisible online deferral" objection fails as stated. (c) HOW MANAGED —
OC growth unrelated to ΔFQ-GP and Δadmin staffing (p=0.38/0.47) but tracks Δappointments +0.21 SD/SD
(top quartile +45/1k/mo vs +12): throughput from the same staff; OC->deflection coefficient unchanged
controlling activity+staffing (−0.197 -> −0.196) => residual consistent with requests resolved
without an appointment. CAVEATS: quartile staffing means outlier-contaminated (trust the standardised
regressions); GPAD counts appointments not duration (async responses countable); workload per
clinician unmeasured.

Q7/Q6 CROSSTAB VERIFICATION (GPPS_National_Crosstab_21072026*.xlsx; banks the §4.34 "+6"):
continuity most->least deprived 38.1 -> 44.2 (gap 6.1pp; age-standardised 5.4 — age mix ~0.7pp only).
Within-age gaps: 16–24 +16pp, 25–34 +8, mid-bands +4–5, 75–84 +2, 85+ +1 — the inequity concentrates
in deprived young adults. Q6 has-preferred-clinician REVERSED: most-deprived 34.0% vs least 29.3% —
deprived patients seek continuity more, attain it less. Two quintile-filtered exports match the
unfiltered grid cell-for-cell.

POLICY-CLAIMS CHECK (briefing framing): 2023 recovery plan pairs digital with 26,000 DPC staff and
claims are operational ("frees up the phones"); 2025/26 contract: core-hours OC = "a key intervention
in the government's ambition to end the 8am scramble" (verbatim). No substitution claim exists —
critiques should test the claims made. Context: DPC roles 1.90 -> 2.78 FTE/10k 2019->2026 (+46%)
while FQ GP per patient fell.

REBUILD-LIST ADDITIONS: re-run the §4.35 change/selection/mediation models through repo scripts at
the 30 Jul rebuild; move the Q7 crosstab verification alongside §4.34.

## Timestamp correction (6 Nov 2026): call and OC times recorded in UTC during British Summer Time

About 80 practices (mostly sub-ICBs 15E Birmingham & Solihull and 15F Leeds, probably one telephony
provider) record call times in UTC during BST: on the clock-change day their 06:00-07:59 share of weekday
calls jumps from ~4% to ~27% and 08:00-09:59 falls from ~34% to ~21%. In `cbt_daytime_may.parquet`, 79
practices are flagged for May 2026 and 2 for May 2025 (new column `utc_shift`). Several OC suppliers do the
same for submissions (Anima/Continuum, Blinx, Rapid Health every BST month in 2026; eConsult Sep 2026 and
Apr-Jun 2024; most suppliers in Apr-Jun 2024); see `research/scripts/oc_timefix.py`.

Effect on earlier work: the May 2026 morning-heavy IVR measure (section 4.15, `predictors_models.py`) now
leaves out flagged practices; model E on predictors.html moves by at most 0.05 (morning IVR -0.23 -> -0.21,
n 4,741 -> 4,693). The Monday-Wednesday answering gap spans the whole working day and keeps them. The
my-practice day-of-week card is not shown for flagged practices. February/March-based measures
(`rush_both_sameday.csv`: phone rush from Feb 2026, OC rush from Mar 2026) are GMT and unaffected, apart
from 30-31 March 2026 for the affected OC suppliers.

Update (7 Nov 2026): about 20 Black Country practices (codes M87/M88/M91/M92, plus a few nearby) first
appear in the call data in April 2026, so they have no GMT months to compare against and were missed. In
September 2026 their 06:00-07:59 share is 30-64% of weekday calls against 11-20% at 08:00-09:59; in GMT
months only 8 of 4,915 practices have more 6-8am than 8-10am calls. `cbt_utc_practices` now also flags
practices with no GMT baseline when their 6-8am share exceeds both their 8-10am share and 25%. May 2026
`utc_shift` now covers 99 practices. Model E: n 4,682, R2 0.199, coefficients move by at most 0.01
(practice size becomes non-significant at +0.17). OC Hours page (Sep 2026): 4 practices leave the groups
(24/7 clinical 146 -> 145); no headline figure changes.

## ICB-level GP access vs A&E attendance (added 10 Dec 2026)

Script `scripts/ed_icb_access.py`; inputs/outputs in `data/ed_icb/` (see `run_output.txt`).
Outcome: NHS England monthly A&E (provider), Jan–May 2025 (only months whose file URLs had no
random suffix), Type 1 attendances per 1,000 registered/month, attributed to the ICB the
TRUST sits in (Fingertips trust→ICB lookup + 25 trusts added by hand for 8 ICBs Fingertips
leaves empty). Type 1 100% mapped; Type 3 only 74% (non-trust providers unmapped).
Exposures: list-weighted ICB means from xsec_master_2026 (GPPS 2025, GPAD 12m). n = 42.

Findings: Type 1 range 10.8–31.2/1,000/month. Context (IMD, %65+, rural) R2 = 0.19; IMD r +0.36.
Unadjusted, worse access goes with more ED (access sat r −0.17, contact fail +0.24) but
nothing survives IMD/age/rural adjustment. Only consistent signal: GPPS "went to A&E after
failing to get help" (r +0.32; adj beta 0.27–0.38 across specs, p 0.02–0.15) — i.e. the
self-report tracks real ED volume. Same-day share positive (rationing?) but not robust.
Cornwall/Staffs low rates = boundary flows + Type 3-heavy configuration, not data error.
Power: n=42 detects only r ≳ 0.3; literature effects (~2%, Parkinson 2021) are far smaller.
Next: monthly within-ICB panel (needs remaining 2025–26 A&E files; suffixed URLs) and GPAD
monthly by ICB; or OHID trust catchments to fix attribution.

## ICB: GP Monday squeeze vs ED Monday peak; self-referral (added 10 Dec 2026)

Script `scripts/ed_icb_dow.py`; output `data/ed_icb/run_output_dow.txt`. ED: ECDS Provider
Level Analysis 2025-26 (AMC download; extract `ecds_2526_provider_dow_source.csv`), day of
arrival by provider (all dept types), acute trusts -> ICB (88% of attendances). GP: June 2026
sub-ICB Monday measures (monday/appts_subicb_jun26.csv) -> ICB weighted by Tue-Fri calls.
YEAR MISMATCH (ED 2025-26 vs GP Jun 2026) — matched GPAD daily 2025-26 build pending
(Drive files need link-sharing).

ED Monday index (Mon / mean Tue-Fri) = 1.10 (range 1.08-1.15) vs GP calls 1.43, appts 1.15:
the Monday GP surge is NOT mirrored by an equivalent ED surge. London lowest, rural/coastal
highest. Notts 0.999 = Sherwood Forest (RK5) Monday < Tuesday, likely recording artefact.
Across ICBs: calls, appts, flex gap, answering gap unrelated to ED Monday index. GP same-day
Monday index: r +0.32 all ICBs (adj ns); ex-Notts r +0.52, adj beta +0.25 (p 0.024) — one of
five tests and outlier-dependent; could be shared Monday need rather than displacement.
HYPOTHESIS only.
Self-referral: attendance-source coding differs wildly by trust (many code 0% "Referred by
self" and use the procedure code; "Not known" varies) -> not comparable; dropped as outcome.

### Matched-year update (10 Dec 2026)
GPAD daily Oct-26 edition (AMC Drive) -> `scripts/gp_dow_2526.py` -> GP Monday indices Apr 2025–
Mar 2026 (44 complete non-bank-holiday weeks), sub-ICB -> 42 ICBs (U2G6B = former Frimley D4U1Y,
approximate). GP appts Monday index 1.12, same-day 1.32, GP same-day 1.35; ED 1.10.
ED Monday index vs GP same-day Monday index: r +0.38 (adj beta +0.17, p 0.035); ex-Notts r +0.52
(adj p 0.043); GP same-day: r +0.44 (adj +0.23, p 0.021), ex-Notts r +0.59 (adj p 0.025),
ex-Notts ex-London r +0.46 (adj p 0.10). Total appointments Monday index and same-day SHARE
unrelated. So: replicated with matched year — where GP same-day bookings surge more on Mondays,
ED Monday peaks are larger; total GP capacity flex is not related. Cannot separate shared Monday
acute need from overflow with these data. Treat as robust association, mechanism open.

## Weekends and time of day: A&E vs GP (added 10 Dec 2026)

`scripts/ed_time_of_week.py` (ECDS National Tables 2025-26, hour x day, ambulance vs walk-in);
output `data/ed_icb/run_output_time_of_week.txt`. Weekend GP provision added to
`gp_dow_2526.py`; ICB weekend fits in `ed_icb_dow.py`.

National (whole day, vs mean Tue-Fri): walk-ins Mon 1.124, Tue 1.059, Wed 0.999, Thu 0.976,
Fri 0.967, Sat 0.890, Sun 0.900. Ambulance flat (0.99-1.01 every day). Rebased to Mon-Fri mean,
ED walk-ins Mon->Fri 1.10/1.03/0.98/0.95/0.94 vs GP calls 1.40/1.08/1.00/0.96/0.95: same shape,
ED about a quarter as steep. Monday walk-in excess = 396k/yr, 84% between 08:00-17:59, peak
10:00 (+19%), starting at 08:00 (+12%). Weekends: daytime walk-ins (08-18h) 12% BELOW weekdays
despite practices being shut; weekend excess only overnight (01-05h, +15-26%).
Reading: ED walk-in demand follows the working-week help-seeking rhythm (and Monday catch-up),
not GP availability — if ED were mainly the fallback when GP is unavailable, weekend daytime
would be higher, not lower. Caveat: ECDS includes Type 3 UTC/MIU; some have reduced weekend hours.
ICB: GP Saturday share of weekly appts 0.9-2.6% (GPAD may miss PCN hub activity). ED weekend
index correlates POSITIVELY with GP weekend provision (r +0.47), attenuated by adjustment
(adj p 0.16-0.26) — no sign that weekend GP provision lowers weekend ED share.
Bank holidays: no public date-level A&E data; cannot be done without daily ECDS (DARS).

## Bank holidays and the day after: ED (UKHSA EDSS) vs GP (GPAD daily), 2025-26

Data: UKHSA ED syndromic surveillance weekly bulletins (Table 2, daily total attendances at the sentinel
Type 1 EDs, 123-151 a week) for 2025 weeks 15-17, 19, 22, 35, 50-52 and 2026 weeks 1-2, extracted with
`scripts/extract_ukhsa_edss.py` -> `data/ed_icb/ukhsa_edss_daily.csv`. GP: GPAD daily, national.
Method (`scripts/ed_bank_holidays.py`): expected = week base x normal day-of-week index (ED from ECDS
2025-26; GP from 44 clean weeks). ED counts are per reporting ED. Ordinary weekdays come out at
1.00 (SD 0.028, n = 36), so differences of about 5% or more are beyond noise.

| | ED actual / expected | GP all | GP same-day |
|---|---|---|---|
| Spring/summer BH Mondays (4) | 0.83-0.87 | 0 | 0 |
| Tuesday after (4) | 0.98-1.03 | 1.03-1.05 | 1.22-1.24 |
| Mon + Tue combined | 0.92-0.95 | ~0.50 | |
| Good Friday | 0.97 | 0 | 0 |
| Christmas Day / Boxing Day | 0.70 / 0.95 | 0 | 0 |
| Sat 27 Dec | 1.11 | | |
| New Year's Day / Fri 2 Jan | 0.91 / 1.07 | 0 / 0.86 | 0 / 1.07 |

- With general practice closed, ED attendances fell: a bank-holiday Monday looks like a weekend day,
  not like a normal Monday. The attendances "lost" on the bank holiday were not made up on the Tuesday.
- On the day after, GP same-day appointments were 22-24% above a normal Tuesday (catch-up). ED showed
  no matching rise.
- Christmas: Christmas Day 30% low, Christmas Eve 22% low, Sat 27 Dec the busiest relative day (+11%).
  The Christmas-week bases are borrowed from adjacent weeks and the sentinel set changed (151 EDs), so
  treat these as approximate.
- Consistent with the weekend and Monday findings: ED demand follows the working-week rhythm of daily
  life, not GP opening. Caveat: bank holidays change work, school and travel too, so this does not
  isolate a GP-access effect; Type 1 sentinel EDs only; national, not local.

### Adding GP phone calls (cloud telephony, daily) to the bank holiday analysis

`scripts/ed_bank_holidays_calls.py`: fixed panel of 3,049 practices reporting in every month Apr 2025-Jan 2026
(of 4,839), so composition change does not drive the results. Normal day-of-week index from 35 clean weeks
(Monday calls = 1.38 x Tue-Fri mean). Clean-day SD 0.027.

| Tuesday after a Monday BH (4) | ratio to a normal Tuesday |
|---|---|
| A&E (Type 1) | 0.98-1.03 |
| Same-day appointments | 1.22-1.24 |
| Inbound calls | 1.27-1.40 |
| Calls abandoned in the queue | 1.50-1.76 |
| Callbacks requested | 1.65-1.86 |

Share of calls abandoned: 10-12% on those Tuesdays vs 8.8% on a normal Tuesday (10.5% on a normal Monday).
In Tue-Fri terms the post-BH Tuesday's call volume (1.37-1.51) exceeds a normal Monday (1.38), yet A&E
stays at a normal Tuesday level. Christmas week: calls fell more than A&E (24 Dec calls 0.48, A&E 0.78).

### Adding online consultations (OC, daily) - Christmas 2025 and the 2026 spring bank holidays

`scripts/ed_bank_holidays_oc.py` -> `data/ed_icb/gp_oc_bank_holidays_2526.csv`. Daily OC in the repo covers
Apr-Jun 2024, Jan 2025, Dec 2025-Jun 2026 and Sep 2026, so not the 2025 spring/summer bank holidays.
Fixed panel of 5,886 practices with submissions every month Dec 2025-Jun 2026. Normal OC Monday = 1.56 x Tue-Fri.
- Bank holidays: OC 1-4% of normal (practices switch OC off), calls 7% (21% on Good Friday).
- Day after a 2026 Monday BH (7 Apr, 5 May, 26 May): OC 1.29-1.41, calls 1.24-1.37, abandoned 1.42-1.73,
  same-day appts 1.23-1.26. Same catch-up pattern as 2025. ED for these days not yet available (needs 2026
  UKHSA bulletins weeks 14, 15, 19, 22).
- Christmas: OC fell further than ED in the run-up (24 Dec OC 0.38, ED 0.78). Fri 2 Jan OC 1.24, Sat 3/Sun 4 Jan
  OC 1.43/1.37 of a normal weekend day (small base), ED 1.07/1.04/0.97.

### 2026 spring bank holidays: ED added (UKHSA 2026 weeks 13-16, 19, 22)

Replicates 2025. Clean-day ED SD now 0.025 (n = 59).

| | Good Fri 3 Apr | Easter Mon 6 Apr | 4 May | 25 May |
|---|---|---|---|---|
| ED on the BH | 0.98 | 0.88 | 0.85 | 0.83 |
| ED day after (Tue) | | 1.01 | 1.03 | 0.95 |
| OC day after | | 1.41 | 1.40 | 1.29 |
| Calls day after | | 1.36 | 1.37 | 1.24 |
| Abandoned calls day after | | 1.69 | 1.73 | 1.42 |
| Same-day appts day after | | 1.25 | 1.25 | 1.23 |
| ED Mon + Tue combined | | 0.94 | 0.94 | 0.89 |

Across 7 Monday bank holidays (2025 + 2026): ED on the BH 0.83-0.88; ED on the Tuesday 0.95-1.03; GP
contacts on the Tuesday +24-41%, abandoned calls +42-76%.

### Literature on bank holidays and GP availability vs ED (supplied Dec 2026)

- **Scottish Government, "Improving health and social care service resilience over public holidays: data
  analysis"** (2016/17 data). When practices close for the 4-day Christmas/New Year breaks, the displaced demand goes
  to NHS 24 and Primary Care Out of Hours: both rise by up to 60% on days 3-4, and NHS 24 calls on the
  Monday and Tuesday after are above a typical weekend. A&E attendances fall gradually over the 5 days before
  Christmas and return to the usual pattern afterwards. NHS 24 sent proportionally slightly fewer callers to A&E or
  an ambulance on public holidays. Emergency admissions rose steadily once practices reopened. Matches our
  England finding (ED does not rise when practices close); suggests the missing piece in our analysis is
  NHS 111 and GP out-of-hours activity.
- **Buckingham-Jeffery et al. 2017, BMC Public Health 17:477** (PHE GP in-hours syndromic surveillance).
  Method paper: day-of-week and public-holiday scaling factors from clean weeks ("extended working day
  moving average"), the same logic as our expected-value method. Their example assumes the Tuesday after a
  bank holiday Monday behaves like a normal Monday. In our data post-BH Tuesday calls are 1.24-1.40 x a normal
  Tuesday, about 1.34-1.51 of the Tue-Fri mean vs 1.38-1.41 for a normal Monday, so this is roughly right.
  UKHSA's "7-day moving average adjusted for bank holidays" in the EDSS bulletins is this family of methods.
- **Jamieson, Gravelle & Santos 2025, Health Policy 105330** (HES A&E 2018/19, 10.16M adult Type 1
  attendances, 6,668 practices). Individual-level. 9.3% of attendances avoidable (NHS definition), 21.8%
  clinically inappropriate (their definition). Practice same-day booking (GPPS %) is associated with
  lower probability that an attendance is inappropriate: -0.00019 per percentage point, i.e. about -0.26
  percentage points per SD (13.9 pp) against a 21.8% mean. Extended hours at the time of attendance gave
  about 0.5 pp less inappropriate attendance in evenings and weekends; overall extended-hours provision showed
  no association. Individual factors (age, deprivation, distance) matter far more than practice factors.
  Outcome is the share of attendances that are avoidable, not the attendance rate. Consistent with our
  small/null ICB associations: access effects exist but are small at population level.

### GP out of hours (UKHSA GP OOH syndromic surveillance), 2025 bank holidays

`scripts/extract_ukhsa_gpooh.py` -> `data/ed_icb/ukhsa_gpooh_daily.csv` (2025 weeks 15-17, 19, 22, 35, 50, 52;
later bulletin kept where dates overlap). `scripts/ed_bank_holidays_ooh.py` -> `ooh_bank_holidays_2025.csv`.
Normal OOH day-of-week index from only two clean weeks (7-13 Apr, 8-14 Dec): Mon 1.16, Tue-Fri ~1.0,
Sat 1.52, Sun 1.33. Sentinel providers; contacts include phone consultations.

| | OOH vs normal same day | ED vs normal same day |
|---|---|---|
| Monday BHs (4) | 1.26-1.30 (+7.3k to +9.1k contacts) | 0.83-0.87 (-4.8k to -6.5k) |
| Tuesday after (4) | 1.07-1.08 | 0.98-1.03 |
| Weekend after a Monday BH | 0.85-0.97 | 0.96-1.00 |
| Good Friday | 1.65 (+17.1k) | 0.97 |
| Christmas Day | 0.88 | 0.70 |
| Boxing Day (Fri) | 1.58 (+16.1k) | 0.95 |
| Sat 27 Dec | 1.24 | 1.11 |

Bank holiday demand goes to GP OOH (a BH Monday looks like a Saturday for OOH), not ED, matching the Scottish
NHS 24/OOH analysis. On the Tuesday after, OOH stays slightly raised, presumably that evening's overflow from
the in-hours catch-up. Christmas Day is quiet for every service.

### NHS 111 (UKHSA remote health advice), 2025 bank holidays

`scripts/extract_ukhsa_111.py` -> `data/ed_icb/ukhsa_111_daily.csv` (triaged calls, completed 111 online
assessments; 2025 weeks 16, 17, 19, 22, 35, 50-52). `ed_bank_holidays_ooh.py` now covers OOH and 111 ->
`ooh_111_bank_holidays_2025.csv` (replaces `ooh_bank_holidays_2025.csv`). The 111 normal pattern comes from
December weeks only (8-21 Dec): calls Mon 1.17, Sat 1.54, Sun 1.33 x Tue-Fri, almost identical to GP OOH.

| | ED | GP OOH | 111 calls | 111 online |
|---|---|---|---|---|
| Monday BHs (4) | 0.83-0.87 | 1.26-1.30 | 1.28-1.31 (+15k to +18k) | 0.82-0.97 |
| Tuesday after | 0.98-1.03 | 1.07-1.08 | 1.05-1.09 | 1.01-1.16 |
| Weekend after | 0.96-1.00 | 0.85-0.97 | 0.86-0.95 | 0.73-0.97 |
| Good Friday | 0.97 | 1.65 | 1.70 (+34k) | 1.48 |
| Christmas Day | 0.70 | 0.88 | 0.93 | 0.69 |
| Boxing Day | 0.95 | 1.58 | 1.61 (+31k) | 1.34 |
| Sat 27 Dec | 1.11 | 1.24 | 1.21 | 1.51 |

On a BH Monday, 111 triaged calls rise by about 16k and OOH contacts by about 8k, while sentinel ED falls by about 5-6k.
111 online assessments don't rise on BH Mondays (their normal Monday is already high), but do on Good Friday and
Boxing Day. The weekend after a BH is quiet for 111 and OOH, so some demand is brought forward. Closure demand goes
to 111 and then OOH, as in Scotland (NHS 24 -> PC OOH).

### Data now in the repo for reruns (Dec 2026)

- `data/ed_icb/gpad_daily_subicb.parquet` (1 MB): GP appointments per sub-ICB per day, May 2024-Oct 2026
  (all, same-day, GP same-day, attended), built by `scripts/build_gpad_daily_subicb.py` from the NHS England
  Appointments in General Practice daily zip (Oct 2026 edition; 55 MB zipped, 1.3 GB unzipped, not committed).
  `gp_dow_2526.py`, `ed_bank_holidays.py` and `ed_bank_holidays_oc.py` read it directly; outputs identical.
- `data/ed_icb/ecds_national_tables_2526.xlsx`: ECDS National Report Tables 2025-26 (default input of
  `ed_time_of_week.py`).
- Not committed: the UKHSA bulletin PDFs (daily figures extracted to the `ukhsa_*_daily.csv` files) and
  the 61 MB ECDS provider-level CSV (the extract used is `ecds_2526_provider_dow_source.csv`).

### Practices that keep online consultations open on a bank holiday (2026)

Daily dated OC files start with December 2025 (2025 "By Day and Time" files are month x weekday totals only, so
the 2025 bank holidays cannot be used). Added `data/panel/oc_daytime_2026-08.parquet` and `oc_daytime_2026-09.parquet`
(`scripts/build_oc_daytime_month.py`). Analysis: `scripts/oc_open_bank_holiday.py` ->
`data/ed_icb/oc_open_bank_holiday_practices.csv`, `run_output_oc_open_bank_holiday.txt`.

Events: Monday BHs 6 Apr, 4 May, 25 May, 31 Aug 2026 (primary); New Year's Day -> Fri 2 Jan (secondary).
Each practice compared with its own normal same-weekday pair (4 nearest clean weeks). Eligible: >= 10 OC on a
normal Monday and >= 50 calls on a normal Tuesday. "Open" = holiday OC >= 25% of normal (mean 40%); "off" = none.

| Pooled, 4 Monday BHs | Off (11,558 practice-events) | Open (1,105) |
|---|---|---|
| Next-day calls, % of normal | 139 | 142 |
| Next-day abandoned calls | 185 | 191 |
| Next-day OC | 145 | 137 |
| Next-day calls + OC | 141 | 142 |
| Both days calls + OC | 64 | 68 |
| Normal OC share of contacts | 23% | 9% |

Regression (event FE, OC-share quartile, size; SEs clustered by practice), open vs off:
next-day calls +0.4% (95% CI -1.6 to +2.4); next-day calls + OC +0.0% (-1.5 to +1.6); both days together +5.3%
(+4.1 to +6.5). Same pattern within every OC-share quartile and at every holiday.
Keeping OC open does not reduce the next-day catch-up; holiday submissions add to demand rather than replacing
Tuesday demand. Open practices are mostly low-OC-use (9% of contacts) and their suppliers vary (PATCHS, Silicon
Practice, Blinx ~22-26% open; Accurx and TPP ~9%; eConsult 2%), consistent with OC simply left switched on.
Only 92 practices were open on all 4 holidays. Observational: practices choose whether to stay open.

### Scale of each service (for the write-up)
Typical volumes used to show that equal percentages are very different numbers:
GPAD appointments 1.48m a weekday, same-day 655k (Apr 2025-Mar 2026, national sum of gpad_daily_subicb.parquet,
weekdays with >800k); CBT inbound calls 1.49m a weekday across 4,902 practices, Monday 1.91m (Mar 2026); OC
submissions 433k a weekday across 6,025 practices (Mar 2026); UKHSA 111 triaged calls 50k, OOH 25k, sentinel ED 35k
(Tue-Fri medians of the bulletin dailies); Type 1 A&E England 1.35m a month, about 45k a day (Jan-May 2025).
GP appointments are about 33 per Type 1 attendance. A 24% Tuesday-after-BH rise in CBT calls is about 360k calls,
8x a day's Type 1 A&E; 1% of those as A&E attendances would be +8% A&E, against SD 2.5%.

### Literature: GP access and A&E (full texts read)
- Cowling et al. 2013, PLoS One, doi 10.1371/journal.pone.0066699. 7,856 practices, 2010-11. Outcome: self-referred,
  discharged Type 1 visits (39.3% of all 11.5m visits). Most vs least accessible quintile (GP within two weekdays):
  RR 0.898. Authors' own estimate: bringing the bottom quintile up gives 111,739 fewer visits a year, about 1% of all
  visits by these practices (about 300 a day nationally).
- Whittaker et al. 2016, PLoS Med, doi 10.1371/journal.pmed.1002113. 56 Greater Manchester practices with 7-day
  access vs 469. 33,519 extra appointments used in 2014. Minor patient-initiated visits -26.4% (-38.6 to -14.2),
  about 10,900 a year; total visits -3.1% (-6.4 to +0.2, p 0.069). Patient-initiated -31.9% while "other referral"
  +33.8% (Table 3), so part of the fall may be a shift between referral codes.
- Gaughan et al. 2022, BMJ Open, doi 10.1136/bmjopen-2021-055976. GPs in EDs, 40 EDs, 2018-19: no effect on volume
  of attendances or 4-hour waits.
- Ismail et al. 2013 BJGP, doi 10.3399/bjgp13X675395 (full text read). 34 studies, mostly before-after or
  cross-sectional (SIGN 3). Negligible effect on A&E attendance for all interventions; GP co-operative evidence
  conflicting; 25-55% of attenders "could have been treated" in walk-in/MIU settings but no evidence that redirection
  happens. Authors suggest more urgent care access points may uncover demand that was not previously presented.
- Dolton & Pathania 2016 (J Health Econ 49:193-208): only the 2-page CentrePiece summary read (CEP cp482). 4 central
  London practices open at weekends vs 30 controls: A&E attendances -9.9%, weekends about -18%, non-urgent -19.9%,
  urgent unchanged; admissions after A&E in older patients -8%.
- Not yet read in full: Dolton & Pathania journal paper, Cecil et al. 2016 (Pediatrics).
- Jamieson, Gravelle & Santos 2025, author deposit read in full. Additional points: ED attendances and the share
  avoidable are both highest on weekdays 08:00-18:00 (and around noon at weekends), when practices are open; early
  morning has the fewest and the lowest avoidable share. 44.3% of attendances were in core practice hours, 40.9%
  outside core and extended hours, 14.7% in slots where extended access might have been available. Cites Parkinson
  et al. 2020 (2015/16 practice data): avoidable ED weakly associated with clinical quality and phone access, not
  with same-day appointments. Conclusion: extended hours overall not associated with avoidable attendance; small
  reduction when extended hours were running at the time.
- IPPR press release, 13 Jul 2023 (no full report): GPPS. Of patients who tried and did not get an appointment,
  7.6% (2021) and 12.2% (2023) said they went to A&E, "equivalent of" 282,000 and 696,000 people. 16% of those who
  tried did not get an appointment in 2023 (10% in 2021).
- TBI, Large, Ward, Refsum, Atkinson, "Preparing the NHS for the AI Era: Why Smarter Triage and Navigation Mean Better
  Health Care", March 2025. A&E claims and their sources: "Almost 40 per cent of people attending A&E could have been
  seen in primary care" (ref 9: HSJ article quoting an A&E chief); "Eighty per cent of patients who failed to get a
  GP referral end up going through alternative routes such as A&E" (ref 10: Healthwatch news item, 2023); "1.9 per
  cent of GP-registered patients aged 16 or over reported visiting A&E due to a lack of a GP appointment" (ref 94:
  GPPS 2023). £340m is a staff-time productivity estimate for receptionists and 111 call handlers, not an A&E saving.
  The 1.9% matches IPPR (12.2% of the 16% who failed). Over a year that is about 2,000 people a day, if all went to a
  Type 1 department, about 4% of Type 1 attendances; no breakdown by department type.
- Cowling et al. 2014 BJGP, doi 10.3399/bjgp14X680533 (full text, PMC4073729). GPPS 2012/13: 1.6% of respondents went
  to A&E or a walk-in centre after failing to get a convenient appointment on their last attempt. Ratio 0.0167 A&E
  per GP consultation x 345.6m consultations (extrapolated) = 5.77m, 26.5% of 21.7m unplanned attendances of all
  types (sensitivity 17.5-37.2%). Assumes the last attempt is representative and A&E propensity independent of how
  often people try. Authors: exploratory; "does not necessarily follow that ensuring timely access will reduce the
  occurrence of A&E attendances"; better access could induce demand.
- Cowling et al. 2018 BMJ Qual Saf (abstract): 8,124 practices 2011/12-2013/14; 1 SD (9 points) better appointment
  experience -> 1.8% fewer A&E visits (301,174 a year); "may only have modest effects".
- Doc updated with these, the 40% origin (Keogh 2013 "discharged requiring no treatment") and TBI/IPPR.

### ICB analysis: continuity and GP partners added to the write-up
Continuity (GPPS sees preferred clinician) was already in ed_icb_access.py but left out of the doc: r -0.06,
adjusted +0.04 SD (-0.26 to +0.34), p 0.81. Added partner measures from gp_composition_mar25.csv (practice
partner FTE; qualified GP FTE = partner + salaried + locum): partner FTE per 10,000 (ICB mean 2.48, range
1.88-3.11) r -0.14, adjusted -0.09 (-0.52 to +0.34), p 0.70; partners' share of qualified GP FTE (mean 55.7%,
range 40-69%) r -0.07, adjusted -0.08 (-0.41 to +0.24), p 0.62. Existing results unchanged (max diff 0.0).
ICB demand measures from cloud telephony added (Jan-May 2025, practices reporting all 5 months: 2,869, 47% of
registered patients): inbound calls per 1,000 a month (ICB mean 620, range 454-851) r +0.08, adjusted -0.04
(-0.53 to +0.46) p 0.88; abandoned in queue per 1,000 (mean 54) r +0.15, adjusted +0.15 (-0.16 to +0.47) p 0.34;
abandoned % of inbound (mean 8.8%, range 7.0-11.4) r +0.11, adjusted +0.15 (-0.14 to +0.45) p 0.31.

## Practice-level capacity vs A&E-after-failing: re-run (10 Dec 2026)

Script: `scripts/practice_capacity_ae_fail.py`. Output: `data/ed_icb/practice_capacity_ae_fail.csv`, `run_output_practice_capacity.txt`.
WLS weighted by list size, HC1, all variables z-scored; `y ~ same_day_share + appts_per_head + imd + pct65plus + rural + nonwhite_pct`.

| Outcome | n | same-day share | capacity (appts/head) |
|---|---|---|---|
| ae_pop (went to A&E after failing, % of all respondents; mean 0.79%) | 4,669 | -0.031 (p 0.09) | -0.027 (-0.069 to +0.016, p 0.22) |
| ae_after_fail (% of those failing; mean 6.41%) | 4,902 | -0.048 (p 0.008) | +0.011 (p 0.59) |
| contact_fail | 5,719 | +0.044 (p 0.009) | -0.075 (-0.116 to -0.034, p < 0.001) |
| pt_same_day | 5,980 | -0.123 (p < 0.001) | +0.106 (+0.068 to +0.144, p < 0.001) |

Sensitivity of capacity -> ae_pop: all controls weighted -0.027 (p 0.22), unweighted -0.053 (p 0.001); IMD only -0.108 / -0.111 (p < 0.001).
**The 7 Jul figure (-0.070, p < 0.001) was not reproduced: the association depends on weighting and controls (mostly confounded by deprivation).** Capacity is robustly associated with fewer failed contacts and more same-day appointments. Reported in the doc's ICB section with these caveats.

## Mackey claim: A&E +6% in Sept 2026 "related to better access to primary care" (10 Dec 2026)

Reported (secondary source; PAC transcript not reachable from session): Sir Jim Mackey told the Public Accounts
Committee urgent demand was ~6% higher in Sept 2026 than Sept 2025, "We think it's related to better access to primary care."
`scripts/gp_vs_ae_yoy.py` -> `data/mackey/`. Type 1 YoY (NHSE commentary, per calendar day) vs GPAD YoY per working day:
Feb26 2.1 vs 4.2; Mar26 1.9 vs 3.5; Apr26 3.0 vs 6.1; Aug26 3.8 vs 6.1; Sep26 6.0 vs 6.4 (same-day 8.6).
Emergency admissions flat (-1.6 to +0.5%). GP growth similar in Apr/Aug/Sep but A&E growth 3.0/3.8/6.0.
ECDS 2025-26: 5.6% of attendances "referred by member of primary health care team" -> GP referrals growing 6%
would add ~0.3 pp of A&E growth; to explain 6% alone they would have to roughly double. Caveat: patients told by
their GP to go to A&E may be recorded as self-referred.
Primary sources for the claim (from AMC's essay "GP access, neighbourhood care and hospital demand", Nov 2026):
PAC 2 Nov 2026 Q35-37 https://committees.parliament.uk/oralevidence/18224/html/ ("We think that it is related to better
access to primary care" ... "we cannot say for definite what it is"; Q37: no evidence of disproportionate growth in hospital
care relative to volume growth in primary care and 111); PAC 16 Nov 2026 Q92 https://committees.parliament.uk/oralevidence/18308/html/
("largely driven by better primary care access"). Essay's referral arithmetic (5.1% GP-referred, appts 33.1m -> 35.1m,
~7,100 of 134,521 extra attendances, ~5%) agrees with ours (5.6% share, ~0.3 pp of 6%). Essay adds Jan 2026: Type 1 +5.6%,
Type 1 admissions -1.2%; GPAD Jan 2026 +4.1% per working day.
ICB test (scripts/gp_ae_growth_icb.py, data/mackey/run_output_icb.txt): Sept 2025 -> Sept 2026, 42 ICBs (pre-2026
boundaries; GP sub-ICBs mapped back), 120 Type 1 providers in both years, RVJ merged into RA7 (Bristol NHS FT).
Like-for-like Type 1 +6.5% (incl. booked +6.0%). GP appointment growth by ICB 2.2-13.4%. A&E Type 1 growth vs GP
growth: r -0.00, slope -0.04 pp per pp (95% CI -0.57 to +0.48), p 0.87; vs same-day growth r +0.09, slope +0.04
(-0.20 to +0.28); Type 1 incl. booked: r +0.02 / +0.13, slopes 0.00 / +0.07, all CIs span 0. All-types outcome gave
+0.90 (p 0.03) but is an artefact of UTCs transferring from unmapped independent providers into trusts (Nottingham,
Birmingham, SE London, Warrington) - not valid. No between-ICB support for GP-access-driven A&E growth.
ECDS by age (scripts/ecds_age_growth.py): Type 1&2 age shares Sept 2025 (supplementary) vs Sept 2026 (Activity file),
applied to +6.0% MSitAE Type 1 growth. Implied growth: 0-4 +9.2%, 5-14 +11.7%, 15-24 +10.6%, 25-44 +5.8%, 45-64 +5.5%,
65-79 +3.2%, 80+ -0.2%. Under-25s are 29% of attendances but ~50% of the rise; 65+ ~8%. Caveats: provider cohorts
differ between files; ECDS admitted counts not comparable (2026 file -17% vs flat MSitAE admissions); chief complaint
groups redefined in 2026.

## 2026-12-10: correction to the 40% figure paragraph

The doc and page said the Keogh 2013 "discharged requiring no treatment" count "includes patients who were investigated to exclude serious illness". That is not established. The figure matches the treatment field of the A&E record, whose codes include observation and ECG as treatments as well as "advice/guidance only" and "none"; whether an investigated patient is in the 40% depends on how the department coded the attendance. The review reported 40% discharged with no treatment required and said many could have been helped closer to home; it did not count unnecessary attendances. Added the stricter national count from McHale et al. 2013 (11.7% of 15.06 million attendances in 2011-12: self-referred, no investigation, no treatment or advice only, discharged home). Source of the correction: a separate check of the review wording (via a later paper quoting it), the HES A&E code list and McHale et al. read in full.

## 2026-12-10: under-25 share by ICB against GP same-day growth (scripts/ecds_age_icb.py)

Question: did practices doing more routine or proactive work leave fewer same-day appointments, so that young people went to A&E instead? GPAD has no patient age, so same-day growth relative to all appointments is used as a proxy ("displacement" = growth in all appointments minus growth in same-day appointments, Sept 2025 to Sept 2026).

ECDS files checked: the monthly files (Sept 2025 supplementary, Sept 2026 Activity) give age by provider but no cross of age with attendance source or time of day; the 2025-26 annual national tables give one-way breakdowns only (age, source, time of day) and end in March 2026. So age by referral source or arrival time cannot be tested with published files.

Same 122 ECDS providers in both files; under-25 share of Type 1&2 attendances 28.8% -> 30.0%. 42 ICBs. Same-day appointments grew faster than all appointments in 34 of 42 ICBs (mean displacement -2.3 points). Change in under-25 share against displacement: r -0.11, slope -0.047 pp per point (95% CI -0.115 to 0.021), p 0.18; the sign is opposite to the displacement explanation. Against same-day growth: r +0.08, p 0.27. Implied under-25 growth gives the same pattern. Dropping the ICB with the largest share change (E54000040, +7.2 pp) does not change this. Outputs: data/mackey/ecds_age_icb.csv, ecds_age_icb_results.csv, run_output_age_icb.txt.

## 2026-12-10: GP Patient Survey by age, 2025 against 2026 (data/mackey/gpps_age_comparison_2025_2026.csv, supplied by AMC)

Tests whether people aged 16-24 reported worse access in 2026 while other groups improved. Columns: poor experience of contacting the practice (Q16 fairly/very poor), waited too long (Q21), share in the Q15 situation (could not contact or did not know the next step), A&E among those in Q15, A&E as a share of the whole age band, told to contact another day.

16-24: poor contact 17.2% -> 14.1% (-3.0 pp; other working-age bands -2.6 to -3.3); waited too long 32.5% -> 30.9% (-1.6); in the Q15 situation 20.2% -> 18.4% (-1.8); A&E among those 5.7% -> 5.8% (+0.1); A&E as a share of all 16-24 respondents 1.15% -> 1.07%; told to contact another day 9.6% -> 8.0% (-1.6; 25-34 -2.9, 35-44 -2.2). Every age band improved on every access measure. Young adults did not report worse access, and the share saying they went to A&E after failing to get help fell slightly.
Limits: fieldwork is early in each year, so the 2026 survey precedes most of the 2026 rise (Apr-Sep); respondents are 16+, so the 0-4 and 5-14 groups (part of the under-25 rise) are not covered; self-report with low response among young adults.

## 2026-12-10: NAO 2017 finding checked against the report

Source: NAO, Improving patient access to general practice, HC 913, 11 January 2017 (full PDF supplied by AMC). Para 2.4: 14% of practices opened for 45 core hours or less in October 2015; "On average, there were 22 more A&E attendances per 1,000 registered patients (8%) at practices open for 45 core hours or less per week, after adjusting for differences in patients' age and sex." This is the NAO's own regression analysis (Appendix Two, paras 5-6: opening times October 2014 and 2015, GPPS 2014-15 and 2015-16, payments, staffing; regressions "controlled for patient profiles at each practice, staffing levels and some practice and clinical commissioning group-level characteristics"). The report does not name the A&E dataset. Para 3.9: higher enhanced service funding associated with fewer major A&E attendances (about £1,700 per attendance avoided); para 3.22: more non-GP clinical staff associated with fewer major A&E attendances. Summary para 4: the Department and NHS England "have not fully considered the consequences and cost-effectiveness of their commitment to extend access". The doc previously said "fewer than 45 hours" and "had not evaluated"; corrected.

## 2026-12-13: to follow up — 111 Directory of Services and same-day primary care capacity

Not yet in the analysis; held here to update later. A provider of GP-led urgent care (LinkedIn comment on the
Substack post, Dec 2026) described its service being oversubscribed about five times its capacity in one month.
Patients that NHS 111 had triaged as needing same-day treatment, for whom the Directory of Services (DoS) offered
that service first, were rejected for lack of capacity and usually sent to a UTC or ED instead, although primary
care would have been suitable. They also reported that commissioners preferred to fund UTC/ED capacity although
the service's GP appointments cost a third to a tenth as much (not verified), and a 98% "intervention rate" for
their ARI hub: no GP, 111, UTC or ED appointment within 7 days of an ARI hub appointment (no comparator).

Why it matters: a route from same-day urgent primary care capacity to A&E that the analysis's access measures
(in-hours appointments, staffing, GPPS, practice calls) do not capture. IUC ADC records the outcome recommended, not
whether the first DoS service could accept the patient; national/contract-area totals would hide a local
shortfall; redirected patients going to UTCs are outside the Type 1 counts.

Open questions before adding a limitation: is this a local DoS arrangement or general? Are DoS rejections /
"no capacity" returns recorded anywhere countable (DoS reporting, IUC ADC, local CAS data)? Ask permission before
naming the provider.

## 2026-12-14: weekend before bank holidays, growth by department type, questions section

Script: `scripts/ed_weekend_and_type_growth.py`. Added to the A&E analysis (doc rev 462) with a new section,
"Questions raised in discussion" (commenters not named).

- Easter weekends 2025 and 2026 (only weekends with daily EDSS data around a Monday bank holiday): Type 1 as % of
  expected — Good Friday 96.8/97.9, Saturday 103.8/103.4, Sunday 98.4/97.8, Monday 83.4/87.7. Ordinary Saturdays
  median 97.5% (range 94.6–101.6, n=13). Suggestive only.
- ECDS 2025-26 national day/hour table (source of Monday and weekend figures) covers all department types:
  26.6m attendances, 64.9% Type 1, 1.9% Type 2, 33.2% Types 3 & 4. The analysis now says so.
- September 2026 vs 2025, monthly A&E, all providers: Type 1 unbooked +6.5%; Type 1 incl booked +6.0% (the figure
  in the commentary table); Type 3 unbooked +6.0%; all types +6.4% unbooked, +5.8% incl booked. The rise did not
  move between department types.
- ECDS 2024/25 -> 2025/26: Type 1 +1.5% (17.03m -> 17.29m); Types 3 & 4 +6.4% (8.32m -> 8.85m), partly new or
  reclassified units.

## 2026-12-14: GPPS Q15 — what people did after failed contact (scripts/gpps_q15.py)

Prompted by discussion (failed GP contact and UTC/Type 3 use). Extract `data/gpps_q15_practice.csv` (GPPS 2025
and 2026 practice files, weighted counts); output `data/run_output_gpps_q15.txt`.

Q15 "What did you do when you couldn't contact your GP practice or didn't know what the next step would be?"
(multi) is asked of Q11 phone dropouts/unanswered AND all three non-"Yes" Q12 answers (No; told to contact
again; couldn't contact): base matches within 2% both years. NB the earlier ICB `contact_fail` measure
(Q12 told again + couldn't contact) covers under half of the Q15 group.

1. National. Asked Q15: 20.0% of those who contacted (2025), 17.9% (2026). Q15 group mix 2025 -> 2026: phone
   dropouts 12.9 -> 9.5%, didn't know next step 39.6 -> 47.0%, told to contact again 41.6 -> 37.1%,
   couldn't contact 5.9 -> 6.3%. Went to A&E: 6.7% of Q15 group = 1.34% of everyone who contacted (2025),
   1.22% (2026); UTC 0.88% -> 0.76%; phoned 111 2.02% -> 1.70%. Self-reported, last contact (any reason, up to
   12+ months earlier). Comparable to Cowling 2014's 1.6% (GPPS 2012/13). Fell while A&E attendances rose.
2. ICB levels (2025, n=42; Type 3 n=39 with mapped Type 3): nothing associated with Type 1 after adjustment.
   Type 3 rate vs % of Q15 group saying UTC: r +0.27, adj beta +0.29 (−0.01 to 0.59), p=0.05; vs % of
   contacted saying UTC p=0.10. Share failing / asked Q15 not associated with Type 3 (r 0.02). Reading: where
   UTCs are available, people who fail use them (supply), not more failure -> more Type 3.
   ICB range: asked Q15 13.6–27.5%; A&E per contacted 0.39–2.73%; UTC 0.17–2.21%.
3. ICB change 2025 -> 2026 vs Type 1 growth Sept 25 -> Sept 26 (n=40; E54000052/53 vs 63/64 code change
   unmatched): change in A&E-after-failure r +0.22 (p=0.17) with Type 1 incl booked growth; asked Q15
   r +0.07; UTC r +0.06. No relationship.
4. Practice level (2025, n=5,078 with >=50 weighted contacts; WLS by contacted; per 1 SD): going to A&E after
   failure (mean 1.25 per 100 contacted) higher with deprivation (+0.31) and lower with % 65+ (−0.35) and
   continuity (−0.42); same-day share −0.07 (p=0.04); appointments per head and OC volume null. UTC similar
   (continuity −0.29, deprivation +0.22, OC volume −0.05, same-day −0.06). Continuity and Q15 come from the same
   survey respondents, so part of the continuity association is shared measurement (people who get their
   preferred GP rarely fail to get help): asked Q15 −4.9 per SD continuity.

## 2026-12-14: GPPS series 2018–2026 — went to A&E after not getting an appointment / help
(scripts/gpps_ae_after_fail_series.py -> data/gpps_ae_after_fail_series.csv)

Share of everyone who tried to get an appointment / contacted the practice who said they went to A&E afterwards.
Three question versions, not comparable across the breaks:

| Year | Version | Asked (% of all who tried) | Went to A&E (% of all) | UTC (% of all) | 111 / NHS helpline (% of all) |
|---|---|---|---|---|---|
| 2018 | A: declined an offered appointment | 5.5 | 0.61 | – | 0.40 |
| 2019 | A | 5.8 | 0.69 | – | 0.45 |
| 2020 | A | 6.2 | 0.78 | – | 0.50 |
| 2021 | B: not offered or declined | 10.1 | 0.77 | – | 0.85 |
| 2022 | B | 15.1 | 1.66 | – | 1.65 |
| 2023 | B | 15.7 | 1.92 | – | 1.90 |
| 2024 | C: couldn't contact / didn't know next step | 21.0 | 1.37 | 0.86 | 2.13 |
| 2025 | C | 20.0 | 1.34 | 0.88 | 2.02 |
| 2026 | C | 18.0 | 1.22 | 0.76 | 1.70 |

Within each version: rising 2018–2020 and 2021–2023 (largely because more people were asked: those not getting
an appointment rose), falling 2024–2026. 2021 fieldwork Jan–Apr 2021 (pandemic). Version A asked only people who
declined an offered appointment, so it misses those not offered one. Sources: 2020 Results and Trends PDF
(2018–2020), 2023 Results and Trends xlsx (2021–2023), 2024 National Results xlsx, 2025–26 practice sums;
files in data/gpps_national/. Self-reported; "A&E" is the respondent's description.

## 2026-12-14: Monthly A&E Time Series to November 2026, by type (scripts/ae_timeseries_by_type.py)

Source: NHS England Monthly A&E Time Series, published 10 Dec 2026 (supplied by AMC; england.nhs.uk blocks
automated download from the sandbox), `data/ae_timeseries/`. England, booked + unbooked, provider basis.
Sept 2026 Type 1 = 1,503,149, matching the provider CSVs.

- Year-on-year by month, 2026: Type 1 +1.9% to +6.2% (Jan 5.6, Feb 2.1, Mar 1.9, Apr 3.1, May 2.7, Jun 4.1, Jul 3.2,
  Aug 3.8, Sep 6.0, Oct 4.5, Nov 6.2); Type 3 +0.0% to +5.2%; total emergency admissions −2.2% to +2.6%.
  "5–6%" growth fits Sept–Nov 2026 only. Jan–Nov 2026: Type 1 +3.9%, Type 3 +2.6%, all +3.5%, admissions −0.4%.
- In 2026 Type 1 grew faster than Type 3; Type 3 share of attendances 35.6–37.1%, slightly falling.
- Financial years: 2024/25 Type 1 +1.4%, Type 3 +8.1%; 2025/26 Type 1 +2.1%, Type 3 +2.3%, admissions −1.1%.
- CORRECTION NEEDED: the A&E page (Test 3) says ECDS Type 1 rose 1.5% and Types 3 & 4 6.4% from 2024/25 to
  2025/26. ECDS national counts change with provider coverage; the monthly returns give Type 1 +2.1% and
  Type 3 +2.3% for 2025/26 (the faster Type 3 growth was in 2024/25, +8.1%).

## 2026-12-14: ICB totals by department type (NHS England 'System Level Data'), Feb–Jun 2025 and Jan–Jun 2026

Provider .xls files supplied by AMC (`data/ae_provider/`). Their System Level Data sheet gives NHS England's own
ICB totals, all department types, booked + unbooked; national sums match the Monthly A&E Time Series exactly.
All Type 3 is assigned (previous provider-code mapping reached 74%; old vs new Type 3 rates r = 0.68).
ICBs reorganised April 2026 (42 -> 36, with splits of Frimley, Herts & West Essex, Suffolk & NE Essex).

1. Levels, Feb–Jun 2025, 42 ICBs (`scripts/ed_icb_system_type3.py`): Type 3 per 1,000/month 3.0–24.4
   (Type 3 share of attendances 11–65%). Type 1: no GPPS access measure associated after adjustment (as before).
   Type 3: % of contacted who went to a UTC after failed contact adj beta +0.63 (0.27 to 0.99), r = 0.45;
   % of Q15 group +0.67; share failing (asked Q15) +0.32, p = 0.14; contact experience −0.30, p = 0.09;
   continuity −0.25, p = 0.08; same-day share −0.28, p = 0.10; appointments per head −0.11, p = 0.63.
   Reading: Type 3 use and reported UTC use after failed contact go together (likely local UTC supply);
   weak, non-significant hints that Type 3 rates are higher where access experience is worse.
2. Growth, Feb–Jun 2026 vs Feb–Jun 2025, 32 comparable areas (30 unchanged ICBs + 3 merged groups built from
   practices' 2025 and 2026 ICBs; `scripts/ed_icb_growth_2026.py`): national Type 1 +2.8%, Type 3 +1.4%,
   all +2.3%; GP appointments +6.0%, same-day +7.4%. A&E growth (any type) unrelated to GP appointment
   growth: r −0.26 to +0.12, all p > 0.4. Replaces the single-month (September, Type 1) test as the stronger version.
- (update) Full Test 2 measure list against NHS England ICB totals, Feb–Jun 2025 (Type 1 / Type 3 / all types).
  All types: no measure associated after adjustment except reported UTC use after failed contact (+0.53, p<0.01).
  Type 3: GP partner FTE per 10,000 −0.46 (p = 0.03) — one of 16 measures x 3 outcomes, so could be chance;
  contact experience −0.30 (p = 0.09), continuity −0.25 (0.08), same-day share −0.28 (0.10), asked Q15 +0.32 (0.14).
  Type 1 with system totals reproduces the earlier Type 1 results (no association).

## 2026-12-14: change in GPPS Q15 (2025 -> 2026) vs A&E growth by type (Feb–Jun 2026), 32 areas
(scripts/gpps_q15_change_vs_ae_growth.py -> data/ed_icb/q15_change_vs_ae_growth.csv, run_output_q15_change.txt)

Rates per 100 who contacted their practice; area Q15 bases 800–(median 2,618) unweighted respondents in 2025.
- Change in "went to UTC after failing" vs Type 3 growth: r = +0.40, WLS slope +13.9 pp growth per pp
  (3.7 to 24.1), p = 0.01; Spearman +0.39. Excluding 5 areas with |Type 3 growth| > 10% (likely
  reclassification, e.g. Dorset Type 3 −11%, Type 1 +12%): r = +0.39, p = 0.05.
- Change in "went to A&E after failing" vs all-types growth r = +0.54 (p < 0.01); vs Type 3 +0.38 (p = 0.03);
  vs Type 1 +0.36 (p = 0.08; excl. extremes +0.18, p = 0.36).
- Change in the share failing (asked Q15) vs any growth: r 0.03–0.20, all p > 0.3.
Reading: areas where people who failed to get help increasingly said they went to A&E or a UTC saw more
attendance growth, but the share failing to get help did not change more there. Self-reports track where
people go; this is about destination, not more failure. Whether the size fits a direct effect depends on
how many contacts each survey answer stands for: counted per person, a 0.1 pp change is far too small to add
~1.4% to Type 3 attendances; scaled per contact attempt (as Cowling et al. 2014, ~360m attempts a year) it would
be about 3% of Type 3 attendances, so a direct effect is not ruled out. Direction is not established: local
changes (e.g. UTC opening, hours, streaming) could raise both reported use and recorded attendances. Supersedes the 40-ICB
Sept-only Type 1 change test (r = +0.22, p = 0.17) now on the page.

## 2026-12-15: how uniform is the 2026 rise? Trusts and age by month

`scripts/ae_trust_growth_variation.py` (Type 1 incl booked, 120 trusts present both years; totals checked against
the time series) and `scripts/ecds_age_by_month_2526.py` (ECDS national tables, age x month, 2025/26).

- Trust growth, same month 2026 vs 2025 (median; p10–p90; % of trusts > +5%; % < 0):
  Feb +2.8 (−4.6 to +8.7; 34%; 23%), Mar +2.5 (−4.9 to +8.6; 22%; 32%), Apr +3.0 (−3.8 to +10.3; 38%; 28%),
  May +2.9 (−4.2 to +8.1; 35%; 23%), Jun +4.4 (−3.0 to +9.7; 45%; 22%), Sep +6.1 (+0.4 to +12.3; 62%; 9%).
  September: the whole distribution moved up — 91% of trusts grew. Not a few trusts.
- Trust growth persists: correlation between months r 0.51–0.88 within Feb–Jun, 0.34–0.68 with Sept, so trust-
  specific factors (local reconfiguration, streaming, reporting) carry over; spread p10–p90 ~12 points each month.
- Age seasonality (all types, 2025/26, attendances per day indexed to each group's annual mean): 0–4 ranges
  75 (Aug) to 128 (Dec); 5–14 72 (Aug) to 116 (Jun, Mar); 15–24 93 to 109; adults 94–105. Under-25 share of
  attendances 26.7% (Aug) to 34.5% (Nov). September is the transition month (school return, respiratory season,
  university start), so small shifts in timing move the under-25 share. The Sept 2025 -> Sept 2026 rise in the
  under-25 share of Type 1/2 (28.8% -> 30.0%) is small beside this seasonal swing.
- Annual ECDS (coverage-dependent): 2025/26 vs 2024/25 0–4 +0.1%, 5–14 −2.3%, 15–24 +5.3%, 25–44 +2.9%,
  45–64 +3.9%, 65–79 +6.0%, 80+ +4.3%.
- Not available: age by month for 2026 after March (ECDS supplementary files would give it), respiratory
  diagnoses by age (UKHSA bulletins).

## 2026-12-20: Metcalfe et al. 2026 (Christmas Day ED attendances) added to Test 1 and Published evidence

Metcalfe D, Madia J, Novak A, Boyle AA, Hughes TC, Ray J, Nicodemo C. A Christmas miracle? Estimating discretionary
attendances at emergency departments in England. Emerg Med J 2027;44(1):4–11. doi:10.1136/emermed-2026-216728
(checked on PubMed). 8.7m adult ECDS attendances, Oct 2024–Feb 2025, all department types; adjusted Christmas Day
−25.1%, Christmas Eve −11.2%, Boxing Day −6.1%, NYE −5.3%, NYD −10.0%; walk-ins −38.3%, P5 −44.8%, P4 −35.5%;
ambulance little change; rebound did not offset. Ours (sentinel Type 1, 2025/26): Christmas Day 70%, Boxing Day
95%, NYD 91% of expected. Mortality method (deviation from centred 7-day average, 21 days before vs after) cannot
detect a short spike whose neighbours fall in the same window — criticism by Beardsell (St Emlyn's, 19 Dec 2026)
looks right; not relied on.

## 2026-12-23: practices that stopped OC at about 4pm in January 2025 and now take it later (OC Hours page)

`scripts/oc_hours_4pm.py` -> `data/oc_hours_sep26/four_pm_changers.csv`. Jan 2025 vs Sep 2026 (136 vs 1,055 practices),
with Jan 2026 as a same-season check (125 vs 1,073). Per 1,000 patients per weekday, difference in change:
- OC after 4pm +0.64 (0.54 to 0.75); all OC -0.12 (-0.92 to +0.81); share of OC 8-10am -11.0pp (-13.1 to -8.8);
  same-day share -1.4pp (-3.2 to +0.3); over 7 days -0.1pp (-1.6 to +1.4).
- Total OC is sensitive to sample: Jan 2026 +0.62 (-0.10 to +1.42); same supplier only +1.22 (+0.40 to +2.29) Sep 2026,
  +0.93 (-0.01 to +2.01) Jan 2026. So "extra or moved" is unresolved.
- Use the 'By Day and Time' file for Jan 2025 OC volume, not panel_merged: oc_total is missing or zero there for
  about 9% of the practices that shut early.
- The adjusted model leaves out the measure's own baseline, because baseline after-4pm OC defines the groups.
- Not measurable: requests waiting to be triaged; staff time lost for clearing requests.
- Wider group added (stopped any time by 4pm, Sep 2026: 386 vs 1,055): all OC +0.78, calls -1.87, calls + OC -0.84
  (CI just includes 0), OC 8-10am share -20.6pp, over 7 days -0.1pp. Same direction with 100+ OC (508) and in Jan 2026
  (333). Reads as phone-to-OC switching, not new demand. Practice counts: `data/oc_hours_sep26/four_pm_funnel.csv`.
- (update) Added By Day and Time files for Feb, Mar, Sep, Nov 2025 (`data/oc_daytime_*25.zip`) and Oct 2026
  (`data/panel/oc_daytime_2026-10.parquet`, suppliers in `data/oc_suppliers_2026-10.csv`). Timeline:
  `data/oc_hours_sep26/four_pm_timeline.csv`. Almost no OC after 4pm: 23% Jan, 21% Mar, 1% Nov 2025 (1,559 practices).
- September 2025: Accurx, eConsult, Continuum, Klinik, Silicon and Sensely record times in UTC. Two-hour bands cannot be
  shifted, so that month is compared after 5pm local only (68% of early stoppers <1%; Dec 14%).
- Stricter group (by 4pm in Jan, Feb and Mar 2025, 223-224 practices): all OC +0.53 (CI includes 0) Sep, +1.10
  (0.56 to 1.66) Oct 2026; calls -1.8 and -1.9; calls + OC not raised. No October appointments file held yet.
- Stability of the January groups in February: any time by 4pm 364/421; about 4pm 103/147.
