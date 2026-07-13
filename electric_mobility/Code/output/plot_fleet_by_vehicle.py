import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import matplotlib.pyplot as plt
import fleet_power

# ============================================================
#  CONFIGURACIÓN — editar aquí
# ============================================================
YEARS      = [2030, 2035, 2040, 2045, 2050]
ISLANDS    = ["San Cristobal", "Isabela", "Santa Cruz", "Galápagos"]
SCENARIOS  = ["Low", "Medium", "High"]
OUTPUT_DIR = os.path.join("results", "fleet_power")
SHOW       = False   # True para abrir cada figura en pantalla además de guardarla
# ============================================================

REAL_ISLANDS  = ["San Cristobal", "Isabela", "Santa Cruz"]
VEHICLE_KEYS  = list(fleet_power.SHEET_TO_FLEET.values())
grid_profiles = fleet_power.load_grid_profiles()
t_h           = np.arange(86400) / 3600.0


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def plot_case(island: str, scenario: str, year: int, save_path: str) -> None:
    y_idx = fleet_power.YEARS.index(year)
    islands_to_sum = REAL_ISLANDS if island == "Galápagos" else [island]

    power_by_vehicle = {v: np.zeros(86400) for v in VEHICLE_KEYS}
    for isl in islands_to_sum:
        counts = fleet_power.get_fleet_counts(isl, scenario)
        for vehicle in VEHICLE_KEYS:
            grid_p = grid_profiles[isl][vehicle]          # kW, un solo vehículo
            power_by_vehicle[vehicle] += grid_p * counts[vehicle][y_idx] / 1000.0  # MW

    total_mw = sum(power_by_vehicle.values())

    print(f"Isla: {island} | Escenario: {scenario} | Año: {year}")
    print(f"  Potencia pico total: {total_mw.max():.4f} MW")
    for vehicle in VEHICLE_KEYS:
        print(f"    {vehicle:15s}: pico {power_by_vehicle[vehicle].max():.4f} MW")

    fig, ax = plt.subplots(figsize=(13, 6))
    colors = [fleet_power.VEHICLE_COLORS[v] for v in VEHICLE_KEYS]
    ax.stackplot(t_h, *[power_by_vehicle[v] for v in VEHICLE_KEYS],
                 labels=VEHICLE_KEYS, colors=colors, alpha=0.9)
    ax.plot(t_h, total_mw, color="black", linewidth=1.2, label="Total")

    ax.set_title(f"Potencia requerida por tipo de vehículo — {island} | {scenario} | {year}")
    ax.set_ylabel("Potencia (MW)")
    ax.set_xlabel("Hora del día (h)")
    ax.legend(loc="upper left", frameon=True)
    ax.grid(True, linestyle="--", alpha=0.4)

    plt.xlim(0, 24)
    plt.xticks(np.arange(0, 25, 1))
    fig.tight_layout()

    fig.savefig(save_path, dpi=150)
    print(f"  Guardado: {save_path}")

    if SHOW:
        plt.show()
    plt.close(fig)


if __name__ == "__main__":
    for year in YEARS:
        for scenario in SCENARIOS:
            scenario_dir = os.path.join(OUTPUT_DIR, str(year), scenario.lower())
            os.makedirs(scenario_dir, exist_ok=True)
            for island in ISLANDS:
                save_path = os.path.join(
                    scenario_dir, f"{safe_name(island)}_por_vehiculo_{year}.png"
                )
                plot_case(island, scenario, year, save_path)
