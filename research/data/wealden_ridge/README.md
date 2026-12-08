# Wealden Ridge Medical Partnership (G81088): NHS England supplementary release

NHS England's supplementary information release on calls that queued at Wealden Ridge,
published to support the 29% figure in the 4 July 2026 AI triage announcement:
https://digital.nhs.uk/supplementary-information/2026/volume-of-calls-that-queued-at-wealden-ridge-medical-partnership

- `supplementary_release_v2_2026-09-04.xlsx` — version 2, as published 4 September 2026 (Tables 1–3: calls queued, Dec–Mar comparison, post-period SurgeryConnect breakdown).
- `supplementary_release_v4.xlsx` — version 4, published early December 2026. Adds inbound calls to Tables 1–2, a monthly series Dec 2024–Mar 2026 (Table 4), calls by time of day (Table 5), and a Friends and Family Test statement on satisfaction. Author listed as Intelligent Navigation, NHS England.

Neither version gives a day-of-week breakdown. For that, use the national
"Cloud Based Telephony By Day and Time" files in `../panel/` (G81088 is in region Y59).

## Weekday tables (from the national panel, 8 Dec 2026)
- `wealden_queued_by_weekday.csv` — mean calls queued per weekday (inbound − IVR-ended) for Dec 2024–Mar 2025,
  Apr–Nov 2025 and Dec 2025–Mar 2026, with % change between the two Dec–Mar periods.
- `wealden_queued_0800_0959_by_weekday.csv` — the same for the 08:00–09:59 band.
All weekdays together fall 26.3%, close to the 26.6% in NHS England's release.
- `wealden_monthly_weekday_series.csv` and `wealden_calls_timeline.png` — monthly weekday series, Oct 2024 – Oct 2026
  (inbound, queued, queued 08:00–09:59, IVR-ended share, answered as % of queued), with the chart used in the evidence note.
