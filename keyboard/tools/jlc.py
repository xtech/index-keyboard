"""Verify single-sided Economic PCBA placement, stencil and purchasing exclusions."""

import csv
import math
from pathlib import Path
import re
import sys
import zipfile

import stock
from sexpr import load, many, one


BOM = ["Component", "Comment", "Designator", "Footprint", "LCSC Part #"]
CPL = ["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"]
COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]


def read_csv(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != columns:
            raise ValueError(f"{path}: expected {columns}, got {rows.fieldnames}")
        return list(rows)


def check_gerbers(directory, board, pcb):
    suffixes = ["F_Cu.gtl", "B_Cu.gbl", "F_Silkscreen.gto", "B_Silkscreen.gbo",
                "F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "Edge_Cuts.gm1",
                "PTH.drl", "NPTH.drl", "-PTH_map.gbr", "-NPTH_map.gbr"]
    if board != "joined":  # Standalone KiBot exports also include the empty stencil.
        suffixes.append("B_Paste.gbp")
    inner = [layer[1] for layer in one(pcb, "layers")[1:] if layer[1].startswith("In")]
    suffixes.extend(f"In{i}_Cu.g{i}" for i in range(1, len(inner) + 1))
    with zipfile.ZipFile(directory / f"{board}-JLCPCB.zip") as archive:
        if sorted(archive.namelist()) != sorted(f"release/{board}-{s}" for s in suffixes):
            raise ValueError(f"{board}: unexpected files or missing layers in JLCPCB archive")
        for suffix in suffixes:
            name = f"{board}-{suffix}"
            data = (directory / name).read_bytes()
            if not data or archive.read(f"release/{name}") != data:
                raise ValueError(f"Incorrect JLCPCB archive entry: {name}")


def check_stack(board, pcb):
    copper = [row[1] for row in one(pcb, "layers")[1:] if row[1].endswith(".Cu")]
    if copper != COPPER or float(one(one(pcb, "general"), "thickness")[1]) != 1.6:
        raise ValueError(f"{board}: expected four copper layers on 1.6 mm FR-4")


def factory_parts(board, pcb):
    check_stack(board, pcb)
    side = "B" if board == "touchpad" else "F"
    fitted = {}
    seen = set()
    for fp in many(pcb, "footprint"):
        if {"dnp", "exclude_from_bom"}.intersection(one(fp, "attr", [])):
            continue
        fields = {p[1]: p[2] for p in many(fp, "property")}
        ref, code = fields["Reference"], fields.get("JLC", "")
        if ref in seen or not re.fullmatch(r"C[0-9]+", code):
            raise ValueError(f"{ref}: duplicate reference or missing JLC part number")
        seen.add(ref)
        manual = code in stock.HAND
        if fields.get("Assembly", "") != ("Hand" if manual else ""):
            raise ValueError(f"{board} {ref}: incorrect hand assembly designation")
        if manual:
            continue
        # The MX origin is on top but its pads are underneath. Check
        # actual paste layers as well as the anchor of each factory part.
        paste = {layer for pad in many(fp, "pad") for layer in one(pad, "layers")[1:]
                 if layer.endswith(".Paste")}
        if one(fp, "layer")[1] != side+".Cu" or paste != {side+".Paste"}:
            raise ValueError(f"{board} {ref}: expected {side} side reflow only")
        fitted[ref] = fp, code
    return fitted


def check_paste(board, directory, fitted):
    # KiBot exports a region or flash per pad with aperture macros off.
    # Count stencil windows separately from numbered electrical contacts.
    for layer, suffix in (("F", "gtp"), ("B", "gbp")):
        expected = sum(layer+".Paste" in one(pad, "layers")
                       for fp, _ in fitted.values() for pad in many(fp, "pad"))
        if board == "joined" and layer == "B" and not expected:
            continue  # check_gerbers rejects any bottom stencil in the joined ZIP.
        data = (directory / f"{board}-{layer}_Paste.{suffix}").read_text()
        actual = data.count("G36*") + data.count("D03*")
        if actual != expected:
            raise ValueError(f"{board} {layer}.Paste: expected {expected} openings, got {actual}")


def prepare(path, directory):
    board = path.stem
    pcb = load(path)
    check_gerbers(directory, board, pcb)
    fitted = factory_parts(board, pcb)
    check_paste(board, directory, fitted)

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
        raise ValueError(f"{board}: factory PCB parts, BOM and CPL must have identical, unique references")
    for row in placements:
        ref = row["Designator"]
        fp, code = fitted[ref]
        if bom[ref] != code or row["Package"] != fp[1].split(":")[-1]:
            raise ValueError(f"{ref}: JLC part or package mismatch")
        if row["Layer"] != ("bottom" if one(fp, "layer")[1] == "B.Cu" else "top"):
            raise ValueError(f"{ref}: incorrect assembly side")
        if not all(math.isfinite(float(row[k])) for k in ("Mid X", "Mid Y", "Rotation")):
            raise ValueError(f"{ref}: invalid placement")

        at = one(fp, "at")
        if code == "C42411119":
            # The supplier's dot is opposite the local footprint's pad 1.
            angle = float(at[3]) if len(at) > 3 else 0
            if abs(math.remainder(float(row["Rotation"]) - angle - 180, 360)) > .001:
                raise ValueError(f"{ref}: check the buck inductor dot faces +1V1")
        # None of the touchpad's R, C or UQFN packages have a rotation
        # correction. This catches accidental double inversion of bottom CPLs.
        if board == "joined" and ref.startswith("T"):
            angle = float(at[3]) if len(at) > 3 else 0
            if abs(math.remainder(float(row["Rotation"]) - angle, 360)) > .001:
                raise ValueError(f"{ref}: flipped touchpad rotation mismatch")
        x, y = map(float, at[1:3])
        if math.dist((x, -y), (float(row["Mid X"]), float(row["Mid Y"]))) > .001:
            raise ValueError(f"{ref}: shifted pickup point")
    print(f"{board}: checked JLCPCB archive and {len(refs)} matching BOM/CPL placements")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
