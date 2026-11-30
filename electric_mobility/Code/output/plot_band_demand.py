import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import fleet_power
import plot_style

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
YEARS      = [2026, 2050]
ISLANDS    = ["Santa Cruz"]   # "San Cristobal" | "Isabela" | "Santa Cruz" | "Galápagos"
SCENARIOS  = ["Low", "Medium", "High"]
OUTPUT_DIR = os.path.join("results", "fleet_power", "franjas")
# ============================================================

REAL_ISLANDS  = ["San Cristobal", "Isabela", "Santa Cruz"]
VEHICLE_KEYS  = list(fleet_power.SHEET_TO_FLEET.values())
BAND_SIZE     = 3 * 3600
BAND_LABELS   = plot_style.band_labels(3)


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def band_demand_kwh(grid_profiles: dict, island: str, scenario: str, year: int) -> np.ndarray:
    """Fleet grid energy (kWh) in each 3-hour band."""
    y_idx = fleet_power.YEARS.index(year)
    islands_to_sum = REAL_ISLANDS if island == "Galápagos" else [island]
    power_kw = np.zeros(86400)
    for isl in islands_to_sum:
        counts = fleet_power.get_fleet_counts(isl, scenario)
        for vehicle in VEHICLE_KEYS:
            power_kw += grid_profiles[isl][vehicle] * counts[vehicle][y_idx]
    return power_kw.reshape(8, BAND_SIZE).sum(axis=1) / 3600.0


def plot_case(grid_profiles: dict, island: str, year: int, save_path: str) -> None:
    x = np.arange(len(BAND_LABELS))
    width = 0.27
    fig, ax = plot_style.figure(plot_style.WIDTH_MEDIUM, 70)

    print(f"Island: {island} | Year: {year}")
    for offset, scenario in zip([-1, 0, 1], SCENARIOS):
        values = band_demand_kwh(grid_profiles, island, scenario, year)
        ax.bar(x + offset * width, values / 1000.0, width=width,
               label=scenario, color=fleet_power.SCENARIO_COLORS[scenario],
               edgecolor="white", linewidth=0.5)
        print(f"  {scenario:6s}: {values.sum() / 1000:.2f} MWh/day")

    ax.set_xlabel("Time band [h]")
    ax.set_ylabel("Charging demand [MWh]")
    ax.set_ylim(bottom=0)
    ax.set_xticks(x)
    ax.set_xticklabels(BAND_LABELS)
    ax.tick_params(axis="x", length=0)
    plot_style.legend_below(fig, ncols=3, title="Scenario")

    plot_style.save(fig, save_path)
    print(f"  Saved: {save_path}")


def run(grid_profiles: dict = None) -> None:
    if grid_profiles is None:
        grid_profiles = fleet_power.load_grid_profiles()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for year in YEARS:
        for island in ISLANDS:
            plot_case(grid_profiles, island, year,
                      os.path.join(OUTPUT_DIR, f"{safe_name(island)}_{year}.png"))


if __name__ == "__main__":
    run()
