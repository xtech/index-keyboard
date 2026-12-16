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
import stock


def listing(code='C123', private=False):
    # Neighboring product recommendations can have much higher inventory.
    card = dict(componentCode=code, componentModelEn='part', componentLibraryType='expand',
                componentBrandEn='Test', componentSpecificationEn='0603', overseasStockCount=5,
                initialPrice=0.01, leastPatchNumber=0, lossNumber=0, canPresaleNumber=4)
    detail = dict(componentModelEn='part', componentCode=code, assemblyComponentFlag=private,
                  describe='resistor', preferredComponentFlag=False)
    products = [card, detail, dict(card, componentCode='C999', overseasStockCount=999)]
    data = json.dumps(products)
    return ''.join(f'<script>self.__next_f.push([1,{json.dumps(chunk)}])</script>'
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
                        dict(USD='NaN'), dict(MPN='other')):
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


if __name__ == '__main__':
    unittest.main()
