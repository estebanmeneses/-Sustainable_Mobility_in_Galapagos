import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
import fleet_power
from utils import save_excel, check_files_closed

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
OUTPUT_FILE     = "output/demanda_flota_por_vehiculo.xlsx"
YEARS           = [2030, 2035, 2040, 2045, 2050]
SCENARIOS       = ["Low", "Medium", "High"]
ISLANDS         = ["San Cristobal", "Isabela", "Santa Cruz", "Galápagos"]
REAL_ISLANDS    = ["San Cristobal", "Isabela", "Santa Cruz"]
VEHICLE_KEYS    = list(fleet_power.SHEET_TO_FLEET.values())
MINUTES_PER_DAY = 1440   # resolution of the time-series sheets (60 s averages)
# ============================================================


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def compute_power_by_vehicle(grid_profiles: dict, island: str, scenario: str, year: int) -> dict:
    """Power (MW) per second for each vehicle type — same logic as plot_fleet_by_vehicle.py."""
    y_idx = fleet_power.YEARS.index(year)
    islands_to_sum = REAL_ISLANDS if island == "Galápagos" else [island]

    power_by_vehicle = {v: np.zeros(86400) for v in VEHICLE_KEYS}
    for isl in islands_to_sum:
        counts = fleet_power.get_fleet_counts(isl, scenario)
        for vehicle in VEHICLE_KEYS:
            grid_p = grid_profiles[isl][vehicle]
            power_by_vehicle[vehicle] += grid_p * counts[vehicle][y_idx] / 1000.0

    return power_by_vehicle


def downsample_to_minutes(power_seconds: np.ndarray) -> np.ndarray:
    """Averages 60 s blocks -> mean power per minute (MW). Preserves the exact daily energy."""
    return power_seconds.reshape(MINUTES_PER_DAY, 60).mean(axis=1)


def format_sheet(ws, n_cols: int, freeze_cell: str = "B2") -> None:
    for col in range(1, n_cols + 1):
        ws.cell(row=1, column=col).font = Font(bold=True)
    ws.freeze_panes = freeze_cell
    ws.auto_filter.ref = ws.dimensions
    for col in range(1, n_cols + 1):
        letter = get_column_letter(col)
        header = ws.cell(row=1, column=col).value
        ws.column_dimensions[letter].width = max(12, len(str(header)) + 2)


def main(grid_profiles: dict = None) -> None:
    check_files_closed([OUTPUT_FILE])
    if grid_profiles is None:
        grid_profiles = fleet_power.load_grid_profiles()
    os.makedirs("output", exist_ok=True)
    t_h = np.arange(MINUTES_PER_DAY) / 60.0  # time of day, 1-minute step

    resumen_rows = []
    series_by_combo = {}   # (island, scenario, year) -> {vehicle: array(1440)}

    for island in ISLANDS:
        for scenario in SCENARIOS:
            for year in YEARS:
                print(f"Computing: {island} | {scenario} | {year}")
                power_by_vehicle = compute_power_by_vehicle(grid_profiles, island, scenario, year)
                total = sum(power_by_vehicle.values())

                for vehicle in VEHICLE_KEYS:
                    p = power_by_vehicle[vehicle]
                    resumen_rows.append({
                        "Isla":                  island,
                        "Escenario":              scenario,
                        "Año":                    year,
                        "Tipo de vehículo":       vehicle,
                        "Potencia pico (MW)":     round(float(p.max()), 4),
                        "Energía diaria (MWh)":   round(float(p.sum()) / 3600.0, 4),
                    })
                resumen_rows.append({
                    "Isla":                  island,
                    "Escenario":              scenario,
                    "Año":                    year,
                    "Tipo de vehículo":       "Total",
                    "Potencia pico (MW)":     round(float(total.max()), 4),
                    "Energía diaria (MWh)":   round(float(total.sum()) / 3600.0, 4),
                })

                series_by_combo[(island, scenario, year)] = {
                    v: downsample_to_minutes(p) for v, p in power_by_vehicle.items()
                }

    resumen_df = pd.DataFrame(resumen_rows)

    def write(path):
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            resumen_df.to_excel(writer, sheet_name="Resumen", index=False)
            format_sheet(writer.sheets["Resumen"], n_cols=resumen_df.shape[1], freeze_cell="A2")

            for island in ISLANDS:
                for scenario in SCENARIOS:
                    data = {"Hora del día (h)": t_h}
                    for year in YEARS:
                        power_by_vehicle_min = series_by_combo[(island, scenario, year)]
                        total_min = sum(power_by_vehicle_min.values())
                        for vehicle in VEHICLE_KEYS:
                            data[f"{year} - {vehicle} (MW)"] = power_by_vehicle_min[vehicle]
                        data[f"{year} - Total (MW)"] = total_min

                    df = pd.DataFrame(data)
                    sheet_name = f"{safe_name(island)}_{scenario}"[:31]
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    format_sheet(writer.sheets[sheet_name], n_cols=df.shape[1])

    saved = save_excel(write, OUTPUT_FILE)
    print(f"\nExcel saved: {saved}")
    print(f"  Sheet 'Resumen': {len(resumen_df)} rows (island x scenario x year x vehicle, incl. Total)")
    print(f"  Sheets per island+scenario: {len(ISLANDS) * len(SCENARIOS)} "
          f"({MINUTES_PER_DAY} rows each, columns grouped by year and vehicle type)")


if __name__ == "__main__":
    main()
