import os

import fleet_power
import vehicle_cycle
from utils import check_files_closed
from output import (export_fleet_by_vehicle, export_grid_profiles, export_paper_figures,
                    plot_energy_by_vehicle, plot_fleet_by_vehicle, plot_fleet_query)

GRID_PROFILES_FILE = "output/grid_profiles.pkl"
FLEET_RESULTS_FILE = "output/fleet_results.pkl"
INPUT_FILES        = [vehicle_cycle.FULL_FILE, *fleet_power.FLEET_FILES, "config.py"]


def check_results_up_to_date() -> None:
    """Checks that the main.py results exist and are newer than the input data."""
    results = [GRID_PROFILES_FILE, FLEET_RESULTS_FILE]
    missing = [p for p in results if not os.path.exists(p)]
    if missing:
        print("\nMissing main.py results: " + ", ".join(missing))
        print("Run first: python main.py")
        raise SystemExit(1)

    last_run = min(os.path.getmtime(p) for p in results)
    changed = [f for f in INPUT_FILES if os.path.getmtime(f) > last_run]
    if changed:
        print("\nThese files changed after the last run of main.py:")
        for f in changed:
            print(f"   - {f}")
        print("Run first: python main.py")
        raise SystemExit(1)


if __name__ == "__main__":
    check_results_up_to_date()
    check_files_closed([export_grid_profiles.OUTPUT_FILE, export_fleet_by_vehicle.OUTPUT_FILE])

    grid_profiles = fleet_power.load_grid_profiles(GRID_PROFILES_FILE)
    all_power, all_energy, _ = fleet_power.load_results(FLEET_RESULTS_FILE)

    export_grid_profiles.main(grid_profiles)
    export_fleet_by_vehicle.main(grid_profiles)
    plot_fleet_query.run(all_power, all_energy)
    plot_fleet_by_vehicle.run(grid_profiles)
    plot_energy_by_vehicle.run(grid_profiles)
    export_paper_figures.run()
