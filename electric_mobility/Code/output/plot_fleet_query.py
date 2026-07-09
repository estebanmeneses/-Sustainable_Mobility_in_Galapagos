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
SCENARIOS  = ["Low", "Medium", "High"]   # se grafican juntos, superpuestos
OUTPUT_DIR = os.path.join("results", "fleet_power")
SHOW       = False   # True para abrir cada figura en pantalla además de guardarla
# ============================================================

all_power, all_energy, ALL_YEARS = fleet_power.load_results()
t_seg = np.arange(86400)
t_h   = t_seg / 3600.0


def safe_name(island: str) -> str:
    return island.replace(" ", "_").replace("á", "a").replace("ó", "o")


def plot_case(island: str, year: int, save_path: str) -> None:
    y_idx = ALL_YEARS.index(year)

    print(f"Isla: {island} | Año: {year}")
    for scenario in SCENARIOS:
        potencia_mw = all_power[island][scenario][y_idx]
        energia_mwh = all_energy[island][scenario][y_idx]
        print(f"  [{scenario:6s}] Potencia pico: {potencia_mw.max():.4f} MW | "
              f"Energía total diaria: {energia_mwh[-1]:.4f} MWh")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 8), sharex=True)

    for scenario in SCENARIOS:
        color       = fleet_power.SCENARIO_COLORS[scenario]
        potencia_mw = all_power[island][scenario][y_idx]
        energia_mwh = all_energy[island][scenario][y_idx]
        ax1.plot(t_h, potencia_mw, color=color, linewidth=1.2, label=scenario)
        ax2.plot(t_h, energia_mwh, color=color, linewidth=1.2, label=scenario)

    ax1.set_title(f"Potencia — {island} | {year}")
    ax1.set_ylabel("Potencia (MW)")
    ax1.legend(loc="upper right", frameon=True)
    ax1.grid(True, linestyle="--", alpha=0.4)

    ax2.set_title("Energía acumulada desde medianoche")
    ax2.set_ylabel("Energía (MWh)")
    ax2.set_xlabel("Hora del día (h)")
    ax2.legend(loc="upper left", frameon=True)
    ax2.grid(True, linestyle="--", alpha=0.4)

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
        year_dir = os.path.join(OUTPUT_DIR, str(year))
        os.makedirs(year_dir, exist_ok=True)
        for island in ISLANDS:
            save_path = os.path.join(year_dir, f"{safe_name(island)}.png")
            plot_case(island, year, save_path)
