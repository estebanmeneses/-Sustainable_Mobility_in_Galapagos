import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import shutil

# ============================================================
#  CONFIGURATION — edit here
# ============================================================
# Figures in the order they appear in the paper (path without extension).
PAPER_FIGURES = [
    "results/overview/Santa_Cruz/Bus_operational_overview",
    "results/state_of_charge/Santa_Cruz/Truck",
    "results/fleet_power/2050/Galapagos",
    "results/fleet_power/2050/high/Galapagos_por_vehiculo_2050",
    "results/fleet_power/franjas/Santa_Cruz_2050",
]
OUTPUT_DIR = os.path.join("results", "paper")
EXTENSIONS = [".pdf", ".png"]
# ============================================================


def run() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for number, source in enumerate(PAPER_FIGURES, start=1):
        for ext in EXTENSIONS:
            target = os.path.join(OUTPUT_DIR, f"Figure_{number}{ext}")
            if not os.path.exists(source + ext):
                print(f"Missing: {source + ext}")
                continue
            shutil.copyfile(source + ext, target)
        print(f"Figure_{number}: {source}")


if __name__ == "__main__":
    run()
