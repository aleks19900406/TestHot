"""Apply model temperature limits to parsed recipe parameters."""

import os
import re
from functools import wraps

from tester.helpers import spec_tables


def model_recipe_temperature_limit(doc):
    parameter_path = os.path.join(doc.root_path, "function_description", doc.type_str)
    target = spec_tables.target_of(parameter_path)
    if target is None:
        raise ValueError(f"No temperature specification target for {parameter_path}")
    model_name = doc.model.name
    sources = {sheet: source for source, sheet in target.sheets.items()}
    if model_name == "PY_60":
        source = "PYRO_60"
    else:
        source = sources.get(model_name)
    if source is None and model_name != "PY_45":
        raise ValueError(f"No temperature specification model for {target.name}/{model_name}")

    spec_path = spec_tables.find_latest_spec(spec_tables.spec_folders(parameter_path))
    if spec_path is None:
        raise FileNotFoundError(f"No UI/SW specification found for {parameter_path}")
    stat = spec_path.stat()
    key = (str(spec_path), stat.st_mtime_ns, stat.st_size, target.name, model_name)
    cached = getattr(doc, "_recipe_temperature_limit", None)
    if cached is not None and cached[0] == key:
        return cached[1]

    if model_name in ("PY_60", "PY_45"):
        limit = 320
    else:
        spec = spec_tables.Spec(spec_path)
        steam = spec.matrix("Steam menu", 3, 3, 5, 6)
        if source in steam.models:
            row = steam.programs[3]
            suffix = " A800" if target.kind == "A800" else " PFII" if target.kind == "BIO24" else ""
            value = steam.value(row, ("Temperature", "MAX" + suffix), source)
        else:
            manual, _, _ = spec.manual()
            if source not in manual.models:
                raise ValueError(f"No temperature specification for {target.name}/{model_name}")
            value = manual.value(manual.programs[1], ("Set temperature", f"MAX {target.kind}"), source)
        limit = spec_tables.to_int(value)
        if limit is None or limit <= 0:
            raise ValueError(f"Invalid recipe temperature limit for {target.name}/{model_name}: {value!r}")

    doc._recipe_temperature_limit = (key, limit)
    print(f"[RECIPE] {target.name}/{model_name} maximum temperature: {limit} C")
    return limit


def install_recipe_temperature_limit(doc_class):
    original = doc_class.dish_parameters
    if getattr(original, "_recipe_temperature_limited", False):
        return

    @wraps(original)
    def dish_parameters(self, *args, **kwargs):
        parameters = original(self, *args, **kwargs)
        if self.model.name == "MW":
            return parameters
        limit = None
        for values in parameters.values():
            temperature = str(values[6])
            if values[5] == "OFF" or not re.fullmatch(r"\d+(?:\.\d+)?", temperature):
                continue
            if limit is None:
                limit = model_recipe_temperature_limit(self)
            if float(temperature) > limit:
                values[6] = str(limit)
        return parameters

    dish_parameters._recipe_temperature_limited = True
    doc_class.dish_parameters = dish_parameters
