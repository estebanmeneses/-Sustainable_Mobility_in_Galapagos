SPEED_LIMIT_URBAN = 35.0
SPEED_LIMIT_RURAL = 80.0

FRR_FACTOR = 1
FRR_ASPHALTED = 0.01 * FRR_FACTOR
FRR_GRAVEL = 0.025 * FRR_FACTOR
FRR_MIXED = 0.0175 * FRR_FACTOR

CHARGING_POWERS = {"Fast": 80.0, "Semi-Fast": 22.0, "Home": 7.0, "Heavy-vehicle": 50.0, "Motorcycle": 0.42, "Micromobility": 0.084}  # kW
CHARGING_EFFICIENCY = 0.9

TIME_STEPS = 86400

# Maximum speed per vehicle (km/h)
VEHICLE_MAX_SPEED = {
    "Micromobilidad": 30.0,   # ECOMOVE EKKO 4
}

# Vehicles that use only the urban phase of the cycle
CITY_CYCLE_ONLY = {"Micromobilidad"}

