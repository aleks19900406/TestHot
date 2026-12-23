"""Adjust model-specific menu items in the tree the tester builds from the UI/SW specification.

The tester builds the menu tree from UI_SW Tables, which for bio21Prem G800 has no 'Air Fry' main menu while the real
device has one. `add_standby_node` puts such a node into the generated xml (a copy next to it), nothing is
written to the data folder.
"""
import os
import xml.etree.ElementTree as ET
from functools import wraps

_NEXT_EVENT = {"key": "next", "group": "encoder", "instance": "0", "method": "rotate", "args": "1", "action": "next"}


def _profile_events(profile_key, model, node_path):
    """Events of the node from the templates of the tester (spec_menu_events.json), None when there are none."""
    try:
        from tester.helpers import spec_menu_tree

        return spec_menu_tree.load_profiles()[profile_key]["models"][model]["nodes"][node_path]
    except (ImportError, KeyError, TypeError):
        return None


def add_standby_node(xml_path, node_name, after, profile_key, remove_extra_node=None):
    """Copy the tree with the requested Standby node and optional removal from Extra."""
    builder = ET.TreeBuilder(insert_comments=True)
    tree = ET.parse(xml_path, parser=ET.XMLParser(target=builder))
    changed = False
    for model_tree in tree.getroot().iter("tree"):
        standby = next((n for n in model_tree.iter("node") if n.get("name") == "Standby"), None)
        if standby is None:
            continue
        if not any(n.get("name") == node_name for n in standby.findall("node")):
            children = list(standby)
            position = len(children)
            for index, child in enumerate(children):
                if child.tag == "node" and child.get("name") == after:
                    position = index + 1
                    break
            node = ET.Element("node", {"name": node_name, "view": "auto_menu"})
            model = str(model_tree.get("model", "")).split("-")[0]
            events = _profile_events(profile_key, model, f"Standby/{node_name}") or [_NEXT_EVENT]
            for event in events:
                ET.SubElement(node, "event", {key: str(value) for key, value in event.items()})
            standby.insert(position, node)
            changed = True
        if remove_extra_node:
            for extra in standby.findall("node"):
                if extra.get("name") == "strMainExtra":
                    for child in extra.findall("node"):
                        if child.get("name") == remove_extra_node:
                            extra.remove(child)
                            changed = True
    if not changed:
        return xml_path
    stem, extension = os.path.splitext(xml_path)
    patched_path = f"{stem}_{node_name}{extension}"
    tree.write(patched_path, encoding="utf-8", xml_declaration=False)
    return patched_path


def install_standby_node(doc_class, type_name, node_name, after, profile_key, remove_extra_node=None):
    """Make `doc_class` (e.g. Bio21Prem) load the menu tree of `type_name` with the extra Standby node."""
    original = doc_class._menu_tree_file_path
    installed = getattr(original, "_installed", frozenset())
    if (type_name, node_name) in installed:
        return

    def _menu_tree_file_path(self):
        path = original(self)
        if self.type_str != type_name:
            return path
        return add_standby_node(path, node_name, after, profile_key, remove_extra_node)

    _menu_tree_file_path._installed = installed | {(type_name, node_name)}
    doc_class._menu_tree_file_path = _menu_tree_file_path


def install_setting_exclusion(doc_class, node_name):
    """Remove a settings node from the tree of every type and model (the specification has no such setting)."""
    original = doc_class._parse_menu_tree
    if node_name in getattr(original, "_all_setting_exclusions", frozenset()):
        return

    @wraps(original)
    def _parse_menu_tree(doc):
        root = original(doc)
        settings = root["Standby", 0]["strMainSettings", 0]
        settings.children[:] = [child for child in settings.children if child.name != node_name]
        return root

    _parse_menu_tree._all_setting_exclusions = getattr(original, "_all_setting_exclusions", frozenset()) | {node_name}
    doc_class._parse_menu_tree = _parse_menu_tree


def meat_probe_systems(programs, remove, add_after, added):
    """Meat probe table in the order of the device menu: `remove` is dropped, `added` (copy of its neighbour) follows `add_after`."""
    result = {}
    for name, row in programs.items():
        if name in remove:
            continue
        result[name] = row
        if name == add_after and added not in programs:
            result[added] = dict(row)
    return result


def install_manual_node_exclusion(doc_class, type_name, node_name):
    """Remove a system from the Manual menu of one oven type (the specification lists it, the device has no such system)."""
    original = doc_class._parse_menu_tree
    exclusion = (type_name, node_name)
    installed = getattr(original, "_manual_exclusions", frozenset())
    if exclusion in installed:
        return

    @wraps(original)
    def _parse_menu_tree(doc):
        root = original(doc)
        if doc.type_str == type_name:
            manual = root["Standby", 0]["strMainManual", 0]
            manual.children[:] = [child for child in manual.children if child.name != node_name]
        return root

    _parse_menu_tree._manual_exclusions = installed | {exclusion}
    doc_class._parse_menu_tree = _parse_menu_tree


def install_model_setting_exclusion(doc_class, oven_type, model, node_name):
    original = doc_class._parse_menu_tree
    exclusion = (oven_type, model, node_name)
    installed = getattr(original, "_setting_exclusions", frozenset())
    if exclusion in installed:
        return

    @wraps(original)
    def _parse_menu_tree(doc):
        root = original(doc)
        if doc.type == oven_type and doc.model == model:
            settings = root["Standby", 0]["strMainSettings", 0]
            settings.children[:] = [child for child in settings.children if child.name != node_name]
        return root

    _parse_menu_tree._setting_exclusions = installed | {exclusion}
    doc_class._parse_menu_tree = _parse_menu_tree
