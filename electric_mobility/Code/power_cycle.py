import numpy as np
import matplotlib.pyplot as plt

import plot_style

from utils import load_vehicle_params


def calculate_power(v_24h, frr_profile, theta_24, excel_file, sheet_name):
    """Computes the required electric power profile for the given vehicle."""
    tech_params = load_vehicle_params(excel_file, sheet_name)

    m = float(tech_params.get("Total Mass", 2300.0))
    Cd = float(tech_params.get("Drag Coefficient", 0.35))
    A = float(tech_params.get("Frontal Area", 2.8))
    eta_mot = float(tech_params.get("Motor efficiency", 0.90))
    eta_reg = float(tech_params.get("Generator efficiency", 0.70))
    k_rec = float(tech_params.get("Recovery factor", 0.50))
    battery_capacity_kwh = float(tech_params.get("Battery Capacity", 80.0))
    print(f"Parameters for {sheet_name}: Mass={m} kg, Cd={Cd}, A={A} m², "
          f"Motor Eff={eta_mot}, Reg Eff={eta_reg}, Recovery Factor={k_rec}, "
          f"Battery Cap={battery_capacity_kwh} kWh")

    g = 9.81
    rho = 1.225

    v_ms = v_24h / 3.6
    accel = np.diff(v_ms, prepend=0)

    F_roll = m * g * frr_profile * np.cos(theta_24)
    F_aero = 0.5 * rho * Cd * A * v_ms**2
    F_grad = m * g * np.sin(theta_24)
    F_accel = m * accel

    F_total = F_roll + F_aero + F_grad + F_accel
    p_wheels_kw = (F_total * v_ms) / 1000.0
    p_req_kw = np.zeros_like(p_wheels_kw)
    p_req_kw[p_wheels_kw > 0] = p_wheels_kw[p_wheels_kw > 0] / eta_mot
    p_req_kw[p_wheels_kw < 0] = p_wheels_kw[p_wheels_kw < 0] * eta_reg * k_rec

    return p_req_kw, battery_capacity_kwh


def plot_power_profile(p_req, sheet, island, zoom_start=15, zoom_end=17, save_path=None):
    time_axis = np.arange(86400) / 3600.0
    fig, (ax1, ax2) = plot_style.figure(plot_style.WIDTH_MEDIUM, 100, nrows=2, sharey=True)

    zoom_mask = (time_axis >= zoom_start) & (time_axis <= zoom_end)
    for ax, mask, label in [(ax1, np.ones_like(zoom_mask), "a"), (ax2, zoom_mask, "b")]:
        t, p = time_axis[mask], p_req[mask]
        ax.plot(t, np.where(p > 0, p, 0), color=plot_style.TRACTION_COLOR,
                linewidth=plot_style.LINE_THIN, label="Traction", rasterized=True)
        ax.plot(t, np.where(p < 0, p, 0), color=plot_style.REGEN_COLOR,
                linewidth=plot_style.LINE_THIN, label="Regenerative braking", rasterized=True)
        ax.axhline(0, color=plot_style.AXIS, linewidth=0.6)
        ax.set_ylabel("Power [kW]")
        plot_style.panel_label(ax, label)

    plot_style.time_axis(ax1)
    ax1.set_xlabel("Time [h]")
    plot_style.time_axis(ax2, zoom_start, zoom_end, step=1, minor_step=0.25)
    plot_style.legend_below(fig, ncols=2)

    if save_path:
        plot_style.save(fig, save_path)
    else:
        plt.show()


if __name__ == "__main__":
    from driving_cycle import generate_driving_profile

    # Configuration
    SHEET        = "PickUp"
    ISLAND       = "Santa Cruz"
    ZOOM_START_H = 15
    ZOOM_END_H   = 17

    FILE = "data/full_activity_profile.xlsx"
    v, frr, theta = generate_driving_profile(FILE, SHEET, island=ISLAND)
    p_req, cap = calculate_power(v, frr, theta, FILE, SHEET)
    plot_power_profile(p_req, SHEET, ISLAND, zoom_start=ZOOM_START_H, zoom_end=ZOOM_END_H)
