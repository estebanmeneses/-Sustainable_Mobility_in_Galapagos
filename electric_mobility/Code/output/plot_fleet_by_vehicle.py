import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import fleet_power
import plot_style
from utils import vehicle_label

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
YEARS      = [2030, 2035, 2040, 2045, 2050]
ISLANDS    = ["San Cristobal", "Isabela", "Santa Cruz", "Galápagos"]
SCENARIOS  = ["Low", "Medium", "High"]
OUTPUT_DIR = os.path.join("results", "fleet_power")
# ============================================================

REAL_ISLANDS  = ["San Cristobal", "Isabela", "Santa Cruz"]
VEHICLE_KEYS  = list(fleet_power.SHEET_TO_FLEET.values())
t_h           = np.arange(86400) / 3600.0


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def power_by_vehicle_mw(grid_profiles: dict, island: str, scenario: str, year: int) -> dict:
    """Fleet charging power (MW) of each vehicle type."""
    y_idx = fleet_power.YEARS.index(year)
    islands_to_sum = REAL_ISLANDS if island == "Galápagos" else [island]

    power_by_vehicle = {v: np.zeros(86400) for v in VEHICLE_KEYS}
    for isl in islands_to_sum:
        counts = fleet_power.get_fleet_counts(isl, scenario)
        for vehicle in VEHICLE_KEYS:
            grid_p = grid_profiles[isl][vehicle]          # kW, single vehicle
            power_by_vehicle[vehicle] += grid_p * counts[vehicle][y_idx] / 1000.0  # MW
    return power_by_vehicle


def plot_case(grid_profiles: dict, island: str, scenario: str, year: int,
              save_path: str, y_max: float) -> None:
    power_by_vehicle = power_by_vehicle_mw(grid_profiles, island, scenario, year)
    total_mw = sum(power_by_vehicle.values())

    print(f"Island: {island} | Scenario: {scenario} | Year: {year}")
    print(f"  Total peak power: {total_mw.max():.4f} MW")
    for vehicle in VEHICLE_KEYS:
        print(f"    {vehicle:15s}: peak {power_by_vehicle[vehicle].max():.4f} MW")

    fig, ax = plot_style.figure(plot_style.WIDTH_DOUBLE, 80)
    colors = [fleet_power.VEHICLE_COLORS[v] for v in VEHICLE_KEYS]
    keep = plot_style.change_points(*power_by_vehicle.values())
    ax.stackplot(t_h[keep], *[power_by_vehicle[v][keep] for v in VEHICLE_KEYS],
                 labels=[vehicle_label(v) for v in VEHICLE_KEYS], colors=colors,
                 edgecolor="white", linewidth=0.5)
    ax.plot(t_h[keep], total_mw[keep], color=plot_style.INK,
            linewidth=plot_style.LINE_THIN, label="Total")

    ax.set_ylabel("Charging power [MW]")
    ax.set_ylim(0, y_max)
    plot_style.time_axis(ax)
    plot_style.legend_below(fig, ncols=len(VEHICLE_KEYS) + 1)

    plot_style.save(fig, save_path)
    print(f"  Saved: {save_path}")


def run(grid_profiles: dict = None) -> None:
    if grid_profiles is None:
        grid_profiles = fleet_power.load_grid_profiles()
    for year in YEARS:
        for island in ISLANDS:
            # Same y-range for the three scenarios of one island and year.
            peak = max(sum(power_by_vehicle_mw(grid_profiles, island, s, year).values()).max()
                       for s in SCENARIOS)
            y_max = 1.05 * peak if peak > 0 else 1
            for scenario in SCENARIOS:
                scenario_dir = os.path.join(OUTPUT_DIR, str(year), scenario.lower())
                os.makedirs(scenario_dir, exist_ok=True)
                save_path = os.path.join(
                    scenario_dir, f"{safe_name(island)}_por_vehiculo_{year}.png"
                )
                plot_case(grid_profiles, island, scenario, year, save_path, y_max)


if __name__ == "__main__":
    run()
