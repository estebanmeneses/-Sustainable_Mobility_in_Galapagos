import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fleet_power

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
YEARS      = [2030, 2035, 2040, 2045, 2050]
ISLANDS    = ["San Cristobal", "Isabela", "Santa Cruz", "Galápagos"]
SCENARIOS  = ["Low", "Medium", "High"]   # plotted together, overlaid
OUTPUT_DIR = os.path.join("results", "fleet_power")
# ============================================================

ALL_YEARS = fleet_power.YEARS


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def plot_case(all_power: dict, all_energy: dict, island: str, year: int, save_path: str) -> None:
    y_idx = ALL_YEARS.index(year)

    print(f"Island: {island} | Year: {year}")
    for scenario in SCENARIOS:
        power_mw   = all_power[island][scenario][y_idx]
        energy_mwh = all_energy[island][scenario][y_idx]
        print(f"  [{scenario:6s}] Peak power: {power_mw.max():.4f} MW | "
              f"Total daily energy: {energy_mwh[-1]:.4f} MWh")

    fleet_power.plot_scenario_profiles(
        {s: all_power[island][s][y_idx] for s in SCENARIOS},
        {s: all_energy[island][s][y_idx] for s in SCENARIOS},
        island, year, save_path,
    )
    print(f"  Saved: {save_path}")


def run(all_power: dict = None, all_energy: dict = None) -> None:
    if all_power is None or all_energy is None:
        all_power, all_energy, _ = fleet_power.load_results()
    for year in YEARS:
        year_dir = os.path.join(OUTPUT_DIR, str(year))
        os.makedirs(year_dir, exist_ok=True)
        for island in ISLANDS:
            save_path = os.path.join(year_dir, f"{safe_name(island)}.png")
            plot_case(all_power, all_energy, island, year, save_path)


if __name__ == "__main__":
    run()
