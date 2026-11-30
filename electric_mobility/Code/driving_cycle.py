import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

import plot_style

from config import FRR_ASPHALTED, FRR_GRAVEL, FRR_MIXED, VEHICLE_MAX_SPEED, CITY_CYCLE_ONLY

ROAD_FRR = {"asphalted": FRR_ASPHALTED, "gravel": FRR_GRAVEL, "mixed": FRR_MIXED}
from utils import to_sec, load_vehicle_params, extract_island_data
from data_cycles.wltc_loader import load_wltc_cycle
from data_cycles.whvc_loader import load_whvc_cycle

ISLAND_FOLDER = {
    "San Cristobal": "San_Cristobal",
    "Isabela":       "Isabela",
    "Santa Cruz":    "Santa_Cruz",
}


def fill_window(profile_array, start_time, end_time, phase_data):
    t_start, t_end = to_sec(start_time), to_sec(end_time)
    duration = t_end - t_start
    if duration <= 0:
        return profile_array
    n_reps = duration // len(phase_data)
    remainder = duration % len(phase_data)
    tiled_data = np.tile(phase_data, int(n_reps))
    if remainder > 0:
        tiled_data = np.concatenate([tiled_data, phase_data[:int(remainder)]])
    profile_array[t_start:t_end] = tiled_data
    return profile_array


def calculate_split_time(start_t, end_t, fraction):
    s_start, s_end = to_sec(start_t), to_sec(end_t)
    s_res = s_start + int((s_end - s_start) * fraction)
    return f"{s_res // 3600:02d}:{(s_res % 3600) // 60:02d}:{s_res % 60:02d}"


def load_route_profile(csv_name, island_folder=""):
    """Reads the route profile (distance_m, elevation_m) generated from the GPX file."""
    name = str(csv_name).replace("–", "-").replace("—", "-").strip()
    file_path = os.path.join("elevation_data", island_folder, f"{name}.csv")
    if not os.path.exists(file_path):
        print(f"Warning: File {name}.csv not found. Using theta=0.")
        return None
    df_route = pd.read_csv(file_path)
    if "distance_m" not in df_route.columns or "elevation_m" not in df_route.columns:
        raise ValueError(f"{file_path} has no distance_m/elevation_m columns. "
                         "Regenerate with: python elevation_data/gpx_to_elevation_profile.py")
    return df_route["distance_m"].values, df_route["elevation_m"].values


def theta_by_distance(v_kmh, route_dist_m, route_elev_m):
    """Road grade per second from the vehicle position along the route: sin(θ) = Δh / Δs."""
    ds = np.asarray(v_kmh, dtype=float) / 3.6
    s_end = np.cumsum(ds)
    s_start = s_end - ds
    L = float(route_dist_m[-1])

    h_end = np.interp(np.minimum(s_end, L), route_dist_m, route_elev_m)
    h_start = np.interp(np.minimum(s_start, L), route_dist_m, route_elev_m)
    dh = h_end - h_start

    sin_theta = np.zeros_like(ds)
    moving = ds > 0
    sin_theta[moving] = dh[moving] / ds[moving]
    theta = np.arcsin(np.clip(sin_theta, -1.0, 1.0))

    s_total = float(s_end[-1]) if len(s_end) else 0.0
    return theta, s_total, L, float(np.sum(dh))


def generate_driving_profile(file_path, sheet_name, island=None, trip_log=None):
    """Generates v_24h, frr_profile and theta_24h for a sheet (and optionally an island)."""
    tech_params = load_vehicle_params(file_path, sheet_name)
    pmr  = float(tech_params.get("Power to Tare Mass Ratio (PMR)", 0))
    mass = float(tech_params.get("Total Mass", 0))

    # Heavy-duty vehicles (> 3.5 t, categories N2/N3 and M2/M3): WHVC
    use_whvc = mass > 3500

    if use_whvc:
        cycle_label = "WHVC"
        city_phase, highway_phase = load_whvc_cycle()
    else:
        if pmr <= 22:
            v_class, class_num = "Class 1", 1
        elif pmr <= 34:
            v_class, class_num = "Class 2", 2
        else:
            v_class, class_num = "Class 3", 3
        cycle_label = f"WLTC {v_class}"
        city_phase, highway_phase = load_wltc_cycle(class_num)

    print(f"Vehicle on sheet '{sheet_name}' — Mass: {mass:.0f} kg, PMR: {pmr:.2f} — Cycle: {cycle_label}")

    island_folder = ISLAND_FOLDER.get(island, "") if island else ""
    city_vel    = city_phase["Speed"].values
    highway_vel = highway_phase["Speed"].values

    if sheet_name in CITY_CYCLE_ONLY:
        highway_vel = city_vel
        print(f"  {sheet_name}: always uses the urban (Low) phase of the cycle")

    v_max = VEHICLE_MAX_SPEED.get(sheet_name)
    if v_max is not None:
        def cap_speed(vel):
            return vel * (v_max / vel.max()) if vel.max() > v_max else vel
        city_vel, highway_vel = cap_speed(city_vel), cap_speed(highway_vel)
        print(f"  {sheet_name}: maximum speed limited to {v_max:.0f} km/h")

    v_24h = np.zeros(86400)
    frr_profile = np.zeros(86400)
    theta_24h = np.zeros(86400)

    if island is not None:
        activity_df, _ = extract_island_data(file_path, sheet_name, island)
    else:
        activity_df = pd.read_excel(file_path, sheet_name=sheet_name)

    for _, row in activity_df.iterrows():
        start_t, end_t = row.iloc[0], row.iloc[1]
        route_type = str(row.iloc[2]).strip().lower()
        road_quality = str(row.iloc[3]).strip().lower()
        elevation_route = str(row.iloc[4]).strip()

        t_start_idx, t_end_idx = to_sec(start_t), to_sec(end_t)
        duration = t_end_idx - t_start_idx
        if duration <= 0:
            continue

        if road_quality not in ROAD_FRR:
            raise ValueError(f"Unknown road quality '{row.iloc[3]}' in sheet '{sheet_name}'"
                             f"{f' ({island})' if island else ''}. Use Asphalted, Gravel or Mixed.")
        frr_profile[t_start_idx:t_end_idx] = ROAD_FRR[road_quality]

        if route_type == "low":
            v_24h = fill_window(v_24h, start_t, end_t, city_vel)
        elif route_type == "medium":
            v_24h = fill_window(v_24h, start_t, end_t, highway_vel)
        elif route_type == "mixed":
            m1 = calculate_split_time(start_t, end_t, 0.25)
            m2 = calculate_split_time(start_t, end_t, 0.50)
            m3 = calculate_split_time(start_t, end_t, 0.75)
            v_24h = fill_window(v_24h, start_t, m1, city_vel)
            v_24h = fill_window(v_24h, m1, m2, highway_vel)
            v_24h = fill_window(v_24h, m2, m3, city_vel)
            v_24h = fill_window(v_24h, m3, end_t, highway_vel)

        if elevation_route not in ("-", "nan", ""):
            route = load_route_profile(elevation_route, island_folder)
            if route is not None:
                theta_trip, s_sim, L, dh_applied = theta_by_distance(
                    v_24h[t_start_idx:t_end_idx], *route)
                theta_24h[t_start_idx:t_end_idx] = theta_trip
                dh_route = float(route[1][-1] - route[1][0])
                if s_sim < L:
                    print(f"  Warning: trip {start_t}-{end_t} ({elevation_route}) covers "
                          f"{s_sim/1000:.2f} km of a {L/1000:.2f} km route "
                          f"({100*s_sim/L:.0f}%); elevation change applied {dh_applied:+.0f} m "
                          f"of {dh_route:+.0f} m")
                if trip_log is not None:
                    trip_log.append({
                        "Isla": island, "Vehículo": sheet_name,
                        "Inicio": str(start_t), "Fin": str(end_t),
                        "Ruta": elevation_route,
                        "Largo ruta GPX (km)": round(L / 1000, 2),
                        "Distancia simulada (km)": round(s_sim / 1000, 2),
                        "Ruta recorrida (%)": round(min(100.0, 100 * s_sim / L), 1),
                        "Desnivel GPX (m)": round(dh_route, 1),
                        "Desnivel aplicado (m)": round(dh_applied, 1),
                    })

    return v_24h, frr_profile, theta_24h


def plot_daily_profile(v_24h, sheet, island, zoom_start=15, zoom_end=17, save_path=None):
    time_h = np.arange(86400) / 3600.0
    fig, (ax1, ax2) = plot_style.figure(plot_style.WIDTH_MEDIUM, 95, nrows=2, sharey=True)

    mask = (time_h >= zoom_start) & (time_h <= zoom_end)
    for ax, m, label in [(ax1, np.ones_like(mask), "a"), (ax2, mask, "b")]:
        ax.plot(time_h[m], v_24h[m], color=plot_style.SPEED_COLOR,
                linewidth=plot_style.LINE_THIN, rasterized=True)
        ax.set_ylabel("Speed [km/h]")
        ax.set_ylim(bottom=0)
        plot_style.panel_label(ax, label)
    plot_style.time_axis(ax1)
    ax1.set_xlabel("Time [h]")
    plot_style.time_axis(ax2, zoom_start, zoom_end, step=1, minor_step=0.25)

    if save_path:
        plot_style.save(fig, save_path)
    else:
        plt.show()


if __name__ == "__main__":
    # Configuration
    SHEET        = "PickUp"
    ISLAND       = "Santa Cruz"
    ZOOM_START_H = 15
    ZOOM_END_H   = 17

    v_24h, _, _ = generate_driving_profile("data/full_activity_profile.xlsx", SHEET, island=ISLAND)
    print(f"Total Distance: {np.sum(v_24h) / 3600.0:.2f} km")
    plot_daily_profile(v_24h, SHEET, ISLAND, zoom_start=ZOOM_START_H, zoom_end=ZOOM_END_H)
