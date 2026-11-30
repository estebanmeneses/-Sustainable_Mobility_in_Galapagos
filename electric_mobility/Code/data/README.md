# Input data

This folder contains the input file of the model:

| File | Description |
|---|---|
| `full_activity_profile.xlsx` | Activity profile, charging and technical parameters per vehicle and island |

The electric fleet per scenario (Low / Medium / High), island and year is read from the OSeMOSYS results in
`results/osemosys_fleet_results/TotalCapacityAnnual_<scenario>.csv` (see the main [README](../README.md)).

---

## `full_activity_profile.xlsx`

This file defines the daily behaviour of each vehicle type: when and how it moves, when it charges and its physical parameters. The code reads it but **only writes to Q12:Q14** (computed distances); everything else can be edited freely.

---

## File structure

The workbook has **6 sheets**, one per vehicle type:

`SUV` · `Truck` · `PickUp` · `Bus` · `Motorcycle` · `Micromobilidad`

Each sheet contains **3 stacked blocks**, one per island, in this order:
1. San Cristóbal
2. Isabela
3. Santa Cruz

---

## Activity section (trips)

Each row is a trip within the day. The columns are:

| Column | Content | Valid values |
|---|---|---|
| A | Island label | text |
| B | Start time | `HH:MM:SS` |
| C | End time | `HH:MM:SS` |
| D | Route type | `Low` · `Medium` · `Mixed` |
| E | Road quality | `Asphalted` · `Gravel` · `Mixed` |
| F | Elevation file (without `.csv`) | file name in `elevation_data/<Island>/` · `-` if not applicable |
| G | Notes / description | free text (ignored by the code) |

**Route type:**
- `Low` → urban driving cycle (max. speed 35 km/h)
- `Medium` → rural driving cycle (max. speed 80 km/h)
- `Mixed` → splits the trip into 4 segments: Low 25% · Medium 25% · Low 25% · Medium 25%

**Road quality:** rolling resistance coefficient `Asphalted` = 0.01, `Gravel` = 0.025, `Mixed` = 0.0175.

**Elevation file:**
- The name must match a `.csv` file in `elevation_data/<Island>/`
- If it does not exist or is set to `-`, the code assumes zero grade (flat)

---

## Charging section

Each row defines a charging window during the day:

| Column | Content | Valid values |
|---|---|---|
| I | Charging start time | `HH:MM:SS` |
| J | Charging end time | `HH:MM:SS` |
| K | Charger type | see table below |
| L | Notes | free text (ignored) |

**Available charger types** (defined in `config.py`):

| Type | Power |
|---|---|
| `Fast` | 80 kW |
| `Semi-Fast` | 22 kW |
| `Home` | 7 kW |
| `Heavy-vehicle` | 50 kW |
| `Motorcycle` | 0.42 kW |
| `Micromobility` | 0.084 kW |

---

## Vehicle technical parameters

Located on the right side of each sheet. Column O contains the parameter name and column P its value.

| Parameter | Description |
|---|---|
| `Total Mass` | Total vehicle mass [kg] — selects WLTC or WHVC (threshold: 3,500 kg, light-/heavy-duty limit) |
| `Battery Capacity` | Battery capacity [kWh] |
| `Power to Tare Mass Ratio (PMR)` | Rated power to kerb mass ratio [W/kg] — selects the WLTC class (1/2/3) |
| `Drag Coefficient` | Aerodynamic drag coefficient (Cd) |
| `Frontal Area` | Vehicle frontal area [m²] |
| `Motor efficiency` | Powertrain efficiency in traction (0–1) |
| `Generator efficiency` | Efficiency in regeneration (0–1) |
| `Recovery factor` | Fraction of braking energy that is recovered (0–1) |

The expected daily distance per island is entered in P12:P14 (`Expected distance (km)`).

---

## Cells written by the code

| Cell | Content |
|---|---|
| Q12 | Computed daily distance — San Cristóbal [km] |
| Q13 | Computed daily distance — Isabela [km] |
| Q14 | Computed daily distance — Santa Cruz [km] |

> These cells are overwritten every time `main.py` runs. Do not edit them manually.
