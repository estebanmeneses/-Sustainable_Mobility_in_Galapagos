import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
import fleet_power

# ============================================================
#  CONFIGURACIÓN — editar aquí
# ============================================================
OUTPUT_FILE    = "output/potencia_por_vehiculo.xlsx"
ISLANDS        = ["San Cristobal", "Isabela", "Santa Cruz"]
VEHICLE_SHEETS = list(fleet_power.SHEET_TO_FLEET.keys())
# ============================================================


def build_summary(grid_profiles: dict) -> pd.DataFrame:
    """Potencia pico y energía diaria de un solo vehículo, por isla y tipo."""
    rows = []
    for island in ISLANDS:
        for vehicle in VEHICLE_SHEETS:
            p = grid_profiles[island][vehicle]
            rows.append({
                "Isla":                  island,
                "Tipo de vehículo":      vehicle,
                "Potencia pico (kW)":    round(float(p.max()), 3),
                "Energía diaria (kWh)":  round(float(p.sum()) / 3600.0, 3),
            })
    return pd.DataFrame(rows)


def format_sheet(ws, n_cols: int, freeze_cell: str = "A2") -> None:
    for col in range(1, n_cols + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True)
    ws.freeze_panes = freeze_cell
    ws.auto_filter.ref = ws.dimensions
    for col in range(1, n_cols + 1):
        letter = get_column_letter(col)
        header = ws.cell(row=1, column=col).value
        ws.column_dimensions[letter].width = max(14, len(str(header)) + 2)


def main() -> None:
    grid_profiles = fleet_power.load_grid_profiles()
    summary_df    = build_summary(grid_profiles)
    time_h        = np.arange(86400) / 3600.0

    os.makedirs("output", exist_ok=True)
    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Resumen", index=False)
        format_sheet(writer.sheets["Resumen"], n_cols=summary_df.shape[1])

        for vehicle in VEHICLE_SHEETS:
            data = {"Tiempo (h)": time_h}
            for island in ISLANDS:
                data[f"Potencia {island} (kW)"] = grid_profiles[island][vehicle]
            df = pd.DataFrame(data)
            df.to_excel(writer, sheet_name=vehicle, index=False)
            format_sheet(writer.sheets[vehicle], n_cols=df.shape[1])

    print(f"Excel guardado: {OUTPUT_FILE}")
    print(f"  Hoja 'Resumen': {len(summary_df)} filas (isla x tipo de vehiculo)")
    print(f"  Hojas por vehiculo: {', '.join(VEHICLE_SHEETS)} (86400 filas c/u, 1 col por isla)")


if __name__ == "__main__":
    main()
