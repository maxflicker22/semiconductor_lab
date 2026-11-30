"""Check frequency dependence of the measured impedance magnitude."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent


def main():
    figure, axes = plt.subplots(2, 1, figsize=(10, 9), layout="constrained")
    for axis, folder, title, normalized in (
        (axes[0], "Impedance-LED - 2ce1e731", "LED sweeps", False),
        (axes[1], "Impedance-C - 64237db2", "Reference-capacitor sweeps", True),
    ):
        for path in sorted((ROOT / folder).glob("*.csv")):
            frequency, magnitude = np.loadtxt(
                path, delimiter=";", skiprows=1, usecols=(0, 1), ndmin=2
            ).T
            order = frequency.argsort()
            frequency = frequency[order]
            product = 2 * np.pi * frequency * magnitude[order]
            median = np.median(product)
            relative = 100 * (product / median - 1)
            axis.plot(frequency, relative if normalized else product, ".-", ms=4,
                      label=path.stem.rsplit("_", 1)[-1])
            print(f"{path.name}: {frequency[0]:.1f}-{frequency[-1]:.1f} Hz, "
                  f"equivalent C = {1e12 / median:.3g} pF, "
                  f"peak-to-peak / median = {np.ptp(relative):.2f}%, "
                  f"last vs first = {100 * (product[-1] / product[0] - 1):+.2f}%")
        axis.set(title=title, xlabel="Frequency (Hz)")
        axis.grid(alpha=0.25)
        axis.legend(title="Sweep time (HHMMSS)", ncols=4, fontsize=8)
    axes[0].set_ylabel(r"$2\pi f|Z|$ (F$^{-1}$)")
    axes[1].set_ylabel("Deviation from sweep median (%)")
    axes[1].axhline(0, color="black", lw=0.8, alpha=0.5)
    output = ROOT / "impedance_magnitude_check.pdf"
    figure.savefig(output)
    print(output)


if __name__ == "__main__":
    main()
