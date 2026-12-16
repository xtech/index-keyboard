"""Read the public JLCPCB listing for each exact C-number. No board files leave the machine."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
import csv
import json
from functools import cache
from pathlib import Path
import re
import time
from urllib.error import URLError
from urllib.request import urlopen


def url(code):
    if not re.fullmatch(r'C[1-9][0-9]+', code):
        raise ValueError(f'Invalid JLC number {code!r}')
    return 'https://jlcpcb.com/partdetail/' + code


def parse(code, html):
    # The Next.js page splits its JSON records across script boundaries.
    # Only use the main listing. The same page includes unrelated recommendations.
    chunks = re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)</script>', html)
    data = ''.join(map(json.loads, chunks))
    card = details = None
    decoder = json.JSONDecoder()
    for hit in re.finditer(r'\{"component(?:Code|ModelEn)":', data):
        obj, _ = decoder.raw_decode(data, hit.start())
        if obj.get('componentCode') != code:
            continue
        if 'overseasStockCount' in obj:
            card = obj
        if 'assemblyComponentFlag' in obj and 'describe' in obj:
            details = obj
    if not card or not details or card['componentModelEn'] != details['componentModelEn']:
        raise ValueError(f'{code}: no matching JLCPCB listing')
    family = card['componentLibraryType']
    if details['assemblyComponentFlag'] or card['componentBrandEn'].lower() == 'jlcpcb assembly':
        raise ValueError(f'{code}: private assembly part')
    if family not in ('base','expand'):
        raise ValueError(f'{code}: unexpected library class {family}')
    kind = ('Basic' if family == 'base' else
            'Preferred' if details['preferredComponentFlag'] is True else 'Extended')
    return dict(JLC=code, MPN=card['componentModelEn'], Manufacturer=card['componentBrandEn'],
                Package=card['componentSpecificationEn'], Library=kind,
                Stock=int(card['overseasStockCount']), USD=str(Decimal(str(card['initialPrice']))),
                Minimum=int(card['leastPatchNumber']), Loss=int(card['lossNumber']),
                Presale=int(card['canPresaleNumber']),
                CheckedUTC=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                URL=url(code))


def lookup(code):
    for attempt in range(3):
        try:
            with urlopen(url(code), timeout=30) as response:
                return parse(code, response.read().decode())
        except (URLError,TimeoutError) as error:
            if attempt==2:
                raise RuntimeError(f'{code}: stock lookup failed') from error
            time.sleep(2**attempt)


def fetch(codes):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return {part['JLC']:part for part in pool.map(lookup,sorted(set(codes)))}


@cache
def selections():
    """Only approve an exact combination of electrical value and physical land pattern."""
    result = {}
    with (Path(__file__).resolve().parents[1]/'parts.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            key = row['Value'],row['Footprint']
            if key in result or not row['MPN']:
                raise ValueError(f'Bad or duplicate selection {key}')
            url(row['JLC'])
            result[key] = row['JLC'],row['MPN']
    return result


def selection(value, footprint):
    try:
        return selections()[value,footprint]
    except KeyError:
        raise ValueError(f'No approved JLC selection for {value} on {footprint}') from None


def orderable(board, ref):
    """Exclude holes, motor wire lands, printed electrodes and the upper end of J8."""
    return not (ref.startswith('H') or (board,ref) in
                {('right','J6'), ('touchpad','E1'), ('touchpad','J1')})
