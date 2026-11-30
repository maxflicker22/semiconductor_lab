"""Render the measured LED impedance sweeps as SVG figures."""

from pathlib import Path

import matplotlib
import numpy as np
from plot_led_cv import PHASE_FIT_DEG

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
SWEEP_FOLDER = ROOT / "Impedance-LED - 2ce1e731"


def main():
    for path in sorted(SWEEP_FOLDER.glob("Impedance LED*.csv")):
        frequency, magnitude, phase = np.loadtxt(path, delimiter=";", skiprows=1).T
        order = frequency.argsort()
        sweep = path.stem.rsplit("_", 1)[-1]
        fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True, layout="constrained")
        fig.suptitle("LED impedance sweep", fontsize=15, fontweight="bold")
        for axis, values, label, color in (
            (axes[0], magnitude / 1e6, r"Impedance magnitude $|Z|$ (M$\Omega$)", "#0072B2"),
            (axes[1], phase, r"Impedance phase $\phi$ (°)", "#D55E00"),
        ):
            axis.plot(frequency[order], values[order], "o-", color=color, ms=3.5, lw=1.5)
            axis.set_ylabel(label)
            axis.grid(color="#dce3eb", linewidth=0.7)
            axis.spines[["right", "top"]].set_visible(False)
            axis.set_axisbelow(True)
        fit_frequency = np.linspace(frequency.min(), frequency.max(), 200)
        if sweep == "143629":
            # This sweep's quadratic fit reproduces the C-V acquisition coefficients.
            phase_trend = np.polyval(PHASE_FIT_DEG, fit_frequency)
        else:
            phase_trend = np.polynomial.Polynomial.fit(frequency, phase, deg=2)(fit_frequency)
        axes[1].plot(fit_frequency, phase_trend, "--",
                     color="#263746", lw=1.5, label="Quadratic phase fit")
        axes[1].legend()
        axes[1].set_xlabel("Frequency (Hz)")
        output = SWEEP_FOLDER / f"led_impedance_{sweep}.svg"
        fig.savefig(output)
        plt.close(fig)
        print(output)


if __name__ == "__main__":
    main()
