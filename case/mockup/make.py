"""Build the six INDEX SolidCraft print masters and the linked fit model."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shell import Part
from assembly.placement import RIGHT_X, RIGHT_Y, MIDDLE
from keys import SEAT, insert, space
from shells import enclosure
from marks import key_legends, shell_legends
from geometry import keys
from plates import package

CLI = os.environ.get("SOLIDCRAFT_CLI", "solidcraft-cli")
PARTS = ("left-shell", "right-shell", "left-keys", "right-keys", "left-space", "right-space")
INSERTS = ("keys", "space")
MODEL = "INDEX-mockup"


def build(folder, title, part, export=True):
    """Check all sketches, closed solids and CAD collisions before publishing."""
    part.add("inspect.interference")
    part.add("inspect.measure")
    result = folder / (title+".json")
    raw = folder / (title+"-raw.3mf")
    cmd = [CLI, "run", "-", "--param-check", "strict", "--quiet", "--results",
           "--json-out", result, "--save", folder/(title+".sc")]
    if export:
        cmd.extend(["--out", raw, "--chord", "0.018"])
    run = subprocess.run(cmd, input=json.dumps({"commands":part.commands}), text=True,
                         env={**os.environ, "APPIMAGE_EXTRACT_AND_RUN":"1"}, cwd=folder)
    out = json.loads(result.read_text())
    if run.returncode:
        raise RuntimeError(f"{title}: {out.get('error', run.returncode)}")
    lifts = iter((35,0))
    for step, reply in zip(part.commands, out, strict=True):
        if "planar_dof" in reply and (reply["dof"] or reply["status"] != "solved"):
            raise RuntimeError(f"{title}: {reply}")
        if step["command"] == "inspect.interference":
            if any(reply[k] for k in ("count", "pairs_not_checked", "pairs_excluded",
                                      "unchecked", "truncated", "budget_exceeded")):
                raise RuntimeError(f"{title}: {reply}")
        if step["command"] == "inspect.measure":
            if reply["total"]["open_bodies_skipped"] or not all(b["closed"] for b in reply["bodies"]):
                raise RuntimeError(f"{title}: open bodies")
            if title == MODEL:
                seat = SEAT + next(lifts)
                carriers = [b["bbox"]["min"][2] for b in reply["bodies"]
                            if b["name"].split(" (")[0] == "Carrier"]
                if len(carriers) != 4 or any(abs(z-seat) > .001 for z in carriers):
                    raise RuntimeError(f"Incorrect carrier height at {seat} mm: {carriers}")
            print(title, reply["body_count"], "closed solids, no clashes", flush=True)
    if export:
        package(raw, folder/(title+".3mf"))
    return out[-1]


def legends(part, side, kind):
    """Add only the flush legends of the caps in this insert."""
    numbers = {n for n, *_ in keys(side)}
    key_legends(part, side, {29} if kind == "space" else numbers - {29})


def master(folder, title):
    side, kind = title.split("-")
    if kind in INSERTS:
        part = (insert if kind == "keys" else space)(side)
        legends(part, side, kind)
    else:
        part = enclosure(side)
        shell_legends(part, side)
    return build(folder, title, part)


def assembly(folder, count):
    scene = Part()
    scene.add("parameters.add", name="lift", expression="0 mm", favorite=True,
              comment="Lift all four key inserts. Try 35 mm to inspect the pockets.")
    for name in PARTS:
        side,kind = name.split("-")
        x,y = (0,0) if side == "left" else (RIGHT_X,RIGHT_Y)
        z = f"{SEAT} mm + lift" if kind in INSERTS else 0
        scene.add("component.insert_design", name=name.replace("-", " ").capitalize(),
                  path=name+".sc", matrix=[1,0,0,x, 0,1,0,y, 0,0,1,z])
    for name,yaw,pitch,fov in [("Overview",-.08,1.08,.42),("Plan",0,1.5707,.42),
                               ("Insert fit",-.36,.57,.45)]:
        scene.add("view.save", name=name, camera=dict(target=[MIDDLE,-68.5,15],
                  yaw=yaw, pitch=pitch, distance=660, fov=fov))
    scene.add("parameters.change", changes={"lift":"35 mm"})
    scene.add("inspect.interference")
    scene.add("inspect.measure")
    scene.add("parameters.change", changes={"lift":"0 mm"})
    report = build(folder, MODEL, scene, export=False)
    if report["body_count"] != count:
        raise RuntimeError("Missing linked parts")


def main():
    outputs = [name+ext for name in PARTS for ext in (".sc",".3mf")] + [MODEL+".sc"]
    for name in outputs:
        if (HERE/(".~"+name+".lock")).exists():
            raise SystemExit("Close "+name+" before rebuilding.")
    # Keep all links relative. Leave the last successful set intact if CAD fails.
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        with ThreadPoolExecutor(2) as pool:
            reports = list(pool.map(lambda name:master(folder,name), PARTS))
        assembly(folder, sum(r["body_count"] for r in reports))
        for name in outputs:
            shutil.copyfile(folder/name, HERE/name)


if __name__ == "__main__":
    main()
