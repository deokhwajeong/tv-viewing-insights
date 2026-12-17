# Decision log

Each entry: the decision, the alternative ruled out, and why.

1. **Reach and attention are separate metrics.** Ruled out: one blended engagement score. A blend ranks a show that reaches many devices for three minutes close to one that holds fewer devices for ten, and those call for opposite shelf decisions.

2. **The quality gate runs before every metric.** Ruled out: cleaning per chart. If each view cleans its own way, two charts on the same page disagree and nobody can tell why.

3. **Devices are excluded whole.** Ruled out: trimming only the long sessions. A device that logs a 15-hour session is not a person watching, and its other sessions are not trustworthy either.

4. **Two gate rules, both in device terms.** Longer than 180 minutes in one session means a TV left on; more than 30 sessions per active day means automation or a test unit. Ruled out: a statistical cut such as the top 0.1% by minutes, which would remove the most loyal viewers first.

5. **The exclusion report states the cost of each rule.** Devices, sessions, and share of raw viewing time removed per rule, plus the average before and after. Thresholds are a judgment, and this is how they get argued.

6. **Heavy viewers are defined by return visits.** At least 20 active days, then the top 3% of devices by session count. Ruled out: top devices by minutes, which rewards TVs left on.

7. **Small cells are suppressed (k = 10).** Any weekday-hour cell or show built from fewer than 10 devices is withheld, and a suppressed grid lowers the time-slot recommendation's confidence. Ruled out: publishing every cell.

8. **Device ids never leave the analysis.** The export holds aggregates; the scatter sample carries numbers and a class label, no id. A keyed hash exists for the case where a stable pseudonym is needed, and it refuses an empty key.

9. **Shows are placed in quadrants by the median.** Ruled out: fixed thresholds, which would need retuning for every app and season.

10. **Low-reach shows are labeled low confidence.** A show seen by fewer than 50 devices can still appear, but a curation recommendation that rests on it is marked low confidence.

11. **The tool recommends; people decide.** Each recommendation carries its finding, its evidence, and a confidence label. Ruled out: writing schedule or shelf changes directly.

12. **Synthetic data with planted ground truth.** The generator records which devices it planted as TVs left on and test units, so tests can check the gate catches all of them and nothing else.
