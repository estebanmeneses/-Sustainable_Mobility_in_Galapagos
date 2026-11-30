from functools import lru_cache

import numpy as np
import pandas as pd

import plot_style

FLEET_FILE_PATTERN = "results/osemosys_fleet_results/TotalCapacityAnnual_{}.csv"
YEARS      = list(range(2019, 2051))
PLOT_YEAR  = 2030   # editable

# OSeMOSYS TotalCapacityAnnual is given in thousands of vehicles
OSEMOSYS_UNIT = 1000.0

SCENARIOS = {
    "Low":    "low",
    "Medium": "medium",
    "High":   "high",
}
FLEET_FILES = [FLEET_FILE_PATTERN.format(s) for s in SCENARIOS.values()]

SHEET_TO_FLEET = {
    "SUV":            "SUV",
    "Truck":          "Truck",
    "PickUp":         "PickUp",
    "Bus":            "Bus",
    "Motorcycle":     "Motorcycle",
    "Micromobilidad": "Micromobilidad",
}

# OSeMOSYS electric technologies that make up each fleet type
FLEET_TECHNOLOGIES = {
    "SUV":            ["TXE_auto"],
    "Truck":          ["TXE_Camion", "TXE_Especial"],
    "PickUp":         ["TXE_neta"],
    "Bus":            ["TXE_Bus_furgo"],
    "Motorcycle":     ["TXE_moto"],
    "Micromobilidad": ["TXE_Micromo"],
}

SCENARIO_COLORS = plot_style.SCENARIO_COLORS
VEHICLE_COLORS  = plot_style.VEHICLE_COLORS

CALC_ISLANDS = ["San Cristobal", "Isabela", "Santa Cruz", "Galápagos"]

# OSeMOSYS region codes
OSEMOSYS_REGION = {
    "San Cristobal": "SC",
    "Isabela":       "IS",
    "Santa Cruz":    "STC",
}


@lru_cache(maxsize=None)
def read_capacity(scenario_file: str) -> pd.DataFrame:
    """Annual capacity per region and technology, in vehicles.

    Returns a DataFrame indexed by (REGION, TECHNOLOGY) with one column per year.
    Technologies or years absent from the file are zero.
    """
    df    = pd.read_csv(FLEET_FILE_PATTERN.format(scenario_file))
    table = df.pivot_table(index=["REGION", "TECHNOLOGY"], columns="YEAR",
                           values="VALUE", aggfunc="sum")
    return table.reindex(columns=YEARS).fillna(0) * OSEMOSYS_UNIT


def get_counts(island: str, scenario: str, fleet_key: str) -> np.ndarray:
    table  = read_capacity(SCENARIOS[scenario])
    region = OSEMOSYS_REGION[island]
    counts = np.zeros(len(YEARS))
    for tech in FLEET_TECHNOLOGIES[fleet_key]:
        if (region, tech) in table.index:
            counts += table.loc[(region, tech)].values.astype(float)
    return counts


def run(grid_p_profiles: dict):
    """Computes fleet power and energy per island and scenario.

    Args:
        grid_p_profiles: {island: {sheet: np.ndarray(86400)}} in kW

    Returns:
        all_power  : {island: {scenario: np.ndarray(32, 86400)}} in MW
        all_energy : {island: {scenario: np.ndarray(32, 86400)}} cumulative MWh
    """
    real_islands = ["San Cristobal", "Isabela", "Santa Cruz"]
    all_power    = {isl: {} for isl in CALC_ISLANDS}
    all_energy   = {isl: {} for isl in CALC_ISLANDS}

    for scenario_name in SCENARIOS:
        print(f"\nScenario: {scenario_name}")

        for island in real_islands:
            print(f"  {island}...")
            power_matrix = np.zeros((len(YEARS), 86400))

            for vc_sheet, fleet_key in SHEET_TO_FLEET.items():
                grid_p = grid_p_profiles[island][vc_sheet]   # kW, 86400 values
                counts = get_counts(island, scenario_name, fleet_key)

                for y_idx, count in enumerate(counts):
                    power_matrix[y_idx] += grid_p * count

            power_matrix /= 1000.0   # kW → MW
            all_power[island][scenario_name] = power_matrix

        # Galápagos = sum of the 3 islands
        galapagos = sum(all_power[isl][scenario_name] for isl in real_islands)
        all_power["Galápagos"][scenario_name] = galapagos

    # Cumulative energy in MWh for all islands
    for island in CALC_ISLANDS:
        for scenario_name, pm in all_power[island].items():
            em = np.zeros_like(pm)
            for y_idx in range(len(YEARS)):
                em[y_idx] = np.cumsum(pm[y_idx]) / 3600.0
            all_energy[island][scenario_name] = em

    plot_results(all_power, all_energy)
    return all_power, all_energy


def get_fleet_counts(island: str, scenario: str) -> dict:
    """Number of vehicles per year for each fleet type, for one island/scenario.

    Returns:
        {fleet_key: np.ndarray(len(YEARS))}
    """
    return {fleet_key: get_counts(island, scenario, fleet_key)
            for fleet_key in SHEET_TO_FLEET.values()}


def save_grid_profiles(grid_p_profiles: dict, path: str = "output/grid_profiles.pkl") -> None:
    """Saves the single-vehicle power profiles per island/type (kW, 86400 points)."""
    import pickle
    with open(path, "wb") as f:
        pickle.dump(grid_p_profiles, f)
    print(f"Vehicle profiles saved to {path}")


def load_grid_profiles(path: str = "output/grid_profiles.pkl") -> dict:
    import pickle
    with open(path, "rb") as f:
        return pickle.load(f)


def save_results(all_power: dict, all_energy: dict, path: str = "output/fleet_results.pkl") -> None:
    import pickle
    with open(path, "wb") as f:
        pickle.dump({"power": all_power, "energy": all_energy, "years": YEARS}, f)
    print(f"Results saved to {path}")


def load_results(path: str = "output/fleet_results.pkl") -> tuple:
    import pickle
    with open(path, "rb") as f:
        data = pickle.load(f)
    return data["power"], data["energy"], data["years"]


def plot_scenario_profiles(power_by_scenario: dict, energy_by_scenario: dict,
                           island: str, year: int, save_path: str) -> None:
    """Fleet power (a) and cumulative energy (b) of each scenario for one island and year."""
    time_h = np.arange(86400) / 3600.0
    fig, (ax1, ax2) = plot_style.figure(plot_style.WIDTH_MEDIUM, 100, nrows=2, sharex=True)

    for scenario_name, power_mw in power_by_scenario.items():
        style = dict(color=SCENARIO_COLORS[scenario_name],
                     linestyle=plot_style.SCENARIO_LINESTYLES[scenario_name],
                     linewidth=plot_style.LINE_NORMAL, label=scenario_name)
        ax1.plot(time_h, power_mw, **style)
        ax2.plot(time_h, energy_by_scenario[scenario_name], **style)

    ax1.set_ylabel("Charging power [MW]")
    ax1.set_ylim(bottom=0)
    plot_style.panel_label(ax1, "a")

    ax2.set_ylabel("Cumulative energy [MWh]")
    ax2.set_ylim(bottom=0)
    plot_style.panel_label(ax2, "b")
    plot_style.time_axis(ax2)
    plot_style.legend_below(fig, ncols=3, title="Scenario")

    plot_style.save(fig, save_path)


def plot_results(all_power: dict, all_energy: dict) -> None:
    import os
    output_dir = os.path.join("results", "fleet_power")
    os.makedirs(output_dir, exist_ok=True)

    year_idx  = YEARS.index(PLOT_YEAR)
    scenarios = list(SCENARIO_COLORS.keys())   # fixed order: Low, Medium, High

    for island in CALC_ISLANDS:
        safe_island = island.replace(" ", "_").replace("á", "a").replace("ó", "o")
        plot_scenario_profiles(
            {s: all_power[island][s][year_idx] for s in scenarios},
            {s: all_energy[island][s][year_idx] for s in scenarios},
            island, PLOT_YEAR,
            os.path.join(output_dir, f"{safe_island}_{PLOT_YEAR}.png"),
        )
