# Measurement groups + interactive filter — design

Date: 2026-12-16 · Page: `scripts/kinematic_analysis_optimized.py` (Kinematics Longitudinal Analyzer)
Builds on: `2026-12-14-measurement-filter-heatmap-design.md` (scan and filter logic stay as they are)

## Why

The measurement filter works, but it is hard to read and only looks at significance. Its controls show no
counts, its results sit in a collapsed table that cannot be clicked, and measurements cannot be narrowed by
type. Goal: make filtering more interactive and visually easier, and let users filter by measurement group.

## Goals

- Filter by measurement group: heights & clearances, distances, angles, velocities, accelerations.
- Filter with clickable chips that show how many measurements each one holds.
- Pick a measurement by clicking its row in a results table that shows when and in which direction it differs.
- Use the same groups in the Heatmap, Radar and Batch export.

## Non-goals

- Volcano plot (possible later addition).
- Changes to the statistics, the scan or the p-value correction.
- User-editable groups in the app.

## Anti-goals

- A measurement that disappears because its name is not recognised.
- Losing a filter that exists today.
- Significance shown in the table that disagrees with the analysis below it.

## Approaches considered

- **A. Filter chips + clickable results table — chosen by the user.** Filters with live counts; the table
  replaces both the Measurement dropdown and the collapsed scan table. Costs more vertical space and needs
  careful selection handling.
- B. Chips above the existing dropdown. Smallest change, but measurements are still opened one by one
  without seeing their results.
- C. Volcano plot as the filter. Needs a scan and exactly 2 groups, and dots overlap. Better as an addition.

## Design

### Measurement groups

One pure function in `scripts/utils/data_mappings.py` maps a column name to its group. It also handles names
without a unit, millimetre units, `m/s^2`, the `... Paw ...` variants and `L/R mean` columns.

| Group | Contains |
| :--- | :--- |
| Heights & clearances | Toe Clearance, Iliac Crest / Hip / Tail Base / Shoulder / Nose / Tail Tip Height, Paw Drag |
| Distances | Step Width, Step Length, Protraction/Retraction (a length, not an angle) |
| Angles | Hip, Knee, Ankle, Shoulder, Elbow, Wrist, Tail Angle |
| Velocities | Vx, Vy, Speed |
| Accelerations | Ax, Ay, \|Acc\| |
| Others | **Head Rotation**, and every name that matches no rule |

Head Rotation is in Others for now (user decision): the user will check how the original measurement script
calculates it. Moving it later must be a one-line change.

### Find measurements panel (Statistical Analysis tab)

```
Find measurements                                  [search name...]
Group   (Heights 18) (Distances 6) (●Angles 13) (Velocities 12) (Accelerations 12) (Others 1)
Side    (Left 28) (Right 28) (No side 6)
Result  (●Significant 7) (TG higher 2) (TG lower 5)
Week    (8 · 1) (12 · 4) (16 · 7)                  [More filters]

7 of 62 measurements match                         [Clear all]
┌──────────────────┬────────┬────┬────┬─────┬────────────┐
│ Measurement      │ Group  │ W8 │W12 │ W16 │ Smallest p │
│▶Knee Angle (L)   │ Angles │ ·  │ ▼* │ ▼***│ 0.0004     │
│ Hip Angle (R)    │ Angles │ ·  │ ·  │ ▲*  │ 0.031      │
└──────────────────┴────────┴────┴────┴─────┴────────────┘
▲ red = TG higher · ▼ blue = TG lower · * significant · "·" not significant
```

(Numbers are illustrative.)

**Chips**

- No chip selected in a row = no filter for that row. Several chips in one row widen the result (Angles *or*
  Distances). Different rows narrow it (Angles *and* Left).
- Counts follow the filters in the other rows, so a chip shows what it would give. Chips for groups or sides
  that the sheet does not contain are hidden.
- Group, Side and name search work before a scan. Result and Week appear after one.
- "Higher / lower" keeps today's meaning: the reference group (first selected), at every significant week,
  2 groups only. The row shows only Significant with 3+ groups.
- **More filters** holds the two less common filters that exist today: *significant at ≥ N timepoints* and
  *significant group effect (model)*. An active one is visible without opening it.
- **Clear all** resets every filter, including the name search.

**Table**

- Before a scan: measurement and group. After a scan: one column per week with arrow + stars, then the
  smallest adjusted p and the test used. Sorted by number of significant weeks, then by group.
- Arrow colours match the heatmap: red = higher, blue = lower. Arrows as well as colour, so the table does not
  depend on colour vision.
- 3+ groups: cells show stars without an arrow or colour (any pair significant at that week).
- Progression model: the columns are its effects (level / rate) instead of weeks, and the Week row is hidden.
- A measurement that could not be analysed says so in its row.
- Clicking a row opens that measurement below. The open measurement is remembered by name, not row number,
  so filtering or re-sorting never silently opens a different one.
- If a filter hides the open measurement, the first match opens. If nothing matches, the table is replaced by
  "No measurement matches these filters" with Clear all, and the last open measurement stays below. (Hiding
  the rest of the tab would also reset the analysis setup, which would invalidate the scan.)

### Other tabs

- **Heatmap:** group chips above the measurement list; rows ordered by group under group headings; the CSV
  gains a Group column.
- **Radar:** group chips above the measurement list.
- **Batch export:** group chips above the measurement list. It does not follow the significance filter:
  `p_corr_all_measurements` corrects across the exported measurements, so exporting only the significant ones
  would make that correction too lenient.

### Documentation and checks

- User manual: rewrite section 5.10, update 5.11, 5.12 and Batch export, and add the groups to section 8.
  The description of Head Rotation stays as it is until the user has checked the script.
- Assert-based self-check for the group function, using the names in section 8 of the manual.
- Check the page in a browser with synthetic data: chips, counts, row click, no match, scan, 3+ groups,
  progression model, single timepoint.

## Builder's calls

- Exact spacing, wording and icons; how group headings are drawn in the heatmap.
- Use built-in Streamlit widgets (`st.pills`, `st.dataframe` row selection) that exist across the range in
  `requirements.txt` (≥ 1.55). No new dependency.
