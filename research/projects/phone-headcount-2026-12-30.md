# Staff headcount and telephone performance (30 December 2026)

For discussion. No page has been changed.

**Question.** At the same list size and staff hours (FTE), do practices with more individual staff have longer calls or answer fewer of them? Coordination costs would predict worse performance with more people, and extra flexibility would predict better.

## Findings

1. **Clinical headcount does not predict call length or the share of calls answered, independently of clinical FTE.** With 20% more clinical people at the same FTE (about 3 more in the median practice of 14), talk time differs by −0.1 seconds (95% CI −1.0 to +0.8) and calls answered by 0.0 percentage points (−0.4 to +0.5). These intervals rule out all but small differences. October 2026 agrees, but in October 2025 talk time was 1.0 second longer (0.2 to 1.8), so the talk-time result is not the same in every month. Calls answered showed no clear association in any month.
2. **Admin headcount has a small association in the direction of the coordination hypothesis.** With 20% more admin people at the same FTE (15 to 18 in the median practice), talk time is 1.6 seconds longer (0.6 to 2.5) and 1.3 points fewer calls are answered (0.8 to 1.8).
3. **Within practices, the admin association with answering does not appear, and the one with talk time is unresolved.** When a practice's own admin headcount rose at the same FTE, calls answered changed by −0.2 points (−0.8 to +0.4), quarterly from October 2024 to April 2026. This interval excludes the 1.3-point difference seen between practices. Talk time rose by 1.3 seconds (−0.9 to +3.5) between the two Octobers: similar to the difference between practices, but also compatible with no change.
4. **Headcount per FTE does not explain why larger practices do worse on the phone.** Larger practices have *fewer* people per FTE, so allowing for it leaves the size association slightly larger (105% of its original value for talk time, 106% for calls answered).
5. **Rises in clinical headcount were not followed by a clear change in talk time or 2-minute answering** between the two Octobers, in total or for GPs, nurses or DPC staff.

Overall, this gives little support for coordination costs as an explanation of the size gap. The admin result could reflect part-time working, or unmeasured differences between practices.

## Data and method

- **Calls and OC:** September 2026, weekdays. 2-minute answering is June 2026.
- **Workforce:** March 2026, the latest practice-level file I could download. List size is July 2026.
- **Sample:** 4,567 practices, after dropping those with missing or fully estimated staff data, implausible staffing, or a list that changed by more than 10%. The models by staff group need GPs, nurses and direct patient care (DPC) staff all recorded, so they use 4,139 practices.
- **Adjusted for:** list size, admin and clinical FTE per patient, OC rate (curved), deprivation, % aged 65+, % non-white, rurality, dispensing and region. Intervals allow for clustering by PCN.
- **Answered** means answered as a share of calls that got past the recorded menu. **Talk time** is estimated from published length bands. **Minutes** are for answered calls only.

### Headcount and part-time working cannot be separated at fixed FTE

At a given FTE, more people *is* a higher headcount-to-FTE ratio. The two versions of the model give identical headcount estimates. No analysis of these data can say whether an association comes from having more people to coordinate or from more part-time working.

## Results across practices

Difference for 20% more people at the same FTE, with both headcounts in the model (95% CI):

| Outcome | Admin | Clinical |
|---|---|---|
| Talk time, seconds | **+1.6 (+0.6 to +2.5)** | −0.1 (−1.0 to +0.8) |
| Calls over 5 minutes, points | +0.2 (0.0 to +0.4) | 0.0 (−0.2 to +0.2) |
| Calls of 1 minute or less, points | **−0.5 (−0.8 to −0.2)** | +0.1 (−0.1 to +0.4) |
| Phone minutes per 1,000 patients per weekday | −0.1 (−0.6 to +0.4) | +0.1 (−0.4 to +0.5) |
| Calls answered, points | **−1.3 (−1.8 to −0.8)** | 0.0 (−0.4 to +0.5) |
| Calls abandoned, points | **+0.7 (+0.4 to +1.0)** | −0.3 (−0.7 to 0.0) |
| Callback requested, points | **+0.6 (+0.2 to +1.0)** | +0.3 (0.0 to +0.6) |
| Answered within 2 minutes, points (June) | **−0.8 (−1.4 to −0.1)** | +0.4 (−0.2 to +1.0) |

- **Separately or jointly:** results are almost the same. Entered alone, admin is −1.3 points answered and clinical −0.2 (−0.7 to +0.2).
- **Clinical headcount and abandonment:** slightly fewer calls are abandoned, but slightly more end in a callback request, so the share answered does not change.
- **Distribution:** higher admin headcount goes with fewer short calls (3.5% fewer of 1 minute or less, 2.0% fewer of 1 to 2 minutes, per 1,000 patients). The number of longer calls does not differ. Average talk time is therefore higher because short calls are fewer, and total phone minutes are unchanged.
- **Talk time as the route:** adjusting for talk time reduces the admin association with answering only from −1.3 to −1.1 points.
- **Fifths of admin people per FTE:** adjusted calls answered are 78.9% in the lowest fifth (1.16 people per FTE) and 76.1% in the highest (1.72).

### GPs, nurses and direct patient care staff

Joint model, 20% more people at the same FTE:

| | Talk time, seconds | Calls answered, points |
|---|---|---|
| GPs | −0.4 (−1.0 to +0.3) | 0.0 (−0.3 to +0.4) |
| Nurses | −0.2 (−0.7 to +0.3) | −0.1 (−0.3 to +0.3) |
| Direct patient care | +0.5 (0.0 to +0.9) | −0.1 (−0.4 to +0.2) |

None is clearly associated with either outcome. DPC headcount goes with 0.1 points more calls over 5 minutes, which is very small and one of many comparisons.

## How much of the size association remains?

Difference per doubling of list size (95% CI):

| Model | Talk time, seconds | Calls answered, points |
|---|---|---|
| With FTE, no headcount | +10.6 (9.5 to 11.8) | −7.7 (−8.3 to −7.1) |
| + people per FTE (staff numbers grow with the list) | +11.2 (9.9 to 12.4) | −8.1 (−8.8 to −7.5) |
| + absolute headcount (same number of people) | +5.7 (1.9 to 9.1) | −3.3 (−5.5 to −1.3) |

**The last row should not be read as "headcount explains half the size gap".** It compares practices with double the patients and double the staff hours but the *same number of people*, which hardly exists. The fall is an arithmetic result of the small admin coefficient: absolute headcount equals people per FTE multiplied by FTE, and FTE rises with list size.

The second row is the realistic comparison. Median clinical people per FTE falls from 1.53 in the smallest fifth of practices to 1.33 in the largest, and admin from 1.49 to 1.32. That is the wrong direction to explain the size gap. Phone minutes per 1,000 patients also stay about 4.4 lower per doubling in every model.

## Collinearity

- Headcount and list size correlate at 0.81 for both groups.
- With absolute headcount in the model, variance inflation factors are 18 to 19 for size and both headcounts. With people per FTE they are all below 2.
- The headcount estimates are the same either way and reasonably precise. The instability is in the *size* coefficient.
- Most variation in headcount is explained by FTE, size and covariates. The SD of log2 headcount falls from 0.95 to 0.22 (clinical) and from 0.86 to 0.20 (admin). The estimates rest on what remains.

## Low-OC practices

Lowest third for OC use (up to 47 submissions per 1,000 patients a month, 1,523 practices):

| 20% more people, same FTE | Talk time, seconds | Calls answered, points |
|---|---|---|
| Admin | +2.1 (+0.9 to +3.3) | −1.5 (−2.2 to −0.7) |
| Clinical | −1.4 (−2.5 to −0.3) | +0.8 (+0.1 to +1.5) |
| GPs (model by group) | −1.3 (−2.1 to −0.5) | +0.6 (0.0 to +1.1) |

Here more clinical people goes with slightly *better* performance, which fits flexibility rather than coordination. I would treat it as a lead only: across all practices, the clinical association with talk time or answering did not clearly vary with OC use, and many comparisons were made.

## Changes within practices

Change in calls answered, points, for a 20% rise in headcount at the same FTE:

| Comparison | Practices | Admin | Clinical |
|---|---|---|---|
| Oct 2024 to Oct 2025 (staff Sep to Sep) | 2,299 | +0.3 (−0.7 to +1.4) | −0.5 (−1.4 to +0.3) |
| Oct 2025 to Oct 2026 (staff Sep 2025 to Mar 2026) | 3,611 | +0.5 (−0.8 to +1.7) | −0.4 (−1.3 to +0.5) |
| Quarterly, Oct 2024 to Apr 2026 | 4,040 | −0.2 (−0.8 to +0.4) | −0.1 (−0.6 to +0.3) |
| Quarterly, low OC only | 1,792 | −0.1 (−0.7 to +0.5) | 0.0 (−0.5 to +0.6) |
| *Between practices, Oct 2025, for comparison* | *4,021* | *−1.2 (−1.7 to −0.6)* | *−0.3 (−0.7 to +0.2)* |

- No staff group shows a clear within-practice association with answering.
- The October-to-October intervals are wide. The quarterly analysis is the more precise.
- **This is not proof of no effect.** Changes in FTE show no clear association with answering either, so these changes may be too small, too recent or too noisily recorded to detect an effect of staffing.
- Staff changes for 2025 to 2026 cover only the first half of the period.

### Talk time and 2-minute answering, October 2025 to October 2026

From the "By Durations" files, for a 20% rise in headcount at the same FTE. Staff changes are September 2025 to March 2026.

| Change within practices (3,611) | Admin | Clinical |
|---|---|---|
| Talk time, seconds | +1.3 (−0.9 to +3.5) | +0.1 (−1.5 to +1.7) |
| Calls over 5 minutes, points | +0.2 (−0.2 to +0.6) | 0.0 (−0.3 to +0.3) |
| Phone minutes per 1,000 patients per weekday | +0.8 (−0.1 to +1.7) | +0.2 (−0.4 to +0.9) |
| Answered within 2 minutes, points | +0.8 (−0.9 to +2.4) | −0.6 (−1.6 to +0.5) |

- **Without the 29 practices whose talk time changed by more than 60 seconds:** admin talk time +1.6 (−0.3 to +3.5), clinical −0.2 (−1.7 to +1.3). Admin phone minutes become +0.8 (+0.1 to +1.6), one of many comparisons.
- **Low and steady OC (948 practices):** admin +1.4 seconds (−2.0 to +4.9), clinical +0.2 (−2.1 to +2.5).
- **By group (2,911 practices), talk time:** GPs −1.1 (−2.7 to +0.5), nurses −0.2 (−1.2 to +0.8), DPC +0.8 (−0.4 to +1.9). In this smaller sample the admin estimate is 0.0 (−2.2 to +2.3), so it is not stable.

The differences *between* practices, by month:

| 20% more people, same FTE | Oct 2025 | Oct 2026 |
|---|---|---|
| Admin: talk time, seconds | +1.3 (+0.3 to +2.2) | +1.6 (+0.6 to +2.5) |
| Admin: calls answered, points | −1.2 (−1.7 to −0.6) | −1.1 (−1.6 to −0.5) |
| Admin: answered within 2 minutes, points | −1.2 (−1.9 to −0.5) | −0.7 (−1.4 to −0.1) |
| Clinical: talk time, seconds | +1.0 (+0.2 to +1.8) | 0.0 (−0.9 to +0.9) |
| Clinical: calls answered, points | −0.3 (−0.7 to +0.2) | +0.1 (−0.3 to +0.5) |

## Alternative explanations checked

The admin association with answering stayed between −0.8 and −1.8 points, with intervals excluding zero, in every check. No check gave a clinical interval that excluded zero, though the larger half of practices was imprecise (−0.5, −1.7 to +0.6).

| Check | Admin, calls answered |
|---|---|
| Main model | −1.3 (−1.8 to −0.8) |
| Calls per patient added | −1.3 (−1.8 to −0.8) |
| Compared only within the same sub-ICB | −1.1 (−1.6 to −0.6) |
| Compared only within the same PCN | −0.9 (−1.5 to −0.3) |
| OC supplier added | −1.2 (−1.8 to −0.7) |
| Curved terms for size and FTE | −1.2 (−1.7 to −0.7) |
| Reception and telephone staff only | −0.9 (−1.3 to −0.5) |
| Cleaners and estates staff left out | −1.4 (−1.9 to −0.8) |
| Smaller half of practices | −0.8 (−1.4 to −0.2) |
| Larger half of practices | −1.8 (−2.8 to −0.8) |

Also checked: GP trainees, GP headcount without trainees or locums, dispensers, December 2025 workforce, complete staff returns only, extreme ratios removed. The larger-half estimate is bigger, as coordination costs would predict, but a direct test found no clear difference by size.

**Not ruled out:**
- number of sites, telephone system, staff turnover and vacancies, and management
- who answers the phone, and how many people are on phones at a time
- PCN-employed staff, who are not in these headcounts
- errors in recorded FTE, which would also distort the headcount estimate
- reverse direction: practices under pressure on the phones may recruit more part-time receptionists

Admin FTE itself is barely associated with answering before headcount is added (−0.1 points per 20% more, −0.4 to +0.1). That suggests staffing levels partly reflect demand or other practice differences, and is a reason for caution about any causal reading here.

## To finish

The September 2026 workforce practice-level zip, so that staff changes match the October 2025 to October 2026 period. This needs small edits to the scripts.

## Files

- `research/scripts/build_headcount_panel.py` makes `research/data/workforce_headcount_panel.parquet` (seven quarters; FTE matches the existing rebuilt panel exactly)
- `research/scripts/phone_headcount.py` makes `research/data/phone_headcount/*.csv`. The "By Durations" zips are not committed; pass them with `--before` and `--after`
- `research/scripts/phone_talk_change.py` is copied unchanged from `claude/vibrant-galileo-riufak`, for its file loader

Sources: NHS England, General Practice Workforce; Cloud Based Telephony Data in General Practice; Submissions via Online Consultation Systems in General Practice.
