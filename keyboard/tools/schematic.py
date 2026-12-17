"""Generate editable, hierarchical KiCad 10 sheets using the installed symbol libraries."""

from collections import Counter
from copy import deepcopy
from functools import cache
from pathlib import Path
import math
import os
import uuid

from sexpr import Q, many, one, dump, load
import stock

ROOT = Path(__file__).resolve().parents[1]


@cache
def library(name):
    dirs = [ROOT, Path(os.getenv('KICAD10_SYMBOL_DIR', '/usr/share/kicad/symbols')),
            Path('/usr/local/share/kicad/symbols')]
    for prefix in (Path.home() / '.local/share/flatpak', Path('/var/lib/flatpak')):
        dirs.extend(prefix.glob('runtime/org.kicad.KiCad.Library.Symbols/*/stable/active/files/symbols'))
    for directory in dirs:
        f = directory / (name + '.kicad_sym')
        if f.exists():
            return {p[1]: p for p in many(load(f), 'symbol')}
    raise FileNotFoundError(f'Set KICAD10_SYMBOL_DIR for {name}')


@cache
def component(lib_id):
    lib, name = lib_id.split(':')
    item = deepcopy(library(lib)[name])
    # Cache the complete drawing in the schematic so readers need no local libraries.
    if parent := one(item, 'extends'):
        result = deepcopy(component(lib + ':' + parent[1]))
        for field in many(item, 'property'):
            prior = next((p for p in many(result, 'property') if p[1] == field[1]), None)
            if prior:
                result[result.index(prior)] = field
            else:
                result.append(field)
        item = result
    for part in many(item, 'symbol'):
        part[1] = Q(name + '_' + part[1].rsplit('_', 2)[1] + '_' + part[1].rsplit('_', 2)[2])
    item[1] = Q(lib_id)
    return item


def font(size=1.27, align='', bold=False):
    f = ['font', ['size', size, size]]
    if bold:
        f.append(['bold', 'yes'])
    result = ['effects', f]
    if align and align != 'center':
        result.append(['justify', *align.split()])
    return result


def field(name, value, at, visible=True, angle=0):
    return ['property', Q(name), Q(value), ['at', *at[:2], angle],
            ['hide', 'no' if visible else 'yes'], font(1.27, at[2] if len(at) > 2 else '')]


def point(xy):
    return tuple(round(coord, 5) for coord in xy[:2])


class Sheet:
    def __init__(self, side, title, paper='A3', *, filename=None, parent=None, page=1):
        self.side = side
        self.title = title
        self.file = filename or side
        self.paper = paper
        self.page = page
        self.libs = {}
        self.items = []
        self.edges = []
        self.joints = set()
        self.terminals = set()
        self.power_number = page * 100
        self.seq = 0
        self.pages = 1
        self.id = self.key('sheet')
        self.path = parent or '/' + self.id
        self.refs = set()

    def key(self, name):
        return Q(str(uuid.uuid5(uuid.NAMESPACE_URL, f'index/{self.side}/{self.file}/{name}')))

    def uid(self, name=None):
        self.seq += 1
        return ['uuid', self.key(name or str(self.seq))]

    def part(self, lib_id, ref, value, footprint, x, y, angle=0, ref_at=None,
             value_at=None, *, datasheet=None, unit=1, hide_value=False, dnp=False,
             on_board=True, description=None):
        if (ref, unit) in self.refs:
            raise ValueError(f'Duplicate {ref}, unit {unit}')
        self.refs.add((ref, unit))
        lib = self.libs.setdefault(lib_id, component(lib_id))
        props = {p[1]: p for p in many(lib, 'property')}
        pwr = ref.startswith('#')
        def default(name):
            p = props[name]
            xy = one(p, 'at')
            a = one(one(p, 'effects'), 'justify', ['justify', 'center'])
            return x + float(xy[1]), y - float(xy[2]), a[1]
        rotation = angle % 360
        # KiCad stores field orientation relative to the parent symbol.
        fields = [
            field('Reference', ref, ref_at or default('Reference'), not pwr, rotation % 180),
            field('Value', value, value_at or default('Value'), not hide_value, rotation % 180),
            field('Footprint', footprint, (x, y), False),
            field('Datasheet', datasheet or props.get('Datasheet', ['', '', ''])[2], (x, y), False),
            field('Description', description or props.get('Description', ['', '', ''])[2], (x, y), False)]
        # Keep supplier data editable, hidden from the electrical drawing.
        # Holes and the three motor wire lands are fabricated in the PCB.
        orderable = stock.orderable(self.side, ref)
        if not pwr and orderable and not dnp:
            code, mpn = stock.selection(value, footprint)
            fields += [field('JLC', code, (x, y), False), field('MPN', mpn, (x, y), False)]
            if code in stock.HAND:
                fields.append(field('Assembly', 'Hand', (x, y), False))
        pins = {}
        c, s = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
        for sub in many(lib, 'symbol'):
            if sub[1].rsplit('_', 2)[1] not in ('0', str(unit)):
                continue
            for pin in many(sub, 'pin'):
                num = one(pin, 'number')[1]
                ax, ay = map(float, one(pin, 'at')[1:3])
                pins[str(num)] = point((x + c * ax - s * ay, y - s * ax - c * ay))
        self.terminals.update(pins.values())
        self.items.append(['symbol', ['lib_id', Q(lib_id)], ['at', x, y, rotation],
                           ['unit', unit], ['exclude_from_sim', 'no'], ['in_bom', 'yes' if orderable else 'no'],
                           ['on_board', 'yes' if on_board else 'no'], ['dnp', 'yes' if dnp else 'no'],
                           self.uid(f'{ref}.{unit}'), *fields,
                           *[['pin', Q(num), self.uid(f'{ref}.{unit}.{num}')] for num in pins],
                           ['instances', ['project', Q(self.side),
                                          ['path', Q(self.path), ['reference', Q(ref)], ['unit', unit]]]]])
        return pins

    def power(self, name, xy, angle=0):
        self.power_number += 1
        tag = '#FLG' if name == 'PWR_FLAG' else '#PWR'
        # KiCad uses the power symbol's value as the global net name.
        symbol = '+3V3' if name == '+3V22' else name
        self.part('power:' + symbol, f'{tag}{self.power_number:04}', name, '', *xy, angle=angle,
                  hide_value=name in ('PWR_FLAG', 'GND'))

    def wire(self, *coords):
        for start, end in zip(coords, coords[1:]):
            a, b = point(start), point(end)
            if a != b:
                self.edges.append((a, b))

    def junction(self, xy):
        self.joints.add(point(xy))

    def nc(self, xy):
        self.items.append(['no_connect', ['at', *xy], self.uid()])

    def label(self, name, xy, angle=0, kind='label'):
        justify = 'left' if angle in (0, 90) else 'right'
        item = [kind, Q(name)]
        if kind != 'label':
            item.append(['shape', 'bidirectional'])
        else:
            justify += ' bottom'
        self.terminals.add(point(xy))
        self.items.append([*item, ['at', *xy, angle], font(1.27, justify), self.uid()])

    def hlabel(self, name, xy, angle=0):
        self.label(name, xy, angle, 'hierarchical_label')

    def global_label(self, name, xy, angle=0):
        self.label(name, xy, angle, 'global_label')

    def text(self, content, xy, size=1.27, bold=False):
        self.items.append(['text', Q(content), ['exclude_from_sim', 'no'], ['at', *xy[:2], 0],
                           font(size, 'left', bold), self.uid()])

    def rectangle(self, a, b):
        self.items.append(['rectangle', ['start', *a], ['end', *b],
                           ['stroke', ['width', 0.254], ['type', 'solid'], ['color', 103, 137, 148, 1]],
                           ['fill', ['type', 'none']], self.uid()])

    def child(self, filename, title, x, y, ports, width=45.72, paper='A3', pitch=5.08):
        self.pages += 1
        link = self.key('link.' + filename)
        h = (len(ports) + 1) * pitch
        pins = {k: point((x, y + pitch * (i + 1))) for i, k in enumerate(ports)}
        self.terminals.update(pins.values())
        self.items.append(['sheet', ['at', x, y], ['size', width, h],
                           ['stroke', ['width', 0.254], ['type', 'solid']],
                           ['fill', ['color', 0, 0, 0, 0]], ['uuid', link],
                           field('Sheetname', title, (x, y - 2.54, 'left')),
                           field('Sheetfile', filename + '.kicad_sch', (x, y + h + 2.54, 'left')),
                           *[['pin', Q(k), 'bidirectional', ['at', *xy, 180], self.uid(), font(1.27, 'left')]
                             for k, xy in pins.items()],
                           ['instances', ['project', Q(self.side), ['path', Q(self.path),
                                                                   ['page', Q(str(self.pages))]]]]])
        child = Sheet(self.side, title, paper, filename=filename, parent=self.path + '/' + link,
                      page=self.pages)
        return child, pins

    def matrix(self, x, y):
        from matrix import draw_matrix
        ports = [f'ROW{i}' for i in range(5)] + [f'COL{i}' for i in range(6)]
        sheet, pins = self.child('matrix', 'Keys', x, y, ports)
        draw_matrix(sheet)
        sheet.write()
        return pins

    def lines(self):
        # Split wires at explicit endpoints, leaving crossings without junctions alone.
        nodes = self.terminals | self.joints | {p for edge in self.edges for p in edge}
        segments = set()
        for a, b in self.edges:
            if a[0] == b[0] or a[1] == b[1]:
                path = sorted(p for p in nodes if all(min(u, v) <= w <= max(u, v)
                                                       for u, v, w in zip(a, b, p)))
            else:
                path = [a, b]
            segments.update(zip(path, path[1:]))
        counts = Counter(p for seg in segments for p in seg)
        for a, b in sorted(segments):
            yield ['wire', ['pts', ['xy', *a], ['xy', *b]],
                   ['stroke', ['width', 0], ['type', 'default']], self.uid()]
        for p in sorted(self.joints | {p for p, n in counts.items() if n >= 3 or
                                        (n == 2 and p in self.terminals)}):
            yield ['junction', ['at', *p], ['diameter', 0], ['color', 0, 0, 0, 0], self.uid()]

    def write(self):
        dest = ROOT / self.side / (self.file + '.kicad_sch')
        dest.parent.mkdir(exist_ok=True, parents=True)
        data = ['kicad_sch', ['version', 20260306], ['generator', Q('index')],
                ['uuid', self.id], ['paper', Q(self.paper)],
                ['title_block', ['title', Q('INDEX   /   ' + self.side.upper() + '   /   ' + self.title)],
                 ['rev', Q('A · placement')], ['company', Q('Split keyboard')]],
                ['lib_symbols', *self.libs.values()], *self.lines(), *self.items]
        if self.page == 1:
            data.append(['sheet_instances', ['path', Q('/'), ['page', Q('1')]]])
        data.append(['embedded_fonts', 'no'])
        dest.write_text(dump(data) + '\n')
        return dest
