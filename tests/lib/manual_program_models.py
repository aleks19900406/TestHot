import re
from functools import lru_cache
from pathlib import Path

from openpyxl import load_workbook
from tester.helpers import spec_tables


MODEL_ALIASES = {
    "BIO21": {"PYRO_60": "PY_60", "PYRO_PIZZA": "MF_PY_PIZZA_60"},
    "BIO24": {
        "PYRO_60": "PY_60",
        "CSTEAM_60": "CST_60",
        "CSTEAM_45": "CST_45",
        "3IN1_45": "T3v1_45",
        "3IN1_60": "T3v1_60",
        "MW_45": "MW",
    },
}


@lru_cache(maxsize=None)
def supported_manual_models(data_root, cavity, model_enum):
    """Read model availability from the latest specification once per process."""
    spec_dir = Path(data_root) / "function_description"
    spec = spec_tables.find_latest_spec([spec_dir])
    if spec is None:
        raise FileNotFoundError(f"No UI_SW Tables workbook found in {spec_dir}")
    workbook = load_workbook(spec, read_only=True, data_only=True)
    try:
        sheet = workbook["Manual Program"]
        rows = list(sheet.iter_rows(min_row=2, max_row=4, values_only=True))
        notes, models, cavities = rows
        if models[1] != "Model" or cavities[1] != "Cavity":
            raise ValueError(f"Unexpected Manual Program model headers in {spec}")
        result = set()
        for note, model, model_cavity in zip(notes[2:], models[2:], cavities[2:]):
            if model is None:
                break
            if note and "not included" in str(note).lower():
                continue
            if model_cavity and cavity in re.findall(r"\bBIO(?:21|24)\b", str(model_cavity).upper()):
                result.add(MODEL_ALIASES[cavity].get(str(model), str(model)))
        if not result:
            raise ValueError(f"No {cavity} models found in Manual Program sheet of {spec}")
        unknown = result.difference(model_enum.__members__)
        if unknown:
            raise ValueError(f"Unknown {cavity} models in {spec}: {', '.join(sorted(unknown))}")
        return frozenset(result)
    finally:
        workbook.close()


def filter_production_models(namespace, supported_models, class_models):
    """Exclude hand-written production test classes for unsupported models."""
    for class_name, model in class_models.items():
        if model not in supported_models:
            del namespace[class_name]
