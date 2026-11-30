"""Plot a capacitor with a series resistance: Z(f) = Rs - j/(2*pi*f*C)."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


CAPACITANCE_F = 16e-12
SERIES_RESISTANCES_OHM = (0, 1.3e6, 2e6, 3.8e6)


def series_impedance(frequency_hz, resistance_ohm, capacitance_f):
    """Return the complex impedance of a resistor and capacitor in series."""
    return resistance_ohm - 1j / (2 * np.pi * frequency_hz * capacitance_f)


def main():
    frequency_hz = np.linspace(125, 5000, 600)
    figure, (magnitude_axis, product_axis) = plt.subplots(
        2, 1, figsize=(8, 7), sharex=True, layout="constrained"
    )
    figure.suptitle(
        rf"Series RC impedance at $C={CAPACITANCE_F * 1e12:g}$ pF"
        "\n" r"$Z(f)=R_s-\mathrm{j}/(2\pi f C)$"
    )
    for resistance in SERIES_RESISTANCES_OHM:
        magnitude = np.abs(series_impedance(frequency_hz, resistance, CAPACITANCE_F))
        label = rf"$R_s={resistance / 1e6:g}$ M$\Omega$"
        magnitude_axis.plot(frequency_hz, magnitude / 1e6, label=label)
        product_axis.plot(frequency_hz, 2 * np.pi * frequency_hz * magnitude / 1e9)

    magnitude_axis.set(ylabel=r"$|Z|$ (M$\Omega$)", yscale="log")
    magnitude_axis.legend()
    product_axis.set(xlabel="Frequency (Hz)", ylabel=r"$2\pi f|Z|$ ($10^9$ F$^{-1}$)")
    for axis in (magnitude_axis, product_axis):
        axis.grid(alpha=0.25)
    output = Path(__file__).with_name("series_rc_impedance.pdf")
    figure.savefig(output)
    plt.close(figure)
    print(output)


if __name__ == "__main__":
    main()
