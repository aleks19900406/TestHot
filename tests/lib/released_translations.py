"""Refresh released translation workbooks and select the newest local versions."""

import os
import re
import shutil
import tempfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile

import xlrd
from openpyxl import load_workbook
from tester._common.console import show
from tester.helpers import spec_tables


_RELEASE = re.compile(
    r"^(?P<date>\d{8})_(?P<group>AutoPrograms_BIO21|AutoPrograms_BIO24|"
    r"UI_A800|UI_HG800_FII)_Strings_V(?P<version>\d+)\.(?:xlsx|xlsm)$",
    re.IGNORECASE,
)
_GROUPS = ("AutoPrograms_BIO21", "AutoPrograms_BIO24", "UI_A800", "UI_HG800_FII")
_RECIPE_RELEASE = re.compile(
    r"^(?P<date>\d{8})_V(?P<version>\d+)_Recipes_BIO24(?P<editable>_editable)?\.xlsx$",
    re.IGNORECASE,
)


def _newest_files(directory):
    newest = {}
    for path in directory.iterdir():
        match = _RELEASE.fullmatch(path.name)
        if not match or not path.is_file():
            continue
        group = match.group("group").casefold()
        version = (int(match.group("version")), int(match.group("date")))
        if group not in newest or version > newest[group][0]:
            newest[group] = (version, path)
    return newest


def _onedrive_dir(*parts):
    roots = [os.environ.get("OneDriveCommercial"), os.environ.get("OneDrive"),
             str(Path.home() / "OneDrive - Hisense")]
    for root in roots:
        if root:
            path = Path(root).joinpath("RD", *parts)
            if path.is_dir():
                return path
    return None


def _onedrive_released_dir(*parts):
    return _onedrive_dir(*parts, "Released")


def _released_dir():
    return _onedrive_released_dir("Strings")


def _copy_release(source_file, destination, validator=None):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination, prefix=".release_", suffix=".tmp",
                                         delete=False) as handle:
            temporary = Path(handle.name)
        shutil.copy2(source_file, temporary)
        if validator is not None:
            validator(temporary)
        os.rename(temporary, destination / source_file.name)
    except FileExistsError:
        if not (destination / source_file.name).is_file():
            raise
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _spec_version(path):
    match = spec_tables.SPEC_RE.fullmatch(path.name)
    return tuple(int(part) for part in match.group(1).split("."))


def _validate_specification(path):
    with ZipFile(path) as archive:
        corrupt = archive.testzip()
        if corrupt:
            raise ValueError(f"Corrupt workbook member: {corrupt}")
    with open(path, "rb") as stream:
        book = load_workbook(stream, read_only=True, data_only=True)
        try:
            required = {"Manual Program", "Settings", "Startup Setting", "Menu structure",
                        "Steam menu", "Microwave menu", "Extra programs", "Cleaning"}
            missing = required.difference(book.sheetnames)
            if missing:
                raise ValueError(f"Missing sheets: {', '.join(sorted(missing))}")
            sheet = book["Manual Program"]
            if sheet.cell(3, 2).value != "Model" or sheet.cell(4, 2).value != "Cavity":
                raise ValueError("Unexpected Manual Program model headers")
        finally:
            book.close()


@lru_cache(maxsize=None)
def sync_specification(data_root):
    """Copy only a higher-version UI/SW specification, preserving local workbooks."""
    source = _onedrive_dir("SW Tables", "Work version")
    if source is None:
        show("[UI_SW] Work version folder unavailable; using local specification.")
        return
    destination = Path(data_root) / "function_description"
    try:
        released = spec_tables.find_latest_spec([source])
        local = spec_tables.find_latest_spec([destination])
        if released is None:
            show(f"[UI_SW] No specification found in {source}; using local specification.")
            return
        if local is not None and _spec_version(local) >= _spec_version(released):
            return
        _copy_release(released, destination, _validate_specification)
    except (OSError, ValueError, KeyError, BadZipFile, ParseError) as error:
        show(f"[UI_SW] Cannot update specification from {source}: {error}; using local specification.")


@lru_cache(maxsize=None)
def sync_released_strings(data_root):
    """Try once per process and data root; keep existing local files on failure."""
    source = _released_dir()
    if source is None:
        show("[STRINGS] Released folder unavailable; using local translations.")
        return
    try:
        released = _newest_files(source)
    except OSError as error:
        show(f"[STRINGS] Cannot read {source}: {error}; using local translations.")
        return
    missing = [group for group in _GROUPS if group.casefold() not in released]
    if missing:
        show(f"[STRINGS] Missing released workbooks: {', '.join(missing)}; using local versions.")
    base = Path(data_root).resolve().parent
    for platform in ("bio24", "bio21Prem"):
        destination = base / platform / "translations"
        try:
            local = _newest_files(destination)
        except OSError as error:
            show(f"[STRINGS] Cannot read {destination}: {error}")
            continue
        for group, (version, source_file) in released.items():
            if group in local and local[group][0] >= version:
                continue
            try:
                _copy_release(source_file, destination)
            except OSError as error:
                show(f"[STRINGS] Cannot copy {source_file.name} to {destination}: {error}")


def install_released_translations(doc_class, platform):
    if getattr(doc_class._translation_table_file_path, "_released_strings", False):
        return

    def _translation_table_file_path(doc):
        sync_released_strings(str(Path(doc.root_path).resolve()))
        directory = Path(doc.root_path) / "translations"
        newest = _newest_files(directory)
        ui_group = "ui_a800" if platform == "BIO24" and doc.type_str == "A800" else "ui_hg800_fii"
        auto_group = f"autoprograms_{platform}".casefold()
        missing = [group for group in (ui_group, auto_group) if group not in newest]
        if missing:
            raise FileNotFoundError(f"Missing translation workbooks in {directory}: {', '.join(missing)}")
        return doc.translation_two_excel_file(
            str(newest[ui_group][1]), str(newest[auto_group][1]), "merged.xlsx"
        )

    _translation_table_file_path._released_strings = True
    doc_class._translation_table_file_path = _translation_table_file_path


def _recipe_files(directory):
    files = []
    for path in directory.iterdir():
        match = _RECIPE_RELEASE.fullmatch(path.name)
        if match and path.is_file():
            try:
                date = datetime.strptime(match.group("date"), "%d%m%Y").date()
            except ValueError as error:
                raise ValueError(f"Invalid recipe release date in {path.name}") from error
            version = (int(match.group("version")), date)
            files.append((version, bool(match.group("editable")), path))
    return sorted(files, key=lambda item: (item[0], item[1], item[2].name), reverse=True)


@lru_cache(maxsize=None)
def sync_released_recipes(data_root):
    """Copy a newer Bio24 recipe release without changing the editable workbook."""
    source = _onedrive_released_dir("AutoPrograms", "BIO24")
    if source is None:
        show("[RECIPES] Released folder unavailable; using local recipes.")
        return
    destination = Path(data_root) / "recipes"
    try:
        released = _recipe_files(source)
        local = _recipe_files(destination)
        if not released:
            show(f"[RECIPES] No Bio24 recipe workbook found in {source}; using local recipes.")
            return
        if local and local[0][0] >= released[0][0]:
            return
        _copy_release(released[0][2], destination, _validate_bio24_recipes)
    except (OSError, ValueError, BadZipFile) as error:
        show(f"[RECIPES] Cannot update recipes from {source}: {error}; using local recipes.")


def _read_recipe_sheet_names(path):
    with open(path, "rb") as stream:
        book = load_workbook(stream, read_only=True, data_only=True)
        try:
            return tuple(book.sheetnames)
        finally:
            book.close()


def _validate_bio24_recipes(path):
    sheets = _read_recipe_sheet_names(path)
    if not sheets or sheets[0] != "Dishes" or "Intenziteta" not in sheets:
        raise ValueError("Bio24 recipe workbook must contain Dishes and Intenziteta")


@lru_cache(maxsize=None)
def _recipe_sheet_names(path, modified_ns, size):
    return _read_recipe_sheet_names(path)


def _recipe_sheet_tag(doc):
    if doc.brand_str == "ORAITO" and doc.model_str == "M08":
        return "M38_ORAITO"
    if doc.model.name in ("T3v1_45", "T3v1_60"):
        return f"{doc.model_str}_3v1_{doc.model.name[-2:]}"
    return f"{doc.model_str}_{doc.model.name.replace('_', '')}"


def install_released_recipes(doc_class):
    if getattr(doc_class._recipe_file_path, "_released_recipes", False):
        return

    def _recipe_file_path(doc):
        sync_released_recipes(str(Path(doc.root_path).resolve()))
        directory = Path(doc.root_path) / "recipes"
        candidates = _recipe_files(directory)
        tag = _recipe_sheet_tag(doc)
        for _, _, path in candidates:
            try:
                stat = path.stat()
                sheets = _recipe_sheet_names(str(path), stat.st_mtime_ns, stat.st_size)
                compatible = (sheets and sheets[0] == "Dishes" and "Intenziteta" in sheets
                              and any(tag in name.split("-") for name in sheets))
            except (OSError, xlrd.XLRDError, BadZipFile) as error:
                show(f"[RECIPES] Cannot read {path.name}: {error}")
                continue
            if compatible:
                if path != candidates[0][2]:
                    show(f"[RECIPES] Newest workbook does not support {tag}; using {path.name}.")
                return str(path)
        raise FileNotFoundError(f"No compatible Bio24 recipe workbook for {tag} in {directory}")

    _recipe_file_path._released_recipes = True
    doc_class._recipe_file_path = _recipe_file_path


_BIO21_RECIPE = re.compile(r"^(?P<date>\d{8})_V(?P<version>\d+)_.+\.(?:xlsx|xlsm)$", re.IGNORECASE)
_BIO21_ORAITO_MODELS = {"32": "02", "34": "04", "35": "05"}


def _bio21_recipe_files(directory):
    files = []
    for path in directory.iterdir():
        match = _BIO21_RECIPE.fullmatch(path.name)
        models = re.findall(r"(?<![A-Z0-9])M(\d{2})(?!\d)", path.stem.upper())
        if not match or not models or not path.is_file():
            continue
        text = match.group("date")
        date = None
        for date_format in ("%Y%m%d", "%d%m%Y"):
            try:
                date = datetime.strptime(text, date_format).date()
                break
            except ValueError:
                continue
        if date is None:
            raise ValueError(f"Invalid recipe release date in {path.name}")
        oraito = "ORAITO" in path.stem.upper()
        keys = {(f"M{_BIO21_ORAITO_MODELS.get(model, model) if oraito else model}", oraito)
                for model in models}
        files.append(((date, int(match.group("version"))), keys, path))
    return sorted(files, key=lambda item: (item[0], item[2].name), reverse=True)


def _validate_bio21_recipes(path):
    sheets = _read_recipe_sheet_names(path)
    if (not sheets or sheets[0] != "Dishes" or "Intenziteta" not in sheets
            or not any("Hierarhija" in name.split("-") for name in sheets)):
        raise ValueError("Bio21 recipe workbook must contain Dishes, Intenziteta and Hierarhija")


@lru_cache(maxsize=None)
def sync_released_bio21_recipes(data_root):
    source = _onedrive_released_dir("AutoPrograms", "BIO21")
    if source is None:
        show("[RECIPES] Bio21 Released folder unavailable; using local recipes.")
        return
    destination = Path(data_root) / "recipes"
    try:
        released = _bio21_recipe_files(source)
        local = _bio21_recipe_files(destination)
    except (OSError, ValueError) as error:
        show(f"[RECIPES] Cannot list Bio21 recipes: {error}; using local recipes.")
        return
    if not released:
        show(f"[RECIPES] No Bio21 recipe workbooks found in {source}; using local recipes.")
        return
    newest_local = {}
    for version, keys, _ in local:
        for key in keys:
            newest_local.setdefault(key, version)
    newest_release = {}
    for version, keys, path in released:
        for key in keys:
            newest_release.setdefault(key, (version, path))
    selected = {path for key, (version, path) in newest_release.items()
                if key not in newest_local or version > newest_local[key]}
    for path in sorted(selected):
        try:
            _copy_release(path, destination, _validate_bio21_recipes)
        except (OSError, ValueError, BadZipFile) as error:
            show(f"[RECIPES] Cannot copy {path.name}: {error}; keeping local recipes.")


def install_released_bio21_recipes(doc_class):
    if getattr(doc_class._recipe_file_path, "_released_bio21_recipes", False):
        return

    def _recipe_file_path(doc):
        sync_released_bio21_recipes(str(Path(doc.root_path).resolve()))
        directory = Path(doc.root_path) / "recipes"
        files = _bio21_recipe_files(directory)
        key = (doc.model_str, doc.brand_str == "ORAITO")
        candidates = [item for item in files if key in item[1]]
        if not candidates and key[1]:
            candidates = [item for item in files if (doc.model_str, False) in item[1]]
        for _, _, path in candidates:
            try:
                stat = path.stat()
                sheets = _recipe_sheet_names(str(path), stat.st_mtime_ns, stat.st_size)
                compatible = (sheets and sheets[0] == "Dishes" and "Intenziteta" in sheets
                              and any("Hierarhija" in name.split("-") for name in sheets))
            except (OSError, xlrd.XLRDError, BadZipFile) as error:
                show(f"[RECIPES] Cannot read {path.name}: {error}")
                continue
            if compatible:
                if path != candidates[0][2]:
                    show(f"[RECIPES] Newest workbook for {doc.model_str} is incompatible; using {path.name}.")
                return str(path)
        raise FileNotFoundError(f"No compatible Bio21 recipe workbook for {doc.model_str} in {directory}")

    _recipe_file_path._released_bio21_recipes = True
    doc_class._recipe_file_path = _recipe_file_path
