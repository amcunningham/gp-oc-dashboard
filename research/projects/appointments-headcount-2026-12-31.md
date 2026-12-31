# Staff headcount, staff roles and appointments per FTE (31 December 2026)

For discussion. No page has been changed. Follows `phone-headcount-2026-12-30.md`.

**Question.** At the same staff hours (FTE) and list size, do practices with more people, or more kinds of staff, deliver fewer appointments? Coordination costs would predict fewer.

## Findings

1. **More GPs at the same GP FTE goes with more GP appointments, not fewer.** With 20% more GPs sharing the same hours, there are 3.1% more GP appointments (95% CI 2.3 to 3.9). In the median practice that is 1 to 2 more GPs and about 65 more appointments a month. This is the opposite of what a coordination cost would predict.
2. **The same direction appears within practices, but smaller.** Across eight months from September 2024 to September 2026 the figure is +0.8% (0.1 to 1.4).
3. **More kinds of clinical staff goes with slightly fewer GP appointments:** 1.0% fewer per extra role (0.2 to 1.8), and 1.9% fewer face to face (1.0 to 2.8). Other staff's appointments are 1.1% higher (0.3 to 2.0), and the total does not clearly differ (+0.4%, −0.2 to +0.9). That looks at least as much like work moving to other staff as like a coordination cost.
4. **The roles result is not confirmed within practices.** One more clinical role between September 2025 and September 2026 went with no change in GP appointments (0.0%, −0.7 to +0.8).
5. **Admin headcount** is not clearly associated with total appointments (−0.6%, −1.6 to +0.3). It goes with 2.1% fewer other-staff appointments (0.7 to 3.5), which is not seen within practices.

Overall, there is no evidence here that spreading the same clinical hours across more people reduces the number of appointments.

## Data and method

- **Appointments, online consultation (OC) use and workforce:** September 2026. List size is from the workforce file.
- **Sample:** 5,445 practices, from 6,087 with both appointments and workforce data. Dropped: 526 without OC data, covariates or complete staff groups; 13 with implausible staffing; 103 with implausible appointments per FTE or per patient.
- **Outcome:** the number of appointments, as a percentage difference, with FTE and list size in the model. A headcount result is therefore a difference in appointments *per FTE*. Dividing appointments by FTE and modelling the ratio would create a false association wherever FTE is misrecorded.
- **Adjusted for:** list size, FTE of GPs, other clinical staff and admin staff, OC rate (curved), deprivation, % aged 65+, % non-white, rurality, dispensing and region. Intervals allow for clustering by PCN.
- **Roles** are job titles with at least one person in post, as in the phone analysis. GPs count as one role.
- **GP appointments against GP FTE is the most reliable comparison.** Appointments by "other practice staff" can include PCN-employed staff who are not in the practice's FTE.

An appointment here is an entry in the appointment book. It says nothing about length, complexity or whether the problem was dealt with, and practices differ in what they record.

## Results across practices

All headcounts, roles and partners in one model. % difference (95% CI):

| | GP appointments | GP face to face and visits | Other staff's appointments | All appointments |
|---|---|---|---|---|
| **20% more people, same FTE** | | | | |
| GPs | **+3.1 (+2.3 to +3.9)** | **+3.7 (+2.6 to +4.8)** | −0.4 (−1.3 to +0.6) | **+0.9 (+0.3 to +1.5)** |
| Nurses and direct patient care (DPC) | +0.3 (−0.5 to +1.0) | +0.6 (−0.4 to +1.7) | +0.5 (−0.6 to +1.6) | +0.4 (−0.2 to +1.1) |
| Admin | +1.1 (−0.1 to +2.4) | +0.8 (−0.7 to +2.4) | **−2.1 (−3.5 to −0.7)** | −0.6 (−1.6 to +0.3) |
| **One more** | | | | |
| Clinical role | **−1.0 (−1.8 to −0.2)** | **−1.9 (−2.8 to −1.0)** | **+1.1 (+0.3 to +2.0)** | +0.4 (−0.2 to +0.9) |
| Admin role | −0.4 (−1.7 to +0.9) | −0.2 (−1.8 to +1.4) | +1.0 (−0.4 to +2.4) | +0.4 (−0.6 to +1.3) |
| GP partner | **+1.3 (+0.8 to +1.9)** | +0.5 (−0.1 to +1.2) | −0.1 (−0.7 to +0.4) | **+0.5 (+0.1 to +0.9)** |

- **Clinical staff as one group:** 20% more clinical people at the same clinical FTE goes with 1.8% more appointments overall (1.0 to 2.7).
- **Nurses and DPC separately (4,975 practices):** 20% more nurses goes with 0.9% more other-staff appointments (0.1 to 1.8), and 20% more DPC staff with 1.1% more (0.3 to 1.8). Neither is clearly associated with GP appointments.
- **Leaving out appointments recorded as clinical triage:** the GP result is slightly larger (+3.5%, 2.5 to 4.4).

### Comparison with a 2009 US study

Dobson, Pinker and Van Horn (2009) surveyed internal medicine and family physicians around Rochester, New York, about their practices in 2002. Checked against the paper (Table 5, Model 1; 61 usable responses; R² 0.10). The intervals are my calculation from the published coefficients and p-values.

| 10% more | Dobson: visits per physician hour | Here: GP appointments at the same GP FTE |
|---|---|---|
| Staff FTE per physician | +2.8% (−0.3 to +6.0), p = 0.075 | −0.7% (−1.1 to −0.3), other staff FTE |
| Staff types | −2.6% (−5.5 to +0.3), p = 0.074 | −0.6% (−1.1 to −0.1) |

The staff-types estimates are in the same direction. Ours is smaller, but well within the wide range of theirs. The staffing results point in opposite directions.

The two are not close equivalents:
- **They did not test headcount.** Their staffing measure is FTE, so the study says nothing about the same hours being spread across more people.
- **Their staff types were very broad:** the physician plus up to three support types (nursing, secretarial, office management). Ours are job titles.
- **They did not adjust for list size in the visits model**, and we did.
- **They did not measure coordination.** The authors say they have "no direct evidence that the reduction in productivity is from coordination activities" and that they "conjecture" it is the cause.

## Why might more GPs at the same FTE go with more appointments?

These data cannot choose between:
- **Unrecorded hours.** Part-time GPs may work further beyond their contracted hours, in proportion, than full-time GPs. FTE would then understate their time.
- **Different use of time.** A full-time GP or partner may spend more of the week on work that is not an appointment.
- **Flexibility** in covering sessions, leave and busy days.
- **Recording.** Practices with more GPs may record more of their work as appointments.

Practices with more GP FTE also have far fewer appointments per FTE: 20% more GP FTE goes with only 5.7% more GP appointments (5.2 to 6.1). FTE is therefore a poor guide to appointment numbers, and errors in recorded FTE could make headcount look more important than it is. Averaging staffing over three censuses did not weaken the result (+3.5%, 2.7 to 4.4), so month-to-month errors are not the explanation. Consistent under-recording would not be removed by that check.

## Practice size

Appointments per patient, per doubling of list size, at the same FTE per patient:

| Model | GP appointments | All appointments |
|---|---|---|
| Size and FTE per patient | −4.4% (−5.7 to −3.1) | −1.2% (−2.3 to −0.1) |
| + people per FTE | −3.5% (−4.9 to −2.0) | −0.8% (−2.0 to +0.4) |
| + roles and partners | −4.1% (−6.2 to −1.9) | −2.5% (−4.3 to −0.7) |

Larger practices deliver slightly fewer GP appointments per patient. Neither headcount nor the number of roles clearly explains it. The last row compares practices of different size with the *same number* of roles and partners, which is unusual, so it should not be over-read.

## Low-OC practices

In the lowest third for OC use (1,815 practices), 20% more GPs at the same FTE goes with 3.4% more GP appointments (2.4 to 4.4), and one more clinical role with 1.5% fewer (0.1 to 2.8). In the highest third the figures are +2.3% (0.5 to 4.1) and −1.0% (−2.4 to +0.5). The pattern does not depend on high OC use.

## Changes within practices

% change in GP appointments for 20% more GPs at the same GP FTE:

| Comparison | Practices | GP appointments |
|---|---|---|
| September 2024 to September 2025 | 4,881 | +2.1 (+1.0 to +3.3) |
| September 2025 to September 2026 | 4,707 | +1.2 (−0.1 to +2.4) |
| Eight months, practice fixed effects | 5,673 | +0.8 (+0.1 to +1.4) |
| Eight months, low OC only | 2,375 | +0.9 (+0.3 to +1.6) |

- Nurse/DPC and admin headcount show no clear association with GP, other-staff or total appointments over the eight months.
- For all appointments, the GP headcount result is +0.3% (−0.1 to +0.7).
- **Roles:** a third of practices changed their number of clinical roles between September 2025 and September 2026. There was no clear change in GP (0.0%, −0.7 to +0.8), other-staff (−0.4%, −1.1 to +0.4) or total appointments (−0.1%, −0.7 to +0.4).
- Unlike for phones, FTE changes do show up within practices: 20% more GP FTE goes with 1.1% more GP appointments (0.4 to 1.7) over the eight months. The method can therefore detect some staffing effects here.

## Checks

GP headcount and GP appointments: +2.3% to +4.9% in every check, all excluding zero. Clinical roles and GP appointments: −0.6% to −1.4%, but no longer clear in the five checks marked * below.

| Check | 20% more GPs | One more clinical role |
|---|---|---|
| Main model | +3.1 (+2.3 to +3.9) | −1.0 (−1.8 to −0.2) |
| Same sub-ICB only | +2.8 (+2.0 to +3.6) | −0.9 (−1.7 to −0.1) |
| Same PCN only | +2.3 (+1.4 to +3.2) | −0.7 (−1.6 to +0.2) * |
| Curved size, FTE and headcount | +3.9 (+2.9 to +4.9) | −0.7 (−1.5 to +0.2) * |
| OC supplier added | +3.2 (+2.4 to +4.0) | −1.0 (−1.8 to −0.2) |
| GP trainees adjusted for | +3.0 (+2.2 to +3.8) | −1.0 (−1.8 to −0.2) |
| Qualified GPs only, no locums | +2.9 (+2.1 to +3.7) | −1.1 (−2.0 to −0.3) |
| Attended appointments only | +3.1 (+2.3 to +4.0) | −1.3 (−2.1 to −0.5) |
| No outliers removed | +3.3 (+2.5 to +4.2) | −1.1 (−1.9 to −0.3) |
| Lists of 5,000 to 15,000 only | +3.1 (+2.0 to +4.3) | −1.0 (−2.1 to +0.1) * |
| Smaller half of practices | +2.5 (+1.6 to +3.4) | −1.1 (−2.6 to +0.4) * |
| Larger half of practices | +4.9 (+3.3 to +6.6) | −0.6 (−1.6 to +0.4) * |

**Collinearity:** headcount and FTE are closely linked within each staff group (variance inflation factors 11 to 24), so their separate estimates are less certain than the total. As with phones, more people at the same FTE is the same thing as more part-time working.

**Not covered:** appointment length, complexity, continuity, repeat contacts, number of sites, PCN-employed staff, and time spent on meetings, supervision and handover. More part-time GPs could deliver as many appointments while making follow-up and continuity harder. This analysis would not show that.

## Files

- `research/scripts/appts_headcount.py` makes everything in `research/data/appts_headcount/`
- `gpad_practice_sep26.csv` and `roles_sep25.csv`/`roles_sep26.csv` are small practice-level extracts, so the analysis reruns in seconds without the original zips

Sources: NHS England, Appointments in General Practice; General Practice Workforce; Submissions via Online Consultation Systems in General Practice.

Reference: Dobson G, Pinker E, Van Horn RL. Division of Labor in Medical Office Practices. Manufacturing & Service Operations Management 2009;11(3):525–537. doi:10.1287/msom.1080.0236
