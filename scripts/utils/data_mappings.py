"""Canonical column renaming mappings and data formatting helpers for MotoRater."""

import io
import re
import zipfile
from collections import Counter

import pandas as pd

# Standardized column name normalization map
# Cleans units and formats coordinates, angles, and accelerations
column_rename_map = {
    # Lengths, Widths, Heights, and Clearances
    "Step Width (Hind)": "Step Width (Hind) (m)",
    "Step Width (Front)": "Step Width (Front) (m)",
    "Step Length (Left)": "Step Length (Left) (m)",
    "Step Length (Right)": "Step Length (Right) (m)",
    "Toe Clearance Forepaw (Right)": "Toe Clearance Forepaw (Right) (m)",
    "Toe Clearance Hindpaw (Right)": "Toe Clearance Hindpaw (Right) (m)",
    "Toe Clearance Forepaw (Left)": "Toe Clearance Forepaw (Left) (m)",
    "Toe Clearance Hindpaw (Left)": "Toe Clearance Hindpaw (Left) (m)",
    "Iliac Crest Height (Right)": "Iliac Crest Height (Right) (m)",
    "Iliac Crest Height (Left)": "Iliac Crest Height (Left) (m)",
    "Hip Height (Right)": "Hip Height (Right) (m)",
    "Hip Height (Left)": "Hip Height (Left) (m)",
    "Tail Base Height (Right)": "Tail Base Height (Right) (m)",
    "Tail Base Height (Left)": "Tail Base Height (Left) (m)",
    "Nose Height": "Nose Height (m)",
    "Tail Tip Height": "Tail Tip Height (m)",
    "Shoulder Height (Right)": "Shoulder Height (Right) (m)",
    "Shoulder Height (Left)": "Shoulder Height (Left) (m)",

    # Protraction/Retraction = Euclidean distance hind toe -> PSIS (a length, not an angle)
    "Protraction/Retraction (Right)": "Protraction/Retraction (Right) (m)",
    "Protraction/Retraction (Left)": "Protraction/Retraction (Left) (m)",

    # Angles
    "Hip Angle (Right)": "Hip Angle (Right) (º)",
    "Knee Angle (Right)": "Knee Angle (Right) (º)",
    "Hip Angle (Left)": "Hip Angle (Left) (º)",
    "Knee Angle (Left)": "Knee Angle (Left) (º)",
    "Tail Angle (Side View)": "Tail Angle (Side View) (º)",

    # Accelerations (Cleaning up the squared symbol)
    "Front Right Ax (m/s^2)": "Front Right Ax (m/s²)",
    "Front Right Ay (m/s^2)": "Front Right Ay (m/s²)",
    "Front Right |Acc| (m/s^2)": "Front Right |Acc| (m/s²)",
    "Front Left Ax (m/s^2)": "Front Left Ax (m/s²)",
    "Front Left Ay (m/s^2)": "Front Left Ay (m/s²)",
    "Front Left |Acc| (m/s^2)": "Front Left |Acc| (m/s²)",
    "Hind Right Ax (m/s^2)": "Hind Right Ax (m/s²)",
    "Hind Right Ay (m/s^2)": "Hind Right Ay (m/s²)",
    "Hind Right |Acc| (m/s^2)": "Hind Right |Acc| (m/s²)",
    "Hind Left Ax (m/s^2)": "Hind Left Ax (m/s²)",
    "Hind Left Ay (m/s^2)": "Hind Left Ay (m/s²)",
    "Hind Left |Acc| (m/s^2)": "Hind Left |Acc| (m/s²)"
}


def get_column_rename_map() -> dict:
    """Returns a copy of the canonical column renaming map."""
    return column_rename_map.copy()


# Measurement groups for the filters: the first pattern found in the name wins. Order = display order.
OTHERS = "Others"
MEASUREMENT_GROUPS = {
    "Heights & clearances": r"height|clearance|paw drag",
    "Distances": r"step width|step length|protraction|distance",
    "Angles": r"angle|\(º\)",
    "Velocities": r"\bv[xy]\b|speed|velocity|m/s\)",
    "Accelerations": r"\ba[xy]\b|\|acc\||acceleration|m/s(²|\^2)",
    # Head Rotation matches nothing on purpose (Others) until its formula is confirmed in the calculation
    # script. To move it, add "|head rotation" to the right group.
}


def measurement_group(name) -> str:
    """Group of a measurement from its column name; unrecognised names go to 'Others'."""
    return next((g for g, pattern in MEASUREMENT_GROUPS.items() if re.search(pattern, str(name), re.IGNORECASE)),
                OTHERS)


def measurement_side(name) -> str:
    """'Left', 'Right', 'L/R mean' or 'No side' (e.g. Nose Height, Step Width)."""
    return next((s for s in ("L/R mean", "Left", "Right") if s in str(name)), "No side")


def apply_facets(base, tags, chosen):
    """Faceted filter. base: bool per row (other filters). tags: facet -> set of values per row.
    chosen: facet -> selected values (empty = no filter). Values of one facet widen the result (or),
    facets narrow it (and). Returns (bool per row, facet -> Counter of rows per value); the counts of a
    facet ignore its own selection, so they say what each value would give."""
    hit = {f: [not chosen.get(f) or not row.isdisjoint(chosen[f]) for row in rows] for f, rows in tags.items()}
    keep = [bool(b) and all(hit[f][i] for f in tags) for i, b in enumerate(base)]
    counts = {f: Counter(v for i, row in enumerate(rows) if base[i] and all(hit[o][i] for o in tags if o != f)
                         for v in row)
              for f, rows in tags.items()}
    return keep, counts


def trim_footer(df: pd.DataFrame) -> pd.DataFrame:
    """Drop the summary block that the filtering scripts write under the Kinematics frames
    (blank row, 'Time Duration', Mean/Std/Median/Min/Max/Max_Normalized_Mean/CV, 'Height Window').
    Those rows carry a label instead of a number in 'Time', so keeping numeric-Time rows works for
    v1 (9 footer rows) and v2 (10) files and is a no-op on already-trimmed data. Text columns that
    become fully numeric are converted."""
    if 'Time' not in df.columns:
        return df
    t = pd.to_numeric(df['Time'], errors='coerce')
    if t.notna().all():
        return df
    out = df[t.notna()].copy()
    for col in out.select_dtypes(include=['object']).columns:
        try:
            out[col] = pd.to_numeric(out[col])
        except (ValueError, TypeError):
            pass
    return out


def is_variability_sheet(name) -> bool:
    """Sheets holding within-recording spread: Std, IQR, P5-P95 Range (also CV, variance). These values are
    skewed and positive, so the progression model log-transforms them by default.
    Only the part after the last '_' counts: 'Footprint_SD' is one, 'SD_rats_Mean' (a strain) is not."""
    return bool(re.search(r'\b(std|sd|iqr|range|cv|var|variance)\b', str(name).split('_')[-1], re.IGNORECASE))


def read_parquet_zip(content: bytes, filename: str) -> dict:
    """ZIP of Parquet files -> {sheet name: DataFrame}. The converter names its files '<name>_<sheet>.parquet'
    inside '<name>_parquet.zip': '<name>_' is removed, so the sheets are named as in the Excel file. ZIPs inside
    the ZIP (the download of the cloud converter) are read too; '<name>_' stays when two files share a sheet name."""
    def parts(data, zip_name):
        # '(1)' = the browser's suffix for a repeated download.
        prefix = re.sub(r'_parquet( ?\(\d+\))?\.zip$', '_', zip_name, flags=re.IGNORECASE)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for member in z.namelist():
                stem = member.split('/')[-1]
                if stem.lower().endswith('.parquet'):
                    full = stem[:-len('.parquet')]
                    yield full.removeprefix(prefix) or full, full, pd.read_parquet(io.BytesIO(z.read(member)))
                elif stem.lower().endswith('.zip'):
                    yield from parts(z.read(member), stem)
    found = list(parts(content, filename))
    unique = len({short for short, _, _ in found}) == len(found)
    return {short if unique else full: df for short, full, df in found}


def format_pval(x) -> str:
    """Format a p-value float with scientific precision."""
    if pd.isna(x):
        return "NaN"
    try:
        val = float(x)
        return f"{val:.4f}" if val > 0.0001 else "<0.0001"
    except (ValueError, TypeError):
        return str(x)


if __name__ == "__main__":
    # Self-check: v2 footer (blank, Time Duration, 7 stats, Height Window) is removed, data kept, idempotent.
    frames = pd.DataFrame({'Time': [0.0, 0.01, 0.02], 'Hip Height (Left)': [1.0, 2.0, 3.0]})
    labels = ['Time Duration', 'Mean', 'Std', 'Median', 'Min', 'Max', 'Max_Normalized_Mean', 'CV',
              'Height Window (start, end s)']
    footer = pd.DataFrame({'Time': [None] + labels, 'Hip Height (Left)': [None] + [9.0] * len(labels)})
    raw = pd.concat([frames, footer], ignore_index=True).astype(object)
    out = trim_footer(raw)
    assert len(out) == 3 and out['Time'].dtype.kind == 'f', out
    assert trim_footer(out) is out
    # Measurement groups: names with and without unit, mm, m/s^2, '... Paw ...' and L/R mean variants.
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
    assert n["g"] == {"A": 1, "B": 1} and n["s"] == {"L": 1, "R": 1}   # a facet's counts ignore its own choice
    assert apply_facets([True] * 3, tags, {})[0] == [True] * 3
    assert apply_facets([False, True, True], tags, {"g": ["A", "B"]})[0] == [False, True, True]
    for name, expected in {"Std": True, "P5-P95 Range": True, "IQR": True, "P5_P95_Range": True, "exp1_IQR": True,
                           "Median": False, "Time Duration": False, "Max": False, "Min": False, "SD": True, "CV (%)": True, "merged SD": True, "exp1_Std": True,
                           "Mean": False, "SD_rats_Mean": False, "Data": False, "Stride": False}.items():
        assert is_variability_sheet(name) is expected, name

    def make_zip(files):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n, content in files.items():
                z.writestr(n, content)
        return buf.getvalue()
    pq = pd.DataFrame({'Ids': ['a'], 'x': [1.0]}).to_parquet(index=False)
    exp1, exp2 = (make_zip({f"{e}_Mean.parquet": pq, f"{e}_Std.parquet": pq}) for e in ("exp_1", "exp_2"))
    assert list(read_parquet_zip(exp1, "exp_1_parquet.zip")) == ["Mean", "Std"]
    assert list(read_parquet_zip(exp1, "exp_1_parquet (1).zip")) == ["Mean", "Std"]
    assert list(read_parquet_zip(exp1, "renamed.zip")) == ["exp_1_Mean", "exp_1_Std"]
    assert list(read_parquet_zip(make_zip({"exp_1_parquet.zip": exp1}), "converted_files_parquet.zip")) == ["Mean", "Std"]
    assert list(read_parquet_zip(make_zip({"exp_1_parquet.zip": exp1, "exp_2_parquet.zip": exp2}), "c.zip")) == \
        ["exp_1_Mean", "exp_1_Std", "exp_2_Mean", "exp_2_Std"]
    print("data_mappings self-check passed")
