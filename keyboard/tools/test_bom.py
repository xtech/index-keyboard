"""Offline regression tests for the JLCPCB listing and assembly checks."""

from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import bom
import cost
import jlc
import joined
import plot_joined
import rail
from sexpr import load, many, one, parse
import stock


def listing(code='C123', private=False, service='Economic and Standard'):
    # Neighboring product recommendations can have much higher inventory.
    card = dict(componentCode=code, componentModelEn='part', componentLibraryType='expand',
                componentBrandEn='Test', componentSpecificationEn='0603', overseasStockCount=5,
                initialPrice=0.01, leastPatchNumber=0, lossNumber=0, canPresaleNumber=4)
    detail = dict(componentModelEn='part', componentCode=code, assemblyComponentFlag=private,
                  describe='resistor', preferredComponentFlag=False)
    products = [card, detail, dict(card, componentCode='C999', overseasStockCount=999)]
    data = json.dumps(products)
    return f'<dt>PCBA Type</dt><dd><span>{service}</span></dd>' + ''.join(
                   f'<script>self.__next_f.push([1,{json.dumps(chunk)}])</script>'
                   for chunk in (data[:90], data[90:]))


class StockTests(unittest.TestCase):
    @patch('stock.fetch')
    def test_local_quote_is_optional_and_separate_from_boms(self, fetch):
        from check import read_board
        boards = {name: read_board(name) for name in ('left', 'right', 'touchpad')}
        with TemporaryDirectory() as tmp:
            reports = Path(tmp)
            report = reports/'stock.csv'

            def verify(refresh=False, sets=None):
                with redirect_stdout(StringIO()):
                    bom.verify(boards, reports, False, refresh, sets, from_csv=True)

            verify()
            fetch.assert_not_called()
            self.assertFalse(report.exists())
            with self.assertRaisesRegex(ValueError, 'refresh-stock'):
                verify(sets=1)

            sample = stock.parse('C123', listing())
            fetch.return_value = {
                code: dict(sample, JLC=code, MPN=mpn, URL=stock.url(code), Stock=1000, Presale=1000)
                for code, mpn in stock.selections().values()
            }
            verify(refresh=True)
            saved = report.read_bytes()
            verify(sets=2)
            fetch.assert_called_once()
            fetch.return_value = {}
            with self.assertRaises(ValueError):
                verify(refresh=True)
            self.assertEqual(report.read_bytes(), saved)
            report.write_text('broken cache')
            verify()

    def test_exact_public_listing(self):
        self.assertEqual(stock.parse('C123', listing())['Stock'], 5)
        self.assertEqual(stock.parse('C123', listing(service='Standard Only'))['PCBA'], 'Standard Only')
        for html in (listing('C111'), listing(private=True), '<html>Unavailable</html>'):
            with self.assertRaises(ValueError):
                stock.parse('C123', html)

    @patch('stock.selections', return_value={('1k','0603'): ('C123','part')})
    def test_shared_parts_and_job_minimums(self, _):
        record = stock.parse('C123', listing())
        orders = dict(left=Counter(C123=1), right=Counter(C123=1), touchpad=Counter())
        parts = bom.combined(orders)
        self.assertEqual(parts, [dict(JLC='C123', MPN='part', left=1, right=1, touchpad=0,
                                      Qty=2, URL=stock.url('C123'))])
        result, = bom.summarize(orders, {'C123':record}, 2)
        self.assertEqual((result['Qty'], result['SetUSD']), (2,'0.0200'))
        for changes in (dict(Stock=0), dict(Stock=3), dict(Minimum=3), dict(Loss=1),
                        dict(USD='NaN'), dict(MPN='other'), dict(PCBA='Standard Only'),
                        dict(PCBA='Unknown')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                bom.summarize(orders, {'C123':dict(record, **changes)}, 2)
        with self.assertRaises(ValueError):
            bom.summarize(orders, {}, 1)
        with self.assertRaises(ValueError):
            bom.combined(dict(left=Counter(C456=1)))

    def test_display_and_header_are_separate(self):
        header = next(fp for val,fp in stock.selections() if val=='PZ254V-11-10P')
        fp = ['footprint',header,['property','Value','PZ254V-11-10P'],
              ['property','JLC','C492409'],['property','MPN','PZ254V-11-10P']]
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'left.csv'
            rows = f'{bom.COLUMNS}\nJ7,PZ254V-11-10P,{header},1,C492409,PZ254V-11-10P\n'
            lcd = 'LCD1,HS32B01A,,1,C19632786,HS32B01A\n'
            path.write_text(rows+lcd)
            self.assertEqual(bom.read_placements('left',{'J7':fp},path)[1],
                             Counter(C492409=1,C19632786=1))
            for invalid in (rows, rows+lcd+lcd, rows.replace('C492409','C123')+lcd):
                path.write_text(invalid)
                with self.assertRaises(ValueError):
                    bom.read_placements('left',{'J7':fp},path)


class JoinedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = parse(joined.generate())
        cls.parts = {next(p[2] for p in many(fp,'property') if p[1]=='Reference'): fp
                     for fp in many(cls.board,'footprint')}

    def test_four_layer_stack(self):
        for name in ('left','right','touchpad','joined'):
            with self.subTest(board=name):
                pcb = load(cost.ROOT/name/(name+'.kicad_pcb'))
                jlc.factory_parts(name, pcb)
                thickness = one(one(pcb,'general'),'thickness')
                thickness[1] = '0.8'
                with self.assertRaisesRegex(ValueError, 'four copper layers'):
                    jlc.factory_parts(name, pcb)
                thickness[1] = '1.6'
                layers = one(pcb,'layers')
                layers[1:] = [row for row in layers[1:] if not row[1].startswith('In')]
                with self.assertRaisesRegex(ValueError, 'four copper layers'):
                    jlc.factory_parts(name, pcb)

    def test_closed_outline_change_is_rejected(self):
        for name in joined.SIDES:
            with self.subTest(board=name):
                pcb = load(cost.ROOT/name/(name+'.kicad_pcb'))
                edges = [g for g in many(pcb,'gr_line') if one(g,'layer')[1]=='Edge.Cuts']
                vertex = one(edges[0],'start')[1:]
                shared = [one(g,tag) for g in edges for tag in ('start','end')
                          if one(g,tag)[1:] == vertex]
                self.assertEqual(len(shared),2)
                for end in shared:
                    end[1] = float(end[1]) + .1
                with self.assertRaisesRegex(ValueError, name+': check finished outline'):
                    joined.source_board(name,pcb)

    def test_one_top_reflow(self):
        fitted = jlc.factory_parts('joined', self.board)
        self.assertEqual(Counter(ref[0] for ref in fitted), {'L':76, 'R':124, 'T':7})
        self.assertEqual({one(fp,'layer')[1] for fp,_ in fitted.values()}, {'F.Cu'})
        paste = Counter(layer for fp,_ in fitted.values() for pad in many(fp,'pad')
                        for layer in one(pad,'layers')[1:] if layer.endswith('.Paste'))
        self.assertEqual(paste, {'F.Paste':751})
        # J1 stays top-side and faces east, perpendicular to the saw path.
        usb, _ = fitted['RJ1']
        self.assertEqual(list(map(float,one(usb,'at')[1:])), [219.7,149.5,90])

    def test_merge_kibot_lists(self):
        # C1 has the same part number on all three source boards. Bottom
        # angles have already been inverted by the KiBot rotation filter.
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest/'hand.csv').write_bytes((bom.BOM/'hand.csv').read_bytes())
            for side,placement in [('left','129.85,-44.3,180,top'), ('right','137.85,-42.3,180,top'),
                                   ('touchpad','69.35,-144.6,270,bottom')]:
                job = dest/side
                job.mkdir()
                (job/f'{side}_bom_jlc.csv').write_text(','.join(jlc.BOM)+'\n1,100n,C1,C_0402_1005Metric,C1525\n')
                (job/f'{side}_cpl_jlc.csv').write_text(','.join(jlc.CPL)+f'\nC1,100n,C_0402_1005Metric,{placement}\n')
            plot_joined.lists(dest,dest,self.board)
            rows = jlc.read_csv(dest/'joined_bom_jlc.csv',jlc.BOM)
            self.assertEqual([r['Designator'] for r in rows], ['LC1,RC1,TC1'])
            rows = jlc.read_csv(dest/'joined_cpl_jlc.csv',jlc.CPL)
            self.assertEqual([(r['Designator'],float(r['Mid X']),float(r['Mid Y']),
                               float(r['Rotation']),r['Layer']) for r in rows], [
                ('LC1',282.85,-75.8,180,'top'), ('RC1',201.7,-143.35,90,'top'),
                ('TC1',191.35,-88.9,270,'top')])
            touch = dest/'touchpad/touchpad_cpl_jlc.csv'
            touch.write_text(touch.read_text().replace('bottom','top'))
            with self.assertRaisesRegex(ValueError,'assembly side'):
                plot_joined.lists(dest,dest,self.board)

    def test_flipped_inner_copper(self):
        segment = parse('(segment (start 70 145) (end 71 146) (layer "In1.Cu") (net "GND"))')
        joined.transform_board_item(segment,'touchpad')
        self.assertEqual(one(segment,'layer')[1],'In2.Cu')
        self.assertEqual(one(segment,'net')[1],'touchpad/GND')
        self.assertEqual(one(segment,'start')[1:],[192,88.5])
        zone = parse('(zone (net "GND") (layer "In2.Cu") (polygon (pts (xy 70 145))))')
        with self.assertRaisesRegex(ValueError,'refill'):
            joined.transform_board_item(zone,'touchpad')
        zone.append(parse('(filled_polygon (layer "In2.Cu") (pts (xy 70 145)))'))
        joined.transform_board_item(zone,'touchpad')
        fill = one(zone,'filled_polygon')
        self.assertEqual(one(fill,'layer')[1],'In1.Cu')
        self.assertEqual(one(one(fill,'pts'),'xy')[1:],[192,88.5])

    def test_three_isolated_circuits(self):
        from check import read_board
        expected = set()
        for prefix,name in (('L','left'),('R','right'),('T','touchpad')):
            for ref,source in read_board(name).items():
                expected.add(prefix+ref)
                target = self.parts[prefix+ref]
                for a,b in zip(many(source,'pad'), many(target,'pad'), strict=True):
                    self.assertEqual(a[1], b[1])
                    net = one(a,'net')
                    self.assertEqual(one(b,'net'), ['net',name+'/'+net[1].lstrip('/')] if net else None)
        self.assertEqual(self.parts.keys(), expected)
        self.assertEqual(len(many(self.board,'footprint')), len(expected))

    def test_touchpad_flipped_onto_top(self):
        from check import pose, read_board

        def polygon(pad):
            poly = one(one(pad,'primitives'),'gr_poly')
            return [(float(x),float(y)) for _,x,y in many(one(poly,'pts'),'xy')]

        self.assertEqual(len(many(self.parts['TE1'],'pad')), 97)
        for ref,source in read_board('touchpad').items():
            target = self.parts['T'+ref]
            x,y,a = pose(source)
            tx,ty,ta = pose(target)
            self.assertAlmostEqual(tx, x+122)
            self.assertAlmostEqual(ty, 233.5-y)
            self.assertEqual((ta+a)%360, 0)
            side = 'B.Cu' if one(source,'layer')[1]=='F.Cu' else 'F.Cu'
            self.assertEqual(one(target,'layer')[1], side)
            for old,new in zip(many(source,'pad'), many(target,'pad'), strict=True):
                px,py,angle = pose(old)
                nx,ny,rotation = pose(new)
                self.assertEqual((nx,ny,(rotation+angle)%360), (px,-py,0))
                if ref=='E1':
                    # The clipped islands have asymmetric outlines around their anchors.
                    self.assertEqual(one(new,'layers')[1:], ['B.Cu'])
                    self.assertCountEqual(polygon(new), [(u,-v) for u,v in polygon(old)])

    def test_buck_orientation_and_keepouts(self):
        from check import net, pads
        zones = {one(z,'name')[1]: z for z in many(self.board,'zone')}
        for prefix,side,axis in (('L','left',0), ('R','right',1)):
            with self.subTest(side=side):
                coil = self.parts[prefix+'L3']
                self.assertEqual(net(coil,1), side+'/+1V1')
                self.assertEqual(net(coil,2), side+'/VREG_LX')
                # The marked end faces left on LL3 and up on the rotated RL3.
                ends = pads(coil)
                self.assertLess(ends['1'][axis], ends['2'][axis])
                zone = zones[side+' VREG_LX']
                self.assertEqual(one(zone,'layer')[1], 'In1.Cu')
                self.assertEqual(one(one(zone,'keepout'),'copperpour')[1], 'not_allowed')
                points = many(one(one(zone,'polygon'),'pts'),'xy')
                for i in (0,1):
                    bounds = [float(p[i+1]) for p in points]
                    for pad in ends.values():
                        self.assertTrue(min(bounds) < pad[i] < max(bounds))

    def test_buck_rejects_reversed_inductor_and_grounded_feedback(self):
        from check import check_core_supply, read_board
        parts = read_board('left')
        angle = one(parts['L3'],'at')
        angle[3:] = ['180']
        with self.assertRaisesRegex(ValueError, 'L3 dot'):
            check_core_supply('left',parts)
        angle[3:] = ['0']
        fb = next(p for p in many(parts['U1'],'pad') if p[1]=='65')
        one(fb,'net')[1] = 'GND'
        with self.assertRaisesRegex(ValueError, '1V1 connections'):
            check_core_supply('left',parts)

    def test_sensing_and_saw_keepouts(self):
        zones = {one(z,'name')[1]: z for z in many(self.board,'zone')}
        for name,x0,y0,x1,y1 in (('E1 sensing field',176,49.5,218,85.5),
                                 ('Saw kerf and edge clearance',223.5,57,225.5,218)):
            zone = zones[name]
            self.assertCountEqual(one(zone,'layers')[1:], ['F.Cu','In1.Cu','In2.Cu','B.Cu'])
            points = one(one(zone,'polygon'),'pts')
            self.assertCountEqual([(float(x),float(y)) for _,x,y in many(points,'xy')],
                                  [(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
            rules = one(zone,'keepout')
            self.assertEqual(one(rules,'copperpour')[1], 'not_allowed')
            for kind in ('tracks','vias','pads'):
                self.assertEqual(one(rules,kind)[1], 'allowed' if name.startswith('E1') else 'not_allowed')

    def test_saw_guides(self):
        lines = many(self.board,'gr_line')
        guides = [(one(g,'layer')[1],one(g,'start')[1:],one(g,'end')[1:],
                   one(one(g,'stroke'),'width')[1]) for g in lines if one(g,'layer')[1].endswith('.SilkS')]
        self.assertCountEqual(guides, [(layer,['224.5',start],['224.5',end],'0.3')
                                      for layer in ('F.SilkS','B.SilkS')
                                      for start,end in (('58','93'),('100','135.5'),
                                                        ('141','158'),('197.5','217'))])
        # Only the two short ends of the USB support enter the kerf.
        crossings = []
        for line in lines:
            if one(line,'layer')[1]=='Edge.Cuts':
                ends = [tuple(map(float,one(line,p)[1:])) for p in ('start','end')]
                if max(x for x,y in ends)>224 and min(x for x,y in ends)<225:
                    crossings.append(sorted(ends))
        self.assertCountEqual(crossings, [[(224.75,y),(225.75,y)] for y in (140.5,158.5)])


class EconomicTests(unittest.TestCase):
    def test_removable_rail_preserves_placement(self):
        source = cost.ROOT/'right/right.kicad_pcb'
        with TemporaryDirectory() as tmp:
            copy = Path(tmp)/source.name
            copy.write_bytes(source.read_bytes())
            rail.add_rail(copy)
            pcb = load(copy)
            self.assertEqual(jlc.factory_parts('right', pcb), jlc.factory_parts('right', load(source)))
            tabs = [fp for fp in many(pcb, 'footprint') if fp[1].startswith('Keyboard:MouseBites')]
            self.assertEqual(len(tabs), 2)
            for tab in tabs:
                self.assertEqual([p[2] for p in many(tab, 'pad')], ['np_thru_hole']*6)
            with self.assertRaisesRegex(ValueError, 'original straight rear edge'):
                rail.add_rail(copy)

    def test_paste_layers_and_hand_assembly(self):
        pcb = load(cost.ROOT/'left/left.kicad_pcb')
        fitted = jlc.factory_parts('left', pcb)
        self.assertTrue({'U1','D1'} <= fitted.keys())
        self.assertFalse({'SW1','U2','J3','J7'} & fitted.keys())
        diode, _ = fitted['D1']
        one(many(diode,'pad')[0], 'layers').append('B.Paste')
        with self.assertRaisesRegex(ValueError, 'reflow'):
            jlc.factory_parts('left', pcb)

    def test_all_capacitors_are_basic(self):
        prices = cost.read_prices(cost.PRICES)
        for name in cost.BOARDS.values():
            board = load(cost.ROOT/name/(name+'.kicad_pcb'))
            for ref, (_, code) in jlc.factory_parts(name, board).items():
                if ref.startswith('C') and ref[1:].isdigit():
                    self.assertEqual(prices[code]['Library'], 'Basic', f'{name} {ref} {code}')

    def test_separate_and_joined_costs(self):
        prices = cost.read_prices(cost.PRICES)
        orders, joints = cost.demand(prices)
        self.assertEqual([sum(job.values()) for job in orders.values()], [76,124,7])
        self.assertEqual(joints, 723)
        separate = cost.estimate(['L','R','T'], orders, joints, prices)
        merged = cost.estimate(['LRT'], orders, joints, prices)
        self.assertEqual(str(separate['feeders']), '76.75')
        self.assertEqual(str(merged['feeders']), '61.40')
        self.assertLess(merged['parts'], separate['parts'])
        self.assertEqual(separate['smt'], merged['smt'])
        loose, substitutes = cost.loose_parts()
        self.assertEqual(f'{loose:.2f}', '20.33')
        self.assertIn('C5156621', substitutes[0])


if __name__ == '__main__':
    unittest.main()
