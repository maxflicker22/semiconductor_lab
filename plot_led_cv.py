"""Plot LED C–V data using the fitted impedance phase."""

import argparse
import csv
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
ELEMENTARY_CHARGE = 1.602176634e-19  # C
VACUUM_PERMITTIVITY = 8.8541878188e-12  # F/m
# Static GaP value used for both LEDs as an assumption until the materials are known.
# https://www.ioffe.ru/SVA/NSM/Semicond/GaP/basic.html
RELATIVE_PERMITTIVITY = 11.1
JUNCTION_AREA_M2 = (370e-6)**2  # Assume a square junction with a 370 µm side.
# Shared impedance-fit coefficients embedded in the six acquisition scripts.
IMPEDANCE_FIT = (54.42976525907025, -108815.33315637018, 59351324.828417376)
PHASE_FIT_DEG = (6.31139424698016e-07, 0.006292706156340964, -87.39258432282763)
FIT_BIAS_MIN_V = -5.0
FIT_BIAS_MAX_V = -2.0
# The CSV files contain only V and C. Pair the timestamped files with the
# acquisition scripts explicitly, using f = cycles * 5 / (12 * timebase).
RUNS = {
    "Red": [
        ("LED-CV - 891550ce", "144430", 2500 / 3),  # C_Voltage.py
        ("RedLED-CV - 84c95438", "144918", 5000 / 3),  # 6_C_Voltage.py
        ("RedLED-CV - 84c95438", "145211", 10000 / 3),  # C_Voltage.py
    ],
    "Yellow": [
        ("YellowLED-CV - b6c6d73b", "145411", 2500 / 3),  # 9_C_Voltage.py
        ("YellowLED-CV - b6c6d73b", "145600", 5000 / 3),  # 5_C_Voltage.py
        ("YellowLED-CV - b6c6d73b", "145734", 10000 / 3),  # C_Voltage.py
    ],
}


def load_cv(path):
    data = np.loadtxt(path, delimiter=";", skiprows=1, ndmin=2)
    voltage, capacitance = data[data[:, 0].argsort()].T
    if (
        not np.isfinite(data).all()
        or np.any(capacitance <= 0)
        or np.any(np.diff(voltage) <= 0)
    ):
        raise ValueError(f"{path.name}: C must be positive, V must be unique, and both must be finite.")
    return voltage, capacitance


def plot_color(plt, led_color, runs):
    cv_fig, cv_axis = plt.subplots(figsize=(9, 5.3), layout="constrained")
    capacitance_fig, capacitance_axis = plt.subplots(figsize=(9, 5.3), layout="constrained")
    doping_fig, doping_axis = plt.subplots(figsize=(9, 5.3), layout="constrained")
    epsilon = VACUUM_PERMITTIVITY * RELATIVE_PERMITTIVITY
    doping_rows = []
    colors = ["#0072B2", "#D55E00", "#009E73"]

    for (folder, timestamp, frequency), color in zip(runs, colors, strict=True):
        path = ROOT / folder / f"cv_LED_2026_11_27_{timestamp}.csv"
        voltage, saved_capacitance = load_cv(path)
        # The acquisition used Z_corrected = A(f) * Z_raw, so C_raw = A(f) * C_saved.
        amplitude_factor = IMPEDANCE_FIT[-1] / np.polyval(IMPEDANCE_FIT, frequency)
        # Use the fitted LED phase as a proxy at every bias for this comparison.
        phase_deg = np.polyval(PHASE_FIT_DEG, frequency)
        capacitance = saved_capacitance * amplitude_factor / -np.sin(np.deg2rad(phase_deg))
        window = (voltage >= FIT_BIAS_MIN_V) & (voltage <= FIT_BIAS_MAX_V)
        fit_voltage = voltage[window]
        label = f"{frequency / 1000:.3f} kHz"
        capacitance_axis.plot(voltage, capacitance * 1e12, "o-", ms=3, color=color, label=label)

        full_inverse_c_squared = capacitance ** -2
        inverse_c_squared = full_inverse_c_squared[window]
        slope, intercept = np.polyfit(fit_voltage, inverse_c_squared, deg=1)
        fitted_values = slope * fit_voltage + intercept
        cv_axis.plot(voltage, full_inverse_c_squared, "o--", ms=4, color=color, label=label)
        cv_axis.plot(fit_voltage, fitted_values, "-", color=color, label=f"{label} linear fit")
        r_squared = 1 - np.sum((inverse_c_squared - fitted_values)**2) / np.sum(
            (inverse_c_squared - inverse_c_squared.mean())**2
        )
        density_area_squared = -2 / (ELEMENTARY_CHARGE * epsilon * slope) if slope < 0 else np.nan
        density_cm3 = density_area_squared / JUNCTION_AREA_M2**2 / 1e6
        doping_axis.plot(fit_voltage[[0, -1]], [density_cm3, density_cm3], color=color, label=label)
        doping_rows.append((frequency, phase_deg, fit_voltage[0], fit_voltage[-1],
                            len(fit_voltage), slope, r_squared, density_area_squared,
                            JUNCTION_AREA_M2, density_cm3))

    title = f"{led_color} LED"
    cv_axis.set(title=title, xlabel=r"$V$ (V)", ylabel=r"$1/C_s^2$ (F$^{-2}$)",
                yscale="log")
    cv_axis.grid(alpha=0.25)
    cv_axis.legend(title="Frequency")

    capacitance_axis.set(title=title,
                         xlabel=r"$V$ (V)", ylabel=r"$C_s$ (pF)")
    capacitance_axis.grid(alpha=0.25)
    capacitance_axis.legend(title="Frequency")

    doping_axis.set(title=title, xlabel=r"Applied DC bias $\Delta V$ (V)",
                    ylabel=r"Apparent doping concentration $N_B$ (cm$^{-3}$)",
                    xlim=(FIT_BIAS_MIN_V, FIT_BIAS_MAX_V), yscale="log")
    doping_axis.grid(alpha=0.25)
    doping_axis.legend(title="Frequency")

    for name, figure in (("cv", cv_fig), ("capacitance", capacitance_fig), ("doping", doping_fig)):
        output = ROOT / f"led_{name}_{led_color.lower()}.svg"
        figure.savefig(output)
        print(output)

    output = ROOT / f"led_doping_{led_color.lower()}.csv"
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["frequency_Hz", "fitted_phase_deg", "fit_min_bias_V", "fit_max_bias_V",
                         "fit_points", "slope_F-2_V-1", "R_squared", "N_times_A_squared_m",
                         "junction_area_m2", "N_cm-3"])
        writer.writerows(doping_rows)
    print(output)
    return cv_fig, capacitance_fig, doping_fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true", help="Also display the plots")
    args = parser.parse_args()

    import matplotlib

    if not args.show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for led_color, runs in RUNS.items():
        figures = plot_color(plt, led_color, runs)
        if not args.show:
            for figure in figures:
                plt.close(figure)
    if args.show:
        plt.show()


if __name__ == "__main__":
    main()
