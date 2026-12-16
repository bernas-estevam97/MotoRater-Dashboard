# Measurement filter + Hedges' g heatmap — design

Date: 2026-12-14 · Page: `scripts/kinematic_analysis_optimized.py` (Kinematics Longitudinal Analyzer)

## Why

A sheet holds dozens to 100+ measurements and the Statistical Analysis tab shows one at a time. Users
cannot see at a glance which measurements differ between groups, or in which direction and when.
Goal: cut reading time by (1) narrowing the Measurement list to the interesting ones and (2) showing
every measurement of a sheet as one effect-size heatmap.

## Goals

- Filter the Measurement list in Statistical Analysis by scan results (e.g. "significant at ≥ 1 timepoint").
- New 🔥 Heatmap tab: Hedges' g per measurement × timepoint for two groups, one sheet at a time.
- Statistics stay identical to what the Statistical Analysis tab / Batch export produce for the same setup.

## Non-goals

- Heatmaps of 3+ groups, or mixing measurements from several sheets in one heatmap.
- Correcting p-values across measurements in the filter/heatmap (user decision: each measurement is
  corrected on its own, independent of the others). Batch export keeps its existing
  `p_corr_all_measurements` column.
- Clustering/reordering rows of the heatmap.

## Anti-goals

- A filter or heatmap whose significance disagrees with the Statistical Analysis tab for the same setup.
- Long silent waits: the scan of all measurements must show progress, and never run unasked.

## Approaches considered

- **A. One shared, cached scan; Heatmap in its own tab — chosen.** One function analyses every
  measurement of a sheet for a given groups × timepoints × test setup; results are cached, so the
  filter and the heatmap stars reuse each other's work. Heatmap gets a clean tab of its own.
- B. Heatmap inside Statistical Analysis, reusing its selections. Rejected: forces exactly 2 groups at the
  top of the tab and buries the heatmap in an already long tab — against the readability goal.
- C. Separate scans per feature. Rejected: the same slow work runs twice and the two can drift apart.

## Design

### Shared scan

- Extract the statistics part of `render_single_metric_job` into a function that returns, for one
  measurement, the comparisons table (with `p_corr`, corrected within that measurement) and the
  omnibus table. `render_single_metric_job` (Batch export) calls it, so all three paths share one code path.
- `scan_sheet(...)`: runs it for every measurement of a sheet with joblib `Parallel` (as Batch export
  does), wrapped in `st.cache_data` keyed on sheet data, mapping, groups, timepoints and test settings.
  Shows a progress bar while running.
- Test settings follow the Statistical Analysis setup (test or Auto, post-hoc, correction, α, GEE options,
  sex adjustment, covariate). Auto = each measurement gets its own recommended test, as in Batch export.
  Log-transform follows the Batch export rule (progression model + SD/CV sheet).

### Filter (Statistical Analysis tab)

- A **Scan all measurements** button next to the sheet/measurement pickers, for the current sheet,
  groups, timepoints and setup. If settings change, the scan no longer matches: the filter hides and the
  button reappears (a cached repeat is instant).
- After a scan, a filter panel narrows the **Measurement** selectbox options:
  - significant at ≥ N timepoints (N = 1 default);
  - significant at a specific week;
  - direction: reference group higher / lower (2 groups only);
  - significant model effect (Group or Time × Group in the omnibus table; tests that have one);
  - name contains (text search — works without a scan too).
- A significant timepoint with 3+ groups = any pair significant at that week.
- Line above the selectbox: "N of M measurements match". When nothing matches, say so and keep the
  full list.
- Compact summary table of the scan (measurement, number of significant weeks, which weeks, smallest
  adjusted p), collapsed by default.

### Heatmap tab (🔥 Heatmap)

- Controls: sheet; **Group of interest** and **Compared to** (two selectboxes) with a ⇄ swap button;
  timepoints (default all); measurements (default all in the sheet); colour cap slider (default ±2).
- Cell value: Hedges' g = (interest − compared) / pooled SD × J, with J = 1 − 3 / (4(n₁ + n₂) − 9).
  Computed per timepoint on subject-level values (trials averaged per animal via `build_final_df`, as the
  statistics do). Fewer than 2 animals in either group → empty (grey) cell.
- Colours fixed: diverging blue–white–red centred on 0; **blue = lower in group of interest**,
  red = higher. To flip the meaning the user swaps the groups (the sign of g flips).
- Rows = measurements, columns = weeks; cells print g (2 decimals); hover shows n per group, both
  means and g. Height grows with the number of rows.
- **Add significance stars** button: runs the shared scan for these 2 groups, the chosen timepoints and
  the current Statistical Analysis setup; then cells show `*`/`**`/`***` from `p_corr`. A matching scan
  already run in Statistical Analysis shows stars with no wait. Caption names the test used.
- Download CSV of the g table (plus p-values when stars are on). PNG via the Plotly toolbar.

### Other

- Hedges' g helper lives in `scripts/utils/stats_engine.py` (pure function) with one small assert-based
  check.
- User manual (`docs/MotoRater Suite - User Manual.md`) gains a short section for the filter and the
  heatmap.

## Builder's calls

- Exact widget layout and wording; how the cache key is built (as long as identical setups reuse it,
  including the same 2 groups picked in a different order where p-values are unaffected).
- Behaviour of the "direction" filter when the scan mixes tests (use the sign of `Difference (B − A)`).
