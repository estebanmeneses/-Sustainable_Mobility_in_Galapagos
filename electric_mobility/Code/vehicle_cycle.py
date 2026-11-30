import os
import warnings

import numpy as np
import openpyxl
import pandas as pd

import driving_cycle as driving
import plot_style
import power_cycle as power
import state_of_charge as soc
from driving_cycle import plot_daily_profile
from power_cycle import plot_power_profile
from state_of_charge import plot_soc_profile
from utils import save_excel

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

FULL_FILE      = "data/full_activity_profile.xlsx"
ISLANDS        = ["San Cristobal", "Isabela", "Santa Cruz"]
ISLAND_DIR     = {"San Cristobal": "San_Cristobal", "Isabela": "Isabela", "Santa Cruz": "Santa_Cruz"}
ISLAND_ROW     = {"San Cristobal": 12, "Isabela": 13, "Santa Cruz": 14}
VEHICLE_SHEETS = ["SUV", "Truck", "PickUp", "Bus", "Motorcycle", "Micromobilidad"]

BAND_SIZE = 3 * 3600   # seconds per 3-hour band
ELEVATION_CHECK_FILE = "output/control_elevacion.xlsx"


def write_elevation_check(trip_log: list) -> None:
    """Saves the elevation route check (per trip and daily balance)."""
    if not trip_log:
        return
    trips = pd.DataFrame(trip_log)
    daily = (trips.groupby(["Isla", "Vehículo"], sort=False)["Desnivel aplicado (m)"]
                  .sum().round(1).reset_index()
                  .rename(columns={"Desnivel aplicado (m)": "Desnivel neto del día (m)"}))

    print(f"\n{'='*55}\n  ELEVATION CHECK PER TRIP\n{'='*55}")
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(trips.drop(columns=["Inicio", "Fin"]).to_string(index=False))
        print("\nNet daily elevation change:")
        print(daily.to_string(index=False))

    os.makedirs("output", exist_ok=True)

    def write(path):
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            trips.to_excel(writer, sheet_name="Viajes", index=False)
            daily.to_excel(writer, sheet_name="Balance diario", index=False)

    saved = save_excel(write, ELEVATION_CHECK_FILE)
    print(f"Elevation check saved: {saved}")


def run_multi_island_analysis():
    """Runs the full cycle for each vehicle × island.

    Returns:
        band_kwh         : dict {island: {sheet: [kWh_b0..kWh_b7]}}
        distances        : dict {island: {sheet: km}}
        grid_p_profiles  : dict {island: {sheet: np.ndarray(86400)}} in kW
        soc_ch_profiles  : dict {island: {sheet: np.ndarray(86400)}} SoC with charging [0-1]
    """
    os.makedirs("results", exist_ok=True)
    distances        = {}
    band_kwh         = {}
    grid_p_profiles  = {}
    soc_ch_profiles  = {}
    driving_profiles = {}
    trip_log         = []

    for island in ISLANDS:
        island_dir = ISLAND_DIR[island]
        dc_folder  = f"results/driving_cycle/{island_dir}"
        pc_folder  = f"results/power_cycle/{island_dir}"
        sc_folder  = f"results/state_of_charge/{island_dir}"
        ov_folder  = f"results/overview/{island_dir}"
        for folder in (dc_folder, pc_folder, sc_folder, ov_folder):
            os.makedirs(folder, exist_ok=True)
        distances[island]        = {}
        band_kwh[island]         = {}
        grid_p_profiles[island]  = {}
        soc_ch_profiles[island]  = {}
        driving_profiles[island] = {}
        print(f"\n{'='*55}")
        print(f"  ISLAND: {island}")
        print(f"{'='*55}")

        for sheet in VEHICLE_SHEETS:
            print(f"\n--- {sheet} ---")

            v, frr, theta = driving.generate_driving_profile(FULL_FILE, sheet, island=island,
                                                             trip_log=trip_log)
            p_req, bat_cap = power.calculate_power(v, frr, theta, FULL_FILE, sheet)
            soc_no, _, _, _ = soc.calculate_soc(p_req, bat_cap, FULL_FILE, sheet, island=island)
            soc_ch, _, _, final_s, grid_e, grid_p = soc.calculate_soc_with_charging(
                p_req, bat_cap, FULL_FILE, sheet, island=island)

            dist_km = float(np.sum(v) / 3600.0)
            distances[island][sheet]        = dist_km
            driving_profiles[island][sheet] = (v.copy(), frr.copy(), theta.copy())

            band_kwh[island][sheet] = [
                float(np.sum(grid_p[i * BAND_SIZE:(i + 1) * BAND_SIZE]) / 3600)
                for i in range(8)
            ]
            grid_p_profiles[island][sheet]  = grid_p.copy()
            soc_ch_profiles[island][sheet]  = soc_ch.copy()

            print(f"  Distance: {dist_km:.2f} km | Grid: {grid_e:.2f} kWh | SoC at 24:00: {final_s*100:.1f}%")

            safe_name = sheet.replace(" ", "_")
            time_h    = np.arange(86400) / 3600.0

            plot_daily_profile(v, sheet, island,
                               save_path=f"{dc_folder}/{safe_name}.png")
            plot_power_profile(p_req, sheet, island,
                               save_path=f"{pc_folder}/{safe_name}.png")
            plot_soc_profile(soc_no, soc_ch, bat_cap, grid_e, final_s, sheet, island,
                             save_path=f"{sc_folder}/{safe_name}.png")

            # --- Operational Overview (speed + power + SoC) ---
            fig1, (ax1, ax2, ax3) = plot_style.figure(plot_style.WIDTH_MEDIUM, 125, nrows=3, sharex=True)
            ax1.plot(time_h, v, color=plot_style.SPEED_COLOR,
                     linewidth=plot_style.LINE_THIN, rasterized=True)
            ax1.set_ylabel("Speed [km/h]")
            ax1.set_ylim(bottom=0)
            plot_style.panel_label(ax1, "a")

            p_traction = np.where(p_req > 0, p_req, 0)
            p_regen    = np.where(p_req < 0, p_req, 0)
            ax2.fill_between(time_h, grid_p, 0, color=plot_style.GRID_COLOR,
                             linewidth=0, label="Grid charging")
            ax2.plot(time_h, p_traction, color=plot_style.TRACTION_COLOR,
                     linewidth=plot_style.LINE_THIN, label="Traction", rasterized=True)
            ax2.plot(time_h, p_regen, color=plot_style.REGEN_COLOR,
                     linewidth=plot_style.LINE_THIN, label="Regenerative braking", rasterized=True)
            ax2.axhline(0, color=plot_style.AXIS, linewidth=0.6)
            ax2.set_ylabel("Power [kW]")
            plot_style.panel_label(ax2, "b")

            ax3.plot(time_h, soc_ch * 100, color=plot_style.SOC_COLOR)
            ax3.set_ylabel("State of charge [%]")
            ax3.set_ylim(-5, 105)
            plot_style.panel_label(ax3, "c")
            plot_style.time_axis(ax3)
            handles, labels = ax2.get_legend_handles_labels()
            plot_style.legend_below(fig1, handles[1:] + handles[:1], labels[1:] + labels[:1])

            plot_style.save(fig1, f"{ov_folder}/{safe_name}_operational_overview.png")

            # --- Charging Cycle (SoC without/with charging) ---
            fig2, (ax_t, ax_b) = plot_style.figure(plot_style.WIDTH_MEDIUM, 95, nrows=2, sharex=True)
            soc.plot_soc_axes(ax_t, ax_b, soc_no, soc_ch, sheet, island)
            plot_style.save(fig2, f"{ov_folder}/{safe_name}_charging_cycle.png")

    write_elevation_check(trip_log)

    # --- Write distances to Q12:Q14 of each sheet ---
    wb = openpyxl.load_workbook(FULL_FILE)
    print(f"\n{'Vehicle':15s}{'Island':15s}{'Expected (km)':>14s}{'Real (km)':>11s}{'Diff (%)':>9s}")
    for sheet in VEHICLE_SHEETS:
        ws = wb[sheet]
        for island, q_row in ISLAND_ROW.items():
            real = round(distances[island][sheet], 2)
            ws.cell(row=q_row, column=17, value=real)
            expected = ws.cell(row=q_row, column=16).value
            if isinstance(expected, (int, float)) and expected:
                print(f"{sheet:15s}{island:15s}{expected:14.2f}{real:11.2f}"
                      f"{100 * (real - expected) / expected:+9.1f}")
    try:
        wb.save(FULL_FILE)
        print(f"\nDistances saved to {FULL_FILE} (Q12:Q14 of each sheet)")
    except PermissionError:
        print(f"\nWarning: {FULL_FILE} is open; Q12:Q14 were not updated.")
    print("Figures saved to results/")

    return band_kwh, distances, grid_p_profiles, soc_ch_profiles, driving_profiles


if __name__ == "__main__":
    run_multi_island_analysis()
