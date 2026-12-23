"""Minimal Hisense link/network/transport/application layer for polling the power board `Reg` command.

Frame layout matches stream.specializations.hisense; reply fields come from the oven `*_configs.json`
(Commands.<name>.Formating). Configs are read from the local `config` folder next to this file.
"""
import glob
import os
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import json5

ESC, START, STOP = 0xF4, 0xF5, 0xFB
FAMILY_OVEN, FAMILY_WIFI = 0x27, 0xFE
CHECKSUM_LEN = (1, 2, 2, 4)  # CHECKSUM8, CHECKSUM16, CRC16, CRC32
_INT_CODES = {1: "b", 2: "h", 4: "i", 8: "q"}
VPN_NAME = "GorenjeAD"
BANNER_MARK = b"Hisense Gorenje Europe"
_BANNER_RE = re.compile(BANNER_MARK + rb"\s+([\w.\-]+)")
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(PACKAGE_DIR, "config")
INFO_ADDRESS = 0x0200  # config command 'Info'; carries the 'Hisense Gorenje Europe <id>' text


def _has_command(path: str, command: str = "Reg") -> bool:
    try:
        with open(path, encoding="utf-8") as f:
            return command in json5.load(f).get("Commands", {})
    except (OSError, ValueError):
        return False


def _rank(path: str) -> Tuple[bool, int, Tuple[int, ...]]:
    """Sort key, best last: not in Backup subfolder, newest day, highest version in the name."""
    m = re.search(r"_(\d+(?:\.\d+)*)_configs\.json$", path, re.IGNORECASE)
    version = tuple(int(n) for n in m.group(1).split(".")) if m else ()
    return os.path.basename(os.path.dirname(path)).lower() != "backup", int(os.path.getmtime(path) // 86400), version


def find_config(folder: str = CONFIG_DIR) -> Optional[str]:
    """Newest *configs.json with a Reg command in the folder tree."""
    files = sorted(glob.glob(os.path.join(folder, "**", "*configs.json"), recursive=True), key=_rank, reverse=True)
    return next((f for f in files if _has_command(f)), None)


def find_config_for(board_id: str, folder: str = CONFIG_DIR) -> Optional[str]:
    """Newest config of the board. Id is '<model>_<build date>_<variant>_<version>'; config names are
    '<model>_<variant>_<version>_configs.json'. Order: same model and variant, same model, same platform (G800)."""
    files = glob.glob(os.path.join(folder, "**", "*configs.json"), recursive=True)
    m = re.match(r"(.+?)_\d{8}_(.+)$", board_id)
    model, rest = (m.group(1), m.group(2)) if m else (board_id, "")
    variant = rest.rsplit("_", 1)[0] if "_" in rest else ""
    base = lambda f: os.path.basename(f).lower()  # noqa: E731
    platform = re.search(r"-(G\d+)-", board_id)
    tiers = (
        f"{model}_{variant}_" if variant else None,
        f"{model}_",
        platform and f"-{platform.group(1)}-",
    )
    for i, token in enumerate(tiers):
        if token:
            token = token.lower()
            matches = [f for f in files if (base(f).startswith(token) if i < 2 else token in base(f))]
            matches = [f for f in matches if _has_command(f)]
            if matches:
                return max(matches, key=_rank)
    return None


def sync_configs(src: str, dst: str = CONFIG_DIR) -> int:
    """Copy new or changed *.json files from the share to the local folder; returns the number copied."""
    if not src or not os.path.isdir(src):
        return 0
    copied = 0
    for root, _, names in os.walk(src):
        for name in names:
            if not name.lower().endswith(".json"):
                continue
            s = os.path.join(root, name)
            d = os.path.join(dst, os.path.relpath(s, src))
            try:
                ss = os.stat(s)
                if os.path.exists(d):
                    ds = os.stat(d)
                    if ds.st_size == ss.st_size and abs(ds.st_mtime - ss.st_mtime) < 2:
                        continue
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(s, d)
                copied += 1
            except OSError:
                continue
    return copied


def is_vpn_connected(name: str = VPN_NAME) -> bool:
    try:
        out = subprocess.run(
            ["rasdial"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5, creationflags=_NO_WINDOW
        ).stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return False
    return "no connections" not in out and name.lower() in out


def connect_vpn(name: str = VPN_NAME, timeout: float = 60) -> str:
    """Dial the saved Windows VPN profile; '' on success, else the error text."""
    if sys.platform != "win32":
        return ""
    if is_vpn_connected(name):
        return ""
    try:
        r = subprocess.run(
            ["rasdial", name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout,
            creationflags=_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError) as e:
        return str(e) or type(e).__name__
    return "" if r.returncode == 0 else " ".join((r.stdout + r.stderr).split())


def parse_banner(data: bytes) -> Optional[str]:
    """Board id from the oven text 'R&D Electronics, Hisense Gorenje Europe <id>'."""
    m = _BANNER_RE.search(data)
    return m.group(1).decode() if m else None


@dataclass
class Field:
    name: str
    count: int
    lut_name: Optional[str]
    lut: Optional[List[str]]
    join: str


class CommandDecoder:
    """Decodes the reply data of one command (default `Reg`) according to the config JSON."""

    def __init__(self, config_path: str, command: str = "Reg") -> None:
        with open(config_path, encoding="utf-8") as f:
            cfg = json5.load(f)
        entry = cfg["Commands"][command]
        self.address: int = entry["Command"]
        fmt = "<" if cfg.get("Com_cfg", {}).get("Endianess", "Little") == "Little" else ">"
        self.fields: List[Field] = []
        for item in entry["Formating"]:
            count = item["size"] // item["type_size"]
            if item["type"] == "float":
                code = "f"
            else:
                code = _INT_CODES[item["type_size"]]
                code = code if item["type"] == "signed" else code.upper()
            fmt += f"{count}{code}"
            lut_name = item["LUT"]
            name = item["before_value"].strip().rstrip(":").strip() or lut_name or ""
            self.fields.append(
                Field(name, count, lut_name, cfg["LUTS"][lut_name] if lut_name else None, item["spacing"])
            )
        self._struct = struct.Struct(fmt)
        self.plot_names = [f.name for f in self.fields if f.count == 1 and f.lut_name != "Models"]
        self.lut_names = [f.name for f in self.fields if f.count == 1 and f.lut and f.lut_name != "Models"]

    def decode(self, data: bytes) -> Optional[Tuple[Dict[str, float], Dict[str, str], str]]:
        """Return ({name: value}, {name: LUT text}, header) or None if the data is too short."""
        if len(data) < self._struct.size:
            return None
        raw = self._struct.unpack_from(data)
        values: Dict[str, float] = {}
        labels: Dict[str, str] = {}
        header: List[str] = []
        pos = 0
        for f in self.fields:
            chunk = raw[pos:pos + f.count]
            pos += f.count
            if f.lut_name == "Models":
                header.append(f.lut[chunk[0]] if chunk[0] < len(f.lut) else f"Model{chunk[0]}")
            elif f.count > 1:
                header.append(f.name + f.join.join(str(c) for c in chunk))
            else:
                values[f.name] = chunk[0]
                if f.lut:
                    labels[f.name] = f.lut[chunk[0]] if chunk[0] < len(f.lut) else str(chunk[0])
        return values, labels, " ".join(header)


def build_request(address: int, device_number: int = 1, frame_no: int = 0) -> bytes:
    """Master 'get' request for a command address, ready to be written to the port."""
    al = bytes([0x69, 0x00, 0x00]) + address.to_bytes(2, "little")
    tl = bytes([0x00, 0x00]) + al
    nl = bytes([0x00, 0x00, FAMILY_OVEN, device_number, FAMILY_WIFI, 0x01]) + tl
    ll = bytes([0x00, 0x40 | ((frame_no & 0xF) << 1), len(nl)]) + nl
    ll += (sum(ll) & 0xFFFF).to_bytes(2, "big")
    return bytes([ESC, START]) + ll.replace(b"\xF4", b"\xF4\xF4") + bytes([ESC, STOP])


class Unpacker:
    """Splits the byte stream into frames (F4 F5 ... F4 FB, with F4 stuffed as F4 F4)."""

    def __init__(self) -> None:
        self._buf = bytearray()
        self._in_packet = False
        self._prev = 0

    def feed(self, data: bytes) -> list:
        frames = []
        for b in data:
            if self._in_packet:
                if self._prev == ESC:
                    if b == ESC:
                        self._prev = 0  # doubled F4 is one data byte, already stored
                        continue
                    if b == STOP:
                        frames.append(bytes(self._buf[:-1]))
                    self._in_packet = False  # STOP, or invalid stuffing
                    self._prev = 0
                    continue
                self._buf.append(b)
            elif self._prev == ESC and b == START:
                self._buf.clear()
                self._in_packet = True
                self._prev = 0
                continue
            self._prev = b
        return frames


def decode_response(frame: bytes) -> Optional[Tuple[int, bytes]]:
    """Peel LL/NL/TL/AL of an oven reply; return (command address, data) or None."""
    try:
        id1 = frame[1]
        i = 2
        if id1 & 0x01:  # second LL id
            i += 1
        if id1 & 0x20:
            nl_len = int.from_bytes(frame[i:i + 2], "big")
            i += 2
        else:
            nl_len = frame[i]
            i += 1
        cs_type = id1 >> 6
        cs_len = CHECKSUM_LEN[cs_type]
        end = i + nl_len
        if frame[0] != 0x01 or len(frame) != end + cs_len:
            return None
        if cs_type == 0:
            ok = sum(frame[:end]) & 0xFF == frame[end]
        elif cs_type == 1:
            ok = sum(frame[:end]) & 0xFFFF == int.from_bytes(frame[end:], "big")
        else:
            return None  # CRC not supported
        if not ok:
            return None

        nl = frame[i:end]
        nid1 = nl[1]
        j = 2 + (1 if nid1 & 0x01 else 0)
        if nl[0] != 0x01 or nl[j + 2] != FAMILY_OVEN:  # reply must come from the oven
            return None
        j += 4 + (6 if nid1 & 0x20 else 0)

        tl = nl[j:]
        if tl[0] & 0x0F != 0x01 or tl[0] >> 4 or tl[1] >> 4:  # status OK, no encryption
            return None
        al = tl[2 + (1 if tl[1] & 0x01 else 0):]
        payload = al[2:]  # al[:2] is the command (69 00)
        if payload[0] != 0x01:
            return None
        return int.from_bytes(payload[1:3], "little"), bytes(payload[3:])
    except IndexError:
        return None
