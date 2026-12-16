# Measurement Groups + Interactive Filter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Filter measurements by group with clickable chips and open them from a results table.

**Architecture:** Pure helpers (name → group / side, facet filtering with counts) go in `scripts/utils/data_mappings.py`. The Streamlit page reads chip state from `st.session_state`, calls the helpers, then draws chips and table. Scan and statistics code is not changed.

**Tech Stack:** Python 3.11+, Streamlit, pandas Styler, Plotly. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-16-measurement-groups-filter-design.md`

## Global Constraints

- Must work on Streamlit ≥ 1.55: `selection_default` and `single-row-required` do not exist there, so do not use them.
- Head Rotation is in **Others**; moving it must be a one-line change.
- Statistics, scan and p-value correction stay as they are.
- Batch export gets group chips only, never the significance filter.
- Red = reference group higher (▲), blue = lower (▼).
- No commits unless the user asks; the user reviews the working tree.

## Review Focus

1. Chip labels contain counts that change after every click: the selected chips must stay selected (Streamlit stores the label text).
2. Sorting the table in the browser, then clicking: the clicked measurement must open, not the one at that original position.
3. Switching sheet, or turning L/R averages on, while chips are active: no error, stale chips are dropped.
4. α = 0.10 with p = 0.07: significant but without stars; the cell must still show as significant.
5. Filters that match nothing after a scan: the analysis setup and the scan must survive, and Clear all must bring the table back.

1-3 and 5 are checked in the browser in Task 2; 4 by its self-check.

---

### Task 1: Pure helpers

**Files:** Modify `scripts/utils/data_mappings.py` (functions + existing `__main__` self-check).

**Produces:**
- `MEASUREMENT_GROUPS: dict[str, str]` — ordered, group name → regex; last entry of the group order is `OTHERS = "Others"`.
- `measurement_group(name) -> str`
- `measurement_side(name) -> str` — `"Left"`, `"Right"`, `"L/R mean"` or `"No side"`.
- `apply_facets(base: list[bool], tags: dict[str, list[set]], chosen: dict[str, list]) -> tuple[list[bool], dict[str, Counter]]` — OR inside a facet, AND between facets; the counts of a facet ignore that facet's own choice.

- [ ] **Step 1:** Add to `__main__`, then run `venv/Scripts/python.exe scripts/utils/data_mappings.py`; expect `NameError`.

```python
for name, group in {
    "Toe Clearance Forepaw (Left) (m)": "Heights & clearances", "Tail Tip Height (mm)": "Heights & clearances",
    "Front Paw Drag (Left)": "Heights & clearances", "Step Width (Hind) (m)": "Distances",
    "Protraction/Retraction (L/R mean) (m)": "Distances", "Ankle Angle (Left)": "Angles",
    "Tail Angle (Side View) (º)": "Angles", "Front Right Vx (m/s)": "Velocities",
    "Hind L/R mean Paw Speed (mm/s)": "Velocities", "Front Right Paw Ax (m/s^2)": "Accelerations",
    "Hind Left |Acc| (mm/s²)": "Accelerations", "Head Rotation": "Others", "Something new": "Others",
}.items():
    assert measurement_group(name) == group, (name, measurement_group(name))
assert [measurement_side(n) for n in ("Hip Angle (Left) (º)", "Front Right Vx (m/s)",
                                      "Hip Angle (L/R mean) (º)", "Nose Height (m)")] == \
    ["Left", "Right", "L/R mean", "No side"]
tags = {"g": [{"A"}, {"A"}, {"B"}], "s": [{"L"}, {"R"}, {"L"}]}
keep, n = apply_facets([True] * 3, tags, {"g": ["A"], "s": ["L"]})
assert keep == [True, False, False]
assert n["g"] == {"A": 1, "B": 1} and n["s"] == {"L": 1, "R": 1}
assert apply_facets([True] * 3, tags, {})[0] == [True] * 3
assert apply_facets([False, True, True], tags, {"g": ["A", "B"]})[0] == [False, True, True]
```

- [ ] **Step 2:** Implement. Acceleration and velocity rules are tested before the others. Run again; expect `data_mappings self-check passed`.

### Task 2: Find measurements panel

**Files:** Modify `scripts/kinematic_analysis_optimized.py` (`measurement_filter`, `summarize_scan`, `analysis_tab`).

**Consumes:** Task 1 helpers.

**Produces:**
- `chip_label(text, n) -> str`, shared with Task 3.
- `result_cells(comparisons, reference, n_groups) -> dict[str, str]` — column (`W8`, or `Level` / `Rate` for the progression model) → `▲***`, `▼*`, `***` (3+ groups), `·` (not significant). Significant without stars: arrow alone, or `sig.` with 3+ groups. Untested: absent.
- `measurement_filter(sheet, metrics, mapping, groups, tps) -> str | None` — now returns the measurement to open.

- [ ] **Step 1:** Implement state handling: read chips from `st.session_state`, drop values that are no longer options and write them back before drawing the widgets; `open_metric` is stored by name; `Clear all` and row clicks use callbacks.
- [ ] **Step 2:** Draw header (name search, scan button), chip rows Group / Side / Result / Week, **More filters** popover (its label shows how many are active), match count, **Clear all**, table. Remove the Measurement selectbox and the Scan results expander.
- [ ] **Step 3:** Table uses `selection_mode="single-cell"`, so a click anywhere in a row opens it; a `▶` column marks the open measurement. Its key depends on the rows shown, so an old selection never applies to new rows.
- [ ] **Step 4:** Run the app on synthetic data and check each state in the browser: before scan, after scan, row click, sorted then click, two chips in one row, no match + Clear all, sheet switch, L/R averages, 3 groups, progression model, one timepoint, α = 0.10.

### Task 3: Group chips in Heatmap, Radar and Batch export

**Files:** Modify `scripts/kinematic_analysis_optimized.py` (`heatmap_tab`, radar block, batch export block).

**Produces:** `group_chips(metrics, key) -> tuple[list[str], str]` — measurements of the chosen groups in group order, and a suffix for the multiselect key (its options change with the chips).

- [ ] **Step 1:** Add chips above the three multiselects.
- [ ] **Step 2:** Heatmap: rows in group order under group headings, `Group` column in the CSV, hover still shows the plain measurement name.
- [ ] **Step 3:** Check all three in the browser, including one group only and the heatmap with stars.

### Task 4: Manual

**Files:** Modify `docs/MotoRater Suite - User Manual.md` (5.5 selections, 5.9, 5.10, 5.11, 5.12, 8) and any in-app tutorial text that names the old picker.

- [ ] **Step 1:** Describe chips, table, colours and groups; keep the Head Rotation description, and say that it is listed under Others.
- [ ] **Step 2:** Run both self-checks again and review the diff.
