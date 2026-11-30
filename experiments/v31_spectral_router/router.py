"""V31 score routing using observed library evidence."""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
import lightgbm as lgb


def alpha_from_similarity(similarity):
    value = float(similarity)
    if not np.isfinite(value):
        return 1.0
    return float(np.clip((0.7 - value) / 0.4, 0.0, 1.0))


@lru_cache(maxsize=1)
def original_models(root):
    root = Path(root)
    locations = {
        "P": ("prod", "Rplusfp"),
        "B": ("h2e", "E_bal"),
        "S": ("h2e", "E_spec"),
        "R4b": ("r4", "R4_extratrees_bal"),
        "R4s": ("r4", "R4_extratrees_spec"),
    }
    result = {}
    for name, (sub, folder) in locations.items():
        path = next(
            p.parent
            for p in (root / sub).rglob("features.json")
            if p.parent.name == folder
        )
        result[name] = (
            json.loads((path / "features.json").read_text()),
            [
                lgb.Booster(model_file=str(p))
                for p in sorted(path.glob("classmixed_ranker_seed*.txt"))
            ],
        )
        if len(result[name][1]) != 3:
            raise ValueError("Expected three original rankers for " + name)
    return result


def original_score(panel, root, pop):
    weights = {"P": 0.25, "B": 0.10, "S": 0.15, "R4b": 0.0, "R4s": 0.25}
    score = 0.15 * np.asarray(pop, dtype=float)
    for name, (features, models) in original_models(root).items():
        matrix = np.stack([panel[c] for c in features], 1).astype(np.float32)
        values = np.mean([m.predict(matrix) for m in models], axis=0)
        score = score + weights[name] * (values - values.mean()) / (values.std() + 1e-9)
    return score
