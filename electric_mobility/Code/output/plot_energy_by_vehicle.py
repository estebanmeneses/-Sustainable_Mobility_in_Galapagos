import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import fleet_power
import plot_style

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
YEAR       = 2050
ISLANDS    = ["Santa Cruz", "San Cristobal", "Isabela"]
SCENARIOS  = ["Low", "Medium", "High"]
OUTPUT_DIR = os.path.join("results", "fleet_power", str(YEAR))
# ============================================================

ISLAND_LABELS = {"San Cristobal": "San Cristóbal"}

# Stacking order (bottom to top) and legend names.
CATEGORIES = {
    "Truck":          "Trucks",
    "Bus":            "Buses",
    "PickUp":         "Pickups",
    "SUV":            "Cars",
    "Motorcycle":     "Motorcycles",
    "Micromobilidad": "Micromobility",
}


def daily_energy_mwh(grid_profiles: dict, island: str, scenario: str, year: int) -> dict:
    """Daily grid energy (MWh/d) of the island fleet for each vehicle type."""
    y_idx = fleet_power.YEARS.index(year)
    counts = fleet_power.get_fleet_counts(island, scenario)
    return {vehicle: float(grid_profiles[island][vehicle].sum()) / 3600.0
                     * counts[vehicle][y_idx] / 1000.0
            for vehicle in CATEGORIES}


def run(grid_profiles: dict = None) -> None:
    if grid_profiles is None:
        grid_profiles = fleet_power.load_grid_profiles()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    fig, axes = plot_style.figure(plot_style.WIDTH_DOUBLE, 80, ncols=len(ISLANDS))
    x = np.arange(len(SCENARIOS))
    for ax, island, label in zip(axes, ISLANDS, "abc"):
        energy = {s: daily_energy_mwh(grid_profiles, island, s, YEAR) for s in SCENARIOS}
        bottom = np.zeros(len(SCENARIOS))
        for vehicle, name in CATEGORIES.items():
            values = np.array([energy[s][vehicle] for s in SCENARIOS])
            ax.bar(x, values, bottom=bottom, width=0.6, label=name,
                   color=plot_style.VEHICLE_COLORS[vehicle], edgecolor="white", linewidth=0.5)
            bottom += values

        top = bottom.max()
        for xi, total in zip(x, bottom):
            ax.text(xi, total + 0.01 * top, f"{total:.1f}", ha="center", va="bottom",
                    fontsize=plot_style.FONT_SIZE_SMALL)
        ax.set_ylim(0, 1.12 * top)
        ax.set_xticks(x)
        ax.set_xticklabels(SCENARIOS)
        ax.tick_params(axis="x", length=0)
        plot_style.panel_label(ax, label, ISLAND_LABELS.get(island, island))

        print(f"{island:15s}" + "  ".join(f"{s}: {t:.2f}" for s, t in zip(SCENARIOS, bottom))
              + " MWh/d")

    axes[0].set_ylabel("Daily electricity demand [MWh/d]")
    plot_style.legend_below(fig, ncols=len(CATEGORIES))

    save_path = os.path.join(OUTPUT_DIR, f"energy_by_vehicle_{YEAR}.png")
    plot_style.save(fig, save_path)
    print(f"Saved: {save_path}")


if __name__ == "__main__":
    run()
