import numpy as np
import matplotlib.pyplot as plt
import gpxpy
from scipy.interpolate import interp1d
from scipy.signal import savgol_filter
import pandas as pd


def extract_elevation_profile(gpx_file):
    with open(gpx_file, 'r') as f:
        gpx = gpxpy.parse(f)

    distances = [0.0]
    elevations = []
    prev_point = None

    for track in gpx.tracks:
        for segment in track.segments:
            for point in segment.points:
                elevations.append(point.elevation)

                if prev_point:
                    d = point.distance_3d(prev_point)
                    distances.append(distances[-1] + d)

                prev_point = point

    if len(elevations) < 2 or any(e is None for e in elevations):
        raise ValueError(
            f"'{gpx_file}' has no track with elevation (<trk>/<trkpt> with <ele>). "
            "Export the route as a GPX Track.")
    return np.array(distances), np.array(elevations)


def resample_uniform_distance(distances, elevations, step=50):
    """
    Resamples to a uniform distance step (e.g. every 50 m)
    """
    new_dist = np.arange(0, distances[-1], step)
    if distances[-1] - new_dist[-1] > 1e-6:
        new_dist = np.append(new_dist, distances[-1])
    f = interp1d(distances, elevations, fill_value="extrapolate")
    new_elev = f(new_dist)
    return new_dist, new_elev


def theta_from_gpx(distances, elevations):
    """
    Computes θ(s) with robust filtering
    """
    # Strong smoothing to avoid noise in the derivative
    window = min(11, len(elevations) - 1)
    if window % 2 == 0:
        window -= 1

    elevations_smooth = savgol_filter(elevations, window, 3)

    dx = np.diff(distances)
    dh = np.diff(elevations_smooth)

    dx[dx < 1e-3] = 1e-3

    slope = dh / dx
    theta = np.arctan(slope)

    # Limit to physically plausible values (±10°)
    theta = np.clip(theta, np.radians(-10), np.radians(10))

    theta = np.append(theta, theta[-1])

    return theta, elevations_smooth


def resample_theta_to_time(theta_dist, distances, total_time_s, dt=1.0):
    total_distance = distances[-1]

    time_axis = np.arange(0, total_time_s, dt)
    distance_time = (time_axis / total_time_s) * total_distance

    f_theta = interp1d(distances, theta_dist, fill_value="extrapolate")
    theta_time = f_theta(distance_time)

    return time_axis, theta_time


def plot_profiles(distances, elevations, theta_dist, time_axis, theta_time):
    fig, axs = plt.subplots(3, 1, figsize=(12, 10))

    theta_dist_deg = np.degrees(theta_dist)
    theta_time_deg = np.degrees(theta_time)

    # Elevation
    axs[0].plot(distances / 1000, elevations)
    axs[0].set_title('Elevation Profile')
    axs[0].set_ylabel('Elevation (m)')
    axs[0].set_xlabel('Distance (km)')
    axs[0].grid(True)

    # Theta vs distance
    axs[1].plot(distances / 1000, theta_dist_deg)
    axs[1].set_title('Slope Angle θ (vs Distance)')
    axs[1].set_ylabel('Theta (deg)')
    axs[1].set_xlabel('Distance (km)')
    axs[1].grid(True)

    # Theta vs time
    axs[2].plot(time_axis / 3600, theta_time_deg)
    axs[2].set_title('Slope Angle θ (vs Time)')
    axs[2].set_ylabel('Theta (deg)')
    axs[2].set_xlabel('Time (h)')
    axs[2].grid(True)

    plt.tight_layout()
    plt.show()

def save_theta_profile(time_axis, theta_time, filename="Villamil-Tomas.csv"):
    """
    Saves the time and slope angle data to a CSV file.
    """
    df = pd.DataFrame({
        'time_s': time_axis,
        'theta_rad': theta_time
    })
    df.to_csv(filename, index=False)
    print(f"File saved as: {filename}")

def save_distance_profile(gpx_file, csv_file, step=50):
    """Saves the route profile as a function of distance: distance_m, elevation_m, theta_rad."""
    dist_raw, elev_raw = extract_elevation_profile(gpx_file)
    dist, elev = resample_uniform_distance(dist_raw, elev_raw, step=step)
    theta_dist, elev_smooth = theta_from_gpx(dist, elev)
    pd.DataFrame({
        "distance_m": dist,
        "elevation_m": elev_smooth,
        "theta_rad": theta_dist,
    }).to_csv(csv_file, index=False)
    print(f"{csv_file}: L = {dist[-1] / 1000:.2f} km, "
          f"elevation change = {elev_smooth[-1] - elev_smooth[0]:+.0f} m")


# CSV -> source GPX
ROUTES = {
    "Isabela/Villamil-TomasBerlanga.csv":
        "Isabela/Kasa Mar- Puerto Villamil - Tomas de Berlanga.gpx",
    "Isabela/TomasBerlanga-Villamil.csv":
        "Isabela/Tomas de Berlanga - Kasa Mar- Puerto Villamil.gpx",
    "San_Cristobal/Loberia-PuertoBaquerizo.csv":
        "San_Cristobal/La Loberia- Parroquia El Progresso - Puerto Baquerizo Moreno.gpx",
    "San_Cristobal/PuertoBaquerizo-Loberia.csv":
        "San_Cristobal/Puerto Baquerizo Moreno - La Loberia- Parroquia El Progresso.gpx",
    "San_Cristobal/Progreso-PuertoBaquerizo.csv":
        "San_Cristobal/Lucrecia Maria Bed - Breakfast- El Progreso - InTi Garden- Puerto Baquerizo Moreno.gpx",
    "San_Cristobal/PuertoBaquerizo-Progreso.csv":
        "San_Cristobal/InTi Garden- Puerto Baquerizo Moreno - Lucrecia Maria Bed - Breakfast- El Progreso.gpx",
    "San_Cristobal/PuertoBaquerizo-PuertoChino.csv":
        "San_Cristobal/InTi Garden- Puerto Baquerizo Moreno - Playa Puerto Chino- Parroquia El Progresso.gpx",
    "San_Cristobal/PuertoChino-PuertoBaquerizo.csv":
        "San_Cristobal/Playa Puerto Chino- Parroquia El Progresso - InTi Garden- Puerto Baquerizo Moreno.gpx",
    "Santa_Cruz/Ayora-Bellavista.csv":
        "Santa_Cruz/Black - White- Puerto Ayora - Bellavista.gpx",
    "Santa_Cruz/Bellavista-Ayora.csv":
        "Santa_Cruz/Bellavista - Black - White- Puerto Ayora.gpx",
    "Santa_Cruz/Ayora-Cascajo.csv":
        "Santa_Cruz/Santa Cruz- Puerto Ayora - Columpio Magico- Bellavista.gpx",
    "Santa_Cruz/Cascajo-Ayora.csv":
        "Santa_Cruz/Columpio Magico- Bellavista - Santa Cruz- Puerto Ayora.gpx",
    "Santa_Cruz/Ayora-Itabaca.csv":
        "Santa_Cruz/Puerto Ayora - Capitania- Parroquia Santa Rosa.gpx",
    "Santa_Cruz/Itabaca-Ayora.csv":
        "Santa_Cruz/Capitania- Parroquia Santa Rosa - Puerto Ayora.gpx",
}


if __name__ == "__main__":
    import os
    for csv_rel, gpx_rel in ROUTES.items():
        save_distance_profile(os.path.join("elevation_data", gpx_rel),
                              os.path.join("elevation_data", csv_rel))