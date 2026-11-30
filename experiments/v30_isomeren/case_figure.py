"""Render the first improved and first worsened confirmation case of arm A."""
import json
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from rdkit import Chem
from rdkit.Chem import Draw

cases = json.loads(Path(sys.argv[1]).read_text())["sets"]["R3EVAL"]["cases"]
for kind in ("win", "loss"):
    case = cases.get("A_" + kind)
    if not case:
        continue
    evidence = case["A_example"]
    fig = plt.figure(figsize=(9, 4.6), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1, 1.55])
    ax = fig.add_subplot(grid[0, :])
    mz = np.array(evidence["spectral_mz"])
    it = np.array(evidence["spectral_intensity"])
    ax.vlines(mz, 0, it / max(it), color="#1e516f", linewidth=1)
    ax.set(xlabel="m/z", ylabel="Relatieve intensiteit", ylim=(0, 1.08))
    for i, (field, title) in enumerate(
        [
            ("truth", "Juiste kandidaat"),
            ("rival", "Kandidaat op de uitgewisselde positie"),
        ]
    ):
        panel = fig.add_subplot(grid[1, i])
        panel.imshow(
            Draw.MolToImage(Chem.MolFromSmiles(evidence[field]), size=(640, 320))
        )
        panel.set_title(title, fontsize=10)
        panel.set_axis_off()
    fig.savefig(Path(sys.argv[2]) / ("v30_" + kind + ".png"), dpi=160)
    plt.close(fig)
