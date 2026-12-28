#!/usr/bin/env python3
"""Compare hemt_p with the transistor that yamashita2018driver tested, and make a second card.

The paper has output and transfer curves of the tested transistor (Fig. 8). They are not a circuit
result. This script changes four values of hemt_p until it follows these curves, and writes
gate_driver/tested_transistor.json. The kit keeps its card. Run it in the tool container.
"""

import argparse
import csv
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
CARD = HERE / "gate_driver" / "card_test_f" / "ngspice" / "hemt_p.lib"  # As it was in test F
WIDTH, LGD = 150, 6  # mm and um
START = {"vto": 3.452, "vx0": 63360.0, "mu0": 0.1041, "series": 1e-3}


def currents(osdi, values, vds, vgs):
    """Return the drain current in A. series is a resistance outside the transistor, in ohm."""
    text = CARD.read_text(encoding="utf-8")
    for name, value in values.items():
        if name != "series":
            # mu0 also sets the mobility of the access regions, mu0rs and mu0rd.
            text = re.sub(rf"\b({name}(?:rs|rd)?)={START[name]:g}\b", rf"\1={value:.6g}", text)
    found = np.zeros(len(vds))
    with tempfile.TemporaryDirectory() as folder:
        for vd in np.unique(vds):
            deck = ["* transistor", text, "Vg g 0 0", f"Vd e 0 {vd}", f"Rs e d {values['series']}"]
            deck += [f"X1 d g 0 0 hemt_p w={WIDTH}m nf=1000 lgd={LGD}u"]
            deck += [".options temp=25 gmin=1e-10", ".control", f"pre_osdi {osdi}"]
            deck += ["set wr_singlescale", "dc Vg 2.5 5.5 0.05", "wrdata out.txt i(Vd)"]
            Path(folder, "deck.cir").write_text("\n".join([*deck, ".endc", ".end", ""]))
            subprocess.run(["ngspice", "-b", "deck.cir"], cwd=folder, capture_output=True)
            table = np.loadtxt(Path(folder, "out.txt"))
            found[vds == vd] = np.interp(vgs[vds == vd], table[:, 0], -table[:, 1])
    return found


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("build", type=Path, help="directory with mvsg.osdi")
    args = parser.parse_args()
    osdi = args.build.resolve() / "mvsg.osdi"
    with open(HERE / "gate_driver" / "tested_transistor.csv", encoding="utf-8") as file:
        rows = np.array([[float(x) for x in row.values()] for row in csv.DictReader(file)])
    vds, vgs, published = rows.T

    def values(u):
        return {name: START[name] * float(np.exp(x)) for name, x in zip(START, u, strict=True)}

    def error(u):
        # Weigh the difference with the current, but not more than at 3 A.
        return (currents(osdi, values(u), vds, vgs) - published) / np.maximum(published, 3)

    best = least_squares(error, [-0.2, -0.3, -0.3, 3], bounds=([-1, -2, -2, -3], [0.2, 2, 2, 5]),
                         diff_step=1e-2, max_nfev=30)  # fmt: skip
    card = currents(osdi, START, vds, vgs)
    fitted = currents(osdi, values(best.x), vds, vgs)
    print(" VDS   VGS  published  hemt_p  second card (A)")
    for row in zip(vds, vgs, published, card, fitted, strict=True):
        print("{:4.1f}  {:4.1f}  {:9.1f}  {:6.1f}  {:6.1f}".format(*row))
    result = {name: float(f"{value:.4g}") for name, value in values(best.x).items()}
    result["rms_percent"] = round(100 * float(np.sqrt(np.mean(best.fun**2))), 1)
    text = json.dumps(result, indent=2) + "\n"
    (HERE / "gate_driver" / "tested_transistor.json").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
