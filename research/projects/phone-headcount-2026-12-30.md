# Staff headcount and telephone performance (30 December 2026)

For discussion. No page has been changed. This version uses September 2026 staffing and replaces the earlier one, which used March 2026.

**Question.** At the same list size and staff hours (FTE), do practices with more individual staff have longer calls or answer fewer of them? Coordination costs would predict worse performance with more people, and extra flexibility would predict better.

## Findings

1. **Clinical headcount does not consistently predict phone performance independently of clinical FTE.** With 20% more clinical people at the same FTE (3 more in the median practice of 15), talk time differs by +0.1 seconds (95% CI −0.7 to +0.9) and calls answered by +0.1 percentage points (−0.4 to +0.5). The one exception is October 2025, when talk time was 1.0 second longer (0.2 to 1.8).
2. **Admin headcount has a small association in the direction of the coordination hypothesis.** With 20% more admin people at the same FTE (15 to 18 in the median practice), talk time is 1.6 seconds longer (0.7 to 2.6) and 1.4 points fewer calls are answered (0.9 to 1.9).
3. **Following practices over time does not confirm the admin association with answering.** When a practice's own admin headcount rose at the same FTE, calls answered changed by +0.3 points (−0.6 to +1.2) between October 2025 and October 2026. That interval excludes the 1.4-point difference seen between practices. For talk time the change was +0.5 seconds (−1.4 to +2.3), which is too imprecise to settle.
4. **Headcount per FTE does not explain why larger practices do worse on the phone.** Larger practices have *fewer* people per FTE, so allowing for it leaves the size association slightly larger (106% of its original value for both talk time and calls answered).

Overall, there is little support for coordination costs as an explanation of the size gap. The admin result could reflect part-time working, or unmeasured differences between practices.

## Data and method

- **Calls and OC:** September 2026, weekdays. 2-minute answering is June 2026.
- **Workforce:** 30 September 2026. List size is July 2026.
- **Sample:** 4,564 practices, after dropping those with missing or fully estimated staff data, implausible staffing, or list sizes that differ by more than 10% between sources. Models by staff group need GPs, nurses and direct patient care (DPC) staff all recorded, so they use 4,148.
- **Adjusted for:** list size, admin and clinical FTE per patient, OC rate (curved), deprivation, % aged 65+, % non-white, rurality, dispensing and region. Intervals allow for clustering by PCN.
- **Answered** means answered as a share of calls that got past the recorded menu. **Talk time** is estimated from published length bands. **Minutes** are for answered calls only.

### Headcount and part-time working cannot be separated at fixed FTE

At a given FTE, more people *is* a higher headcount-to-FTE ratio. The two versions of the model give identical headcount estimates. No analysis of these data can say whether an association comes from having more people to coordinate or from more part-time working.

## Results across practices

Difference for 20% more people at the same FTE, with both headcounts in the model (95% CI):

| Outcome | Admin | Clinical |
|---|---|---|
| Talk time, seconds | **+1.6 (+0.7 to +2.6)** | +0.1 (−0.7 to +0.9) |
| Calls over 5 minutes, points | +0.2 (+0.1 to +0.4) | 0.0 (−0.1 to +0.2) |
| Calls of 1 minute or less, points | **−0.4 (−0.7 to −0.2)** | 0.0 (−0.2 to +0.3) |
| Phone minutes per 1,000 patients per weekday | 0.0 (−0.5 to +0.5) | +0.2 (−0.3 to +0.6) |
| Calls answered, points | **−1.4 (−1.9 to −0.9)** | +0.1 (−0.4 to +0.5) |
| Calls abandoned, points | **+0.7 (+0.4 to +1.1)** | −0.3 (−0.7 to 0.0) |
| Callback requested, points | **+0.7 (+0.3 to +1.0)** | +0.3 (0.0 to +0.6) |
| Answered within 2 minutes, points (June) | **−0.8 (−1.4 to −0.2)** | +0.4 (−0.2 to +0.9) |

- **Separately or jointly:** results are almost the same. Entered alone, admin is −1.4 points answered and clinical −0.2 (−0.6 to +0.3).
- **Distribution:** higher admin headcount goes with fewer short calls (3% fewer of 1 minute or less, 2% fewer of 1 to 2 minutes, per 1,000 patients). The number of longer calls does not clearly differ. Average talk time is higher mainly because short calls are fewer, and total phone minutes are unchanged.
- **Talk time as the route:** adjusting for talk time reduces the admin association with answering only from −1.4 to −1.2 points.
- **Fifths of admin people per FTE:** adjusted calls answered are 79.1% in the lowest fifth (1.16 people per FTE) and 75.9% in the highest (1.71).

### GPs, nurses and direct patient care staff

Joint model, 20% more people at the same FTE:

| | Talk time, seconds | Calls answered, points |
|---|---|---|
| GPs | 0.0 (−0.6 to +0.7) | +0.1 (−0.3 to +0.5) |
| Nurses | −0.2 (−0.7 to +0.3) | −0.1 (−0.3 to +0.2) |
| Direct patient care | +0.3 (−0.1 to +0.8) | 0.0 (−0.3 to +0.3) |

None is clearly associated with either outcome.

## How much of the size association remains?

Difference per doubling of list size (95% CI):

| Model | Talk time, seconds | Calls answered, points |
|---|---|---|
| With FTE, no headcount | +10.9 (9.9 to 12.1) | −7.7 (−8.3 to −7.0) |
| + people per FTE (staff numbers grow with the list) | +11.6 (10.4 to 12.8) | −8.1 (−8.8 to −7.5) |
| + absolute headcount (same number of people) | +4.9 (0.9 to 8.8) | −3.1 (−5.2 to −0.9) |

**The last row should not be read as "headcount explains half the size gap".** It compares practices with double the patients and double the staff hours but the *same number of people*, which hardly exists. The fall is an arithmetic result of the small admin coefficient: absolute headcount equals people per FTE multiplied by FTE, and FTE rises with list size.

The second row is the realistic comparison. Median clinical people per FTE falls from 1.53 in the smallest fifth of practices to 1.33 in the largest, and admin from 1.49 to 1.31. That is the wrong direction to explain the size gap. Phone minutes per 1,000 patients also stay more than 4 lower per doubling in every model.

## Collinearity

- Headcount and list size are closely linked (correlation about 0.8 for both groups).
- With absolute headcount in the model, variance inflation factors are 17 to 20 for size and both headcounts. With people per FTE they are all below 2.
- The headcount estimates are the same either way and reasonably precise. The instability is in the *size* coefficient.
- Most variation in headcount is explained by FTE, size and covariates. The SD of log2 headcount falls from 0.95 to 0.22 (clinical) and from 0.86 to 0.21 (admin). The estimates rest on what remains.

## Low-OC practices

Lowest third for OC use (up to 47 submissions per 1,000 patients a month, 1,522 practices):

| 20% more people, same FTE | Talk time, seconds | Calls answered, points |
|---|---|---|
| Admin | +2.1 (+0.8 to +3.3) | −1.3 (−2.1 to −0.5) |
| Clinical | −1.2 (−2.3 to −0.2) | +0.6 (−0.1 to +1.3) |
| GPs (model by group) | −0.7 (−1.5 to 0.0) | +0.3 (−0.3 to +0.8) |

The admin pattern is the same as in all practices. More clinical people goes with slightly shorter calls, which fits flexibility rather than coordination, but this is weak evidence. A direct test found no clear difference by OC use for talk time or answering, and many comparisons were made.

## Changes within practices

### October 2025 to October 2026

3,490 practices, staff September to September. Change for a 20% rise in headcount at the same FTE:

| | Admin | Clinical |
|---|---|---|
| Talk time, seconds | +0.5 (−1.4 to +2.3) | +0.7 (−0.9 to +2.2) |
| Calls over 5 minutes, points | +0.1 (−0.3 to +0.4) | +0.1 (−0.2 to +0.5) |
| Phone minutes per 1,000 patients per weekday | +0.5 (−0.2 to +1.2) | +0.5 (−0.2 to +1.2) |
| Calls answered, points | +0.3 (−0.6 to +1.2) | +0.1 (−0.7 to +0.9) |
| Answered within 2 minutes, points | +0.8 (−0.4 to +2.0) | +0.1 (−0.9 to +1.1) |

- **Without the 29 practices whose talk time changed by more than 60 seconds:** talk time is +0.8 (−0.9 to +2.5) for admin and +0.7 (−0.6 to +1.9) for clinical. Admin phone minutes become +0.7 (0.0 to +1.3), one of many comparisons.
- **By group (2,754 practices), talk time:** GPs +0.5 (−1.1 to +2.1), nurses +0.1 (−0.7 to +0.8), DPC −0.1 (−1.1 to +0.9). None shows a clear change in answering.
- **Low and steady OC (922 practices):** talk time +0.9 (−1.6 to +3.4) for admin and −0.1 (−2.4 to +2.3) for clinical. Calls answered +0.3 (−1.0 to +1.6) and −0.4 (−1.5 to +0.7).

### Other periods, calls answered, points

| Comparison | Practices | Admin | Clinical |
|---|---|---|---|
| Oct 2024 to Oct 2025 (staff Sep to Sep) | 2,299 | +0.3 (−0.7 to +1.4) | −0.5 (−1.4 to +0.3) |
| Eight months, Oct 2024 to Oct 2026 | 4,437 | −0.1 (−0.6 to +0.4) | −0.1 (−0.5 to +0.3) |
| Eight months, low OC only | 1,813 | 0.0 (−0.6 to +0.6) | −0.1 (−0.5 to +0.4) |

**This is not proof of no effect.** Changes in FTE show no clear association with answering either, so staffing changes may be too small, too recent or too noisily recorded for this method to detect.

### Differences between practices, by month

| 20% more people, same FTE | Oct 2025 | Oct 2026 |
|---|---|---|
| Admin: talk time, seconds | +1.3 (+0.3 to +2.2) | +1.6 (+0.7 to +2.6) |
| Admin: calls answered, points | −1.2 (−1.7 to −0.6) | −1.2 (−1.7 to −0.6) |
| Admin: answered within 2 minutes, points | −1.2 (−1.9 to −0.5) | −0.7 (−1.3 to −0.1) |
| Clinical: talk time, seconds | +1.0 (+0.2 to +1.8) | +0.2 (−0.6 to +1.0) |
| Clinical: calls answered, points | −0.3 (−0.7 to +0.2) | +0.2 (−0.3 to +0.6) |

## Number of staff roles and GP partners (added 31 December 2026)

Roles are job titles in the workforce file with at least one person in post. GPs count as one role; trainee and apprentice titles are left out. The median practice has 5 clinical roles, 4 admin roles and 3 partners. Headcount and FTE are held constant.

| One more | Talk time, seconds | Calls answered, points | Within practices, calls answered |
|---|---|---|---|
| Clinical role | +0.7 (+0.2 to +1.2) | −0.5 (−0.8 to −0.1) | 0.0 (−0.4 to +0.5) |
| Admin role | −1.1 (−2.0 to −0.2) | −0.4 (−1.0 to +0.2) | +0.3 (−0.4 to +1.1) |
| GP partner | +0.3 (−0.1 to +0.7) | −0.1 (−0.4 to +0.2) | +0.1 (−0.6 to +0.7) |

- **More clinical roles goes with slightly longer calls and slightly fewer answered**, at the same number of clinical people and hours. This fits a cost of dividing work between more roles, but it is weak evidence: with curved terms for size, FTE and headcount the talk-time association is no longer clear (+0.3, −0.2 to +0.8) and the answering one is borderline (−0.3, −0.7 to 0.0). It does not appear within practices, though only a third changed their number of clinical roles.
- **The admin headcount result is unchanged** when roles and partners are added (−1.3 points answered, −1.9 to −0.8).
- **Size:** adding roles and partners reduces the answering gap per doubling of list size from 8.1 to 7.0 points, so most of it remains.
- PCN-employed staff are not counted, so the real number of roles is understated.

## Alternative explanations checked

The admin association with answering stayed between −0.8 and −1.9 points, with intervals excluding zero, in every check. No check gave a clinical interval that excluded zero for answering or talk time, though the larger half of practices was imprecise (answering −0.4, −1.6 to +0.7).

| Check | Admin, calls answered |
|---|---|
| Main model | −1.4 (−1.9 to −0.9) |
| Calls per patient added | −1.4 (−1.9 to −0.9) |
| Compared only within the same sub-ICB | −1.2 (−1.7 to −0.7) |
| Compared only within the same PCN | −1.1 (−1.7 to −0.5) |
| OC supplier added | −1.4 (−1.9 to −0.8) |
| Curved terms for size and FTE | −1.3 (−1.8 to −0.8) |
| Reception and telephone staff only | −1.0 (−1.4 to −0.6) |
| Cleaners and estates staff left out | −1.5 (−2.0 to −1.0) |
| March 2026 workforce | −1.3 (−1.9 to −0.8) |
| Smaller half of practices | −0.8 (−1.4 to −0.3) |
| Larger half of practices | −1.9 (−2.8 to −0.9) |

Also checked: GP trainees, GP headcount without trainees or locums, dispensers, complete staff returns only, extreme ratios removed.

**Size:** coordination costs should matter more in larger teams. The larger-half admin estimate is bigger, but a direct test was not conclusive (−0.5 points per doubling of list size, −1.1 to +0.1). Clinical headcount goes with more phone minutes in larger and higher-OC practices, but not with longer calls or fewer answered. I would treat that as a lead only.

**Not ruled out:**
- number of sites, telephone system, staff turnover and vacancies, and management
- who answers the phone, and how many people are on phones at a time
- PCN-employed staff, who are not in these headcounts
- errors in recorded FTE, which would also distort the headcount estimate
- reverse direction: practices under pressure on the phones may recruit more part-time receptionists

Admin FTE itself is barely associated with answering before headcount is added (−0.3 points per 20% more, −0.5 to 0.0). That suggests staffing levels partly reflect demand or other practice differences, and is a reason for caution about any causal reading here.

## Files

- `research/scripts/build_headcount_panel.py` makes `research/data/workforce_headcount_panel.parquet` (eight censuses, September 2024 to September 2026; FTE matches the existing rebuilt panel exactly where they overlap)
- `research/scripts/phone_headcount.py` makes `research/data/phone_headcount/*.csv`. The "By Durations" zips are not committed; pass them with `--before` and `--after`
- `research/scripts/phone_role_mix.py` makes `role_mix.csv` (roles and partners)
- `research/scripts/phone_talk_change.py` is copied unchanged from `claude/vibrant-galileo-riufak`, for its file loader

Sources: NHS England, General Practice Workforce; Cloud Based Telephony Data in General Practice; Submissions via Online Consultation Systems in General Practice.
