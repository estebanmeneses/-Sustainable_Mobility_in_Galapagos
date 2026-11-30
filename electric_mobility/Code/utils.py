import os

import pandas as pd

ISLANDS = ["San Cristobal", "Isabela", "Santa Cruz"]

# Vehicle names shown in figures (Excel sheet name -> label)
VEHICLE_LABELS = {"PickUp": "Pick-up", "Micromobilidad": "Micromobility"}


def vehicle_label(sheet: str) -> str:
    return VEHICLE_LABELS.get(sheet, sheet)


def check_files_closed(paths) -> None:
    """Checks that the output files are not open in another program."""
    locked = []
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r+b"):
                    pass
            except PermissionError:
                locked.append(path)
    if locked:
        print("\nClose these files before running the code:")
        for path in locked:
            print(f"   - {path}")
        raise SystemExit(1)


def save_excel(write_fn, path: str) -> str:
    """Saves the file with write_fn(path)."""
    try:
        write_fn(path)
        return path
    except PermissionError:
        print(f"\nCould not save '{path}': the file is open.")
        raise SystemExit(1)


def to_sec(s) -> int:
    """Converts an Excel time-like value to seconds of the day."""
    if pd.isna(s):
        return 0
    if not isinstance(s, str):
        return s.hour * 3600 + s.minute * 60 + s.second
    parts = list(map(int, s.split(":")))
    if len(parts) == 2:
        return parts[0] * 3600 + parts[1] * 60
    elif len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return 0


def load_vehicle_params(excel_file: str, sheet_name: str) -> dict:
    """Reads the vehicle technical parameters from columns O:P of the Excel sheet."""
    params_df = pd.read_excel(excel_file, sheet_name=sheet_name, usecols="O:P")
    params_df.columns = ["param", "value"]
    params_df = params_df.dropna(subset=["param"])
    return {str(k).strip(): v for k, v in zip(params_df["param"], params_df["value"])}


def extract_island_data(file_path: str, sheet_name: str, island_name: str):
    """Extracts the activity and charging rows of one island from a multi-island sheet.

    Returns (activity_df, charging_df) where:
      activity_df columns: 0=Start, 1=End, 2=RouteType, 3=RoadQuality, 4=Elevation
      charging_df columns: 0=Start, 1=End, 2=ChargeType, 3=Explanation
    """
    df = pd.read_excel(file_path, sheet_name=sheet_name)
    col_a = df.iloc[:, 0].astype(str)

    island_rows = df.index[col_a.str.contains(island_name, na=False)].tolist()
    if not island_rows:
        raise ValueError(f"Island '{island_name}' not found in sheet '{sheet_name}'")
    start_idx = island_rows[0] + 1

    other_islands = [i for i in ISLANDS if i != island_name]
    next_idxs = [r for r in df.index
                 if r > island_rows[0] and any(x in str(df.iloc[r, 0]) for x in other_islands)]
    end_idx = next_idxs[0] if next_idxs else len(df)

    # Columns B-F (positions 1-5): Start, End, RouteType, Road, Elevation
    activity_df = df.iloc[start_idx:end_idx, 1:6].reset_index(drop=True).dropna(how="all")
    activity_df.columns = range(5)

    # Columns I-L (positions 8-11): Start, End, ChargeType, Explanation
    charging_df = df.iloc[start_idx:end_idx, 8:12].reset_index(drop=True).dropna(how="all")
    charging_df.columns = range(4)

    return activity_df, charging_df
