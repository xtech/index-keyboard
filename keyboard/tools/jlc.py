"""Finish the INDEX socket placements and verify each KiBot JLCPCB package."""

import csv
import math
from pathlib import Path
import re
import sys
import zipfile

from geometry import MX
from sexpr import load, many, one


BOM = ["Component", "Comment", "Designator", "Footprint", "LCSC Part #"]
CPL = ["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"]


def read_csv(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != columns:
            raise ValueError(f"{path}: expected {columns}, got {rows.fieldnames}")
        return list(rows)


def check_gerbers(directory, board, pcb):
    suffixes = ["F_Cu.gtl", "B_Cu.gbl", "F_Silkscreen.gto", "B_Silkscreen.gbo",
                "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "B_Paste.gbp", "Edge_Cuts.gm1",
                "PTH.drl", "NPTH.drl", "-PTH_map.gbr", "-NPTH_map.gbr"]
    inner = [layer[1] for layer in one(pcb, "layers")[1:] if layer[1].startswith("In")]
    suffixes.extend(f"In{i}_Cu.g{i}" for i in range(1, len(inner) + 1))
    with zipfile.ZipFile(directory / f"{board}-JLCPCB.zip") as archive:
        for suffix in suffixes:
            name = f"{board}-{suffix}"
            data = (directory / name).read_bytes()
            if not data or archive.read(f"release/{name}") != data:
                raise ValueError(f"Incorrect JLCPCB archive entry: {name}")


def socket_placement(row, footprint):
    # The switch axis is an F.Cu anchor, but both solder pads belong to the
    # underside socket. Check the KiBot offset against the actual pad midpoint.
    pads = [one(p, "at") for p in many(footprint, "pad") if p[1] in ("1", "2")]
    _, x, y, *rotation = one(footprint, "at")
    angle = float(rotation[0]) if rotation else 0.0
    if len(pads) != 2:
        raise ValueError(f"{row['Designator']}: expected two socket contact pads")
    center = complex(float(x), -float(y))
    delta = sum(complex(float(p[1]), -float(p[2])) for p in pads) / 2
    radians = math.radians(angle)
    pickup = center + delta * complex(math.cos(radians), math.sin(radians))
    actual = complex(float(row["Mid X"]), float(row["Mid Y"]))
    if abs(actual - pickup) > 0.001:
        raise ValueError(f"{row['Designator']}: expected socket center {pickup}, got {actual}")
    row["Layer"] = "bottom"
    row["Rotation"] = f"{(-angle) % 360:.4f}"


def prepare(path, directory):
    board = path.stem
    pcb = load(path)
    check_gerbers(directory, board, pcb)
    fitted = {}
    for fp in many(pcb, "footprint"):
        if {"dnp", "exclude_from_bom"}.intersection(one(fp, "attr", [])):
            continue
        fields = {p[1]: p[2] for p in many(fp, "property")}
        ref = fields["Reference"]
        if ref in fitted or not re.fullmatch(r"C[0-9]+", fields.get("JLC", "")):
            raise ValueError(f"{ref}: duplicate reference or missing JLC part number")
        fitted[ref] = (fp, fields["JLC"])

    bom = {}
    for row in read_csv(directory / f"{board}_bom_jlc.csv", BOM):
        for ref in row["Designator"].split(","):
            if ref in bom:
                raise ValueError(f"Duplicate BOM reference: {ref}")
            bom[ref] = row["LCSC Part #"]
    cpl = directory / f"{board}_cpl_jlc.csv"
    placements = read_csv(cpl, CPL)
    refs = [row["Designator"] for row in placements]
    if not fitted or sorted(fitted) != sorted(bom) or sorted(fitted) != sorted(refs):
        raise ValueError(f"{board}: fitted PCB parts, BOM and CPL must have identical, unique references")
    for row in placements:
        ref = row["Designator"]
        fp, code = fitted[ref]
        if bom[ref] != code or row["Package"] != fp[1].split(":")[-1]:
            raise ValueError(f"{ref}: JLC part or package mismatch")
        if fp[1] == MX:
            socket_placement(row, fp)
        elif row["Layer"] != ("bottom" if one(fp, "layer")[1] == "B.Cu" else "top"):
            raise ValueError(f"{ref}: incorrect assembly side")
        if not all(math.isfinite(float(row[k])) for k in ("Mid X", "Mid Y", "Rotation")):
            raise ValueError(f"{ref}: invalid placement")

    with cpl.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=CPL, lineterminator="\n")
        writer.writeheader()
        writer.writerows(placements)
    print(f"{board}: checked JLCPCB archive and {len(refs)} matching BOM/CPL placements")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
