"""Merge three KiBot jobs and publish one four-layer JLCPCB review bundle."""

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

import bom
import jlc
import joined
from pcb import ROOT, TOOLS
from sexpr import dump, load, many, one


def lists(outputs, dest, board):
    """Reuse the checked package rotations and transform both placements and designators."""
    placements, parts = [], {}
    for side in joined.SIDES:
        for row in jlc.read_csv(outputs/side/f'{side}_cpl_jlc.csv', jlc.CPL):
            if row['Layer'] != ('bottom' if side == 'touchpad' else 'top'):
                raise ValueError(f"{side}: unexpected assembly side for {row['Designator']}")
            row['Designator'] = joined.reference(side, row['Designator'])
            x,y = joined.place(side, float(row['Mid X']), -float(row['Mid Y']))
            row['Mid X'], row['Mid Y'] = f'{x:.4f}', f'{-y:.4f}'
            # KiBot invert_bottom already expresses touchpad angles as seen
            # from the component face. A second negation would undo the flip.
            row['Rotation'] = f"{(float(row['Rotation']) + joined.ANGLE[side]) % 360:.4f}"
            row['Layer'] = 'top'
            placements.append(row)
        for row in jlc.read_csv(outputs/side/f'{side}_bom_jlc.csv', jlc.BOM):
            # Some capacitor values include their voltage rating only where
            # it matters electrically. Order each exact JLC code once.
            code = row['LCSC Part #']
            part = parts.setdefault(code, dict(row, Component=len(parts)+1, Designator=[]))
            if part['Footprint'] != row['Footprint']:
                raise ValueError(f'{code}: conflicting package names')
            if part['Comment'].split(' / ')[0] != row['Comment'].split(' / ')[0]:
                raise ValueError(f'{code}: conflicting component values')
            part['Comment'] = max(part['Comment'], row['Comment'], key=len)
            part['Designator'].extend(joined.reference(side, ref) for ref in row['Designator'].split(','))
    rows = [dict(part, Designator=','.join(part['Designator'])) for part in parts.values()]
    (dest/'joined_bom_jlc.csv').write_text(bom.csv_text(rows), encoding='utf-8')
    (dest/'joined_cpl_jlc.csv').write_text(bom.csv_text(placements), encoding='utf-8')
    with (outputs/'hand.csv').open(encoding='utf-8') as f:
        hand = list(csv.DictReader(f))
    # The display is ordered separately and has no footprint on the PCB.
    expected = {'LLCD1': 'C19632786'}
    for fp in many(board,'footprint'):
        fields = {p[1]:p[2] for p in many(fp,'property')}
        if fields.get('Assembly') == 'Hand':
            expected[fields['Reference']] = fields['JLC']
    for row in hand:
        refs = [joined.reference(row['Board'],r) for r in row['Refs'].split(',')]
        if len(refs) != int(row['Qty']) or any(expected.pop(r,None) != row['JLC'] for r in refs):
            raise ValueError(f"Stale hand parts for {row['Board']} {row['Refs']}")
        row['Refs'] = ','.join(refs)
    if expected:
        raise ValueError(f'Missing hand parts: {sorted(expected)}')
    (dest/'joined-hand.csv').write_text(bom.csv_text(hand), encoding='utf-8')


def gerbers(dest, board):
    """Strip only the manual stencil apertures on a temporary plotting copy."""
    fitted = jlc.factory_parts('joined',board)
    for fp in many(board,'footprint'):
        ref = next(p[2] for p in many(fp,'property') if p[1]=='Reference')
        if ref not in fitted:
            for pad in many(fp,'pad'):
                layers = one(pad,'layers')
                layers[:] = [s for s in layers if not s.endswith('.Paste')]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/joined.BOARD.name
        path.write_text(dump(board)+'\n', encoding='utf-8')
        plot = [TOOLS/'kicad-cli','pcb','export']
        subprocess.run([*plot,'gerbers','-l',
                        ','.join(jlc.COPPER + ['F.Silkscreen','B.Silkscreen','F.Mask','B.Mask',
                                              'F.Paste','Edge.Cuts']),
                        '--exclude-value','--no-x2','--no-netlist','--subtract-soldermask',
                        '--disable-aperture-macros','-o',tmp+'/',path], check=True)
        subprocess.run([*plot,'drill','--excellon-separate-th','--generate-map',
                        '--map-format','gerberx2','-o',tmp+'/',path], check=True)
        # Match KiBot's drill map filenames and archive layout.
        for kind in ('PTH','NPTH'):
            (path.parent/f'joined-{kind}-drl_map.gbr').rename(path.parent/f'joined--{kind}_map.gbr')
        with zipfile.ZipFile(dest/'joined-JLCPCB.zip','w',zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(path.parent.glob('joined-*')):
                if file.suffix != '.gbrjob':
                    shutil.copyfile(file, dest/file.name)
                    archive.write(file, 'release/'+file.name)


def check_board(path):
    """Check the newly generated board in an isolated KiCad project."""
    drc = path.with_name('joined-drc.json')
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)/'joined'
        project.mkdir()
        shutil.copytree(ROOT/'Keyboard.pretty', project.parent/'Keyboard.pretty')
        for name in ('fp-lib-table','joined.kicad_pro'):
            shutil.copyfile(joined.BOARD.parent/name, project/name)
        shutil.copyfile(path, project/path.name)
        subprocess.run([TOOLS/'kicad-cli','pcb','drc','--format','json','-o',drc,
                        project/path.name], check=True)
    findings = json.loads(drc.read_text())['violations']
    # As in the original KiBot jobs, retain library version warnings for review.
    if any(v['severity']=='error' or v['type']!='lib_footprint_mismatch' for v in findings):
        raise ValueError(f'Check joined board DRC in {drc}')


def check_guides(dest):
    # KiCad plots at 4.6 mm with positive Y upwards. Check both lengths on both faces.
    def point(y):
        return f'X{round(joined.CENTRE*1e6)}Y-{round(y*1e6)}'
    for name in ('F_Silkscreen.gto','B_Silkscreen.gbo'):
        silk = (dest/('joined-'+name)).read_text()
        for start,end in joined.GUIDES:
            guide = point(start)+'D02*\n'+point(end)+'D01*'
            if guide not in silk:
                raise ValueError(f'Missing cut guide at {start} on {name}')


def export(outputs, bundle):
    # Generate from the source PCBs on every run. Do not rely on a committed
    # snapshot, copy the right handling rail or modify the checkout.
    dest = outputs/'joined'
    dest.mkdir(parents=True,exist_ok=True)
    path = dest/joined.BOARD.name
    path.write_text(joined.generate(), encoding='utf-8')
    check_board(path)
    board = load(path)
    lists(outputs,dest,board)
    gerbers(dest,board)
    jlc.prepare(path,dest)
    check_guides(dest)
    (dest/'README.txt').write_text(
        'INDEX placement review only. Unrouted. Do not fabricate.\n'
        'One assembly job for the left, right and flipped touchpad boards.\n'
        'Unpack this bundle. The fabrication archive is joined-JLCPCB.zip.\n'
        'Match it with joined_bom_jlc.csv and joined_cpl_jlc.csv. Select Top only.\n'
        'Buy joined-hand.csv separately for one set. Keep it out of the assembly upload.\n'
        'L, R and T prefix the original references. Verify pin 1, polarity and rotations.\n'
        'Check C42411119 white dots against the silk in the top assembly preview.\n'
        'LL3 lower left, RL3 upper left. Both dots must face the +1V1 end.\n\n'
        '320 x 194.5 mm, four-layer 1.6 mm FR-4, green solder mask, white silkscreen.\n'
        '1 oz outer, 0.5 oz inner. Select LeadFree HASL then Economic PCBA.\n'
        'Quote five bare, two assembled. Declare all three designs. Confirm eligibility\n'
        'with JLCPCB before ordering. The outline exceeds the 250 mm panel limit.\n\n'
        'The four white marks on each face share the centre of one 1 mm kerf at\n'
        '174.5 mm from the left edge in the top view. No scoring or tabs.\n'
        'A routed cutout preserves the left frame recess. Secure the 1.5 x 18 mm\n'
        'offcut beside USB-C before cutting and remove it after separation.\n'
        'Check on a bare board first. Support all three pieces and protect USB and mic ports.\n'
        'After separation turn the touchpad over so the electrodes face the cover.\n',
        encoding='utf-8')
    # Only the joined job goes to JLC. Publish after all checks pass.
    files = ('README.txt','joined-JLCPCB.zip','joined_bom_jlc.csv','joined_cpl_jlc.csv',
             'joined-hand.csv')
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=bundle.parent) as tmp:
        target = Path(tmp)/bundle.name
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
            for name in files:
                archive.write(dest/name,name)
        target.replace(bundle)
    print(f'Four-layer top assembly review bundle: {bundle}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('outputs', type=Path, help='Directory with KiBot outputs for all source boards')
    parser.add_argument('--bundle', type=Path, help='Output ZIP (default JLCPCB.zip beside the outputs)')
    args = parser.parse_args()
    export(args.outputs, args.bundle or args.outputs.parent/'JLCPCB.zip')
