"""Read the public JLCPCB listing for each exact C-number. No board files leave the machine."""

from datetime import datetime, timezone
from decimal import Decimal
import csv
import json
from functools import cache
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


# The hand assembly list is for one keyboard, even when two get reflowed.
# Only exempt known parts with accessible terminals. Keep 0402/0603,
# fine-pitch, bottom-terminated ICs, the crystals and USB-C in the machine job.
HAND = {
    'C41430893', 'C19632786',             # underside sockets and display
    'C492409', 'C46971099', 'C364093',     # through-hole strips and coils
    'C202388', 'C512395',                 # service and click switches
    'C2936637', 'C110921',                # 2512 ballast and SOD-123F rectifier
    'C189896', 'C22439000',               # 1.25 mm JST GH and 1.27 mm SOIC flash
}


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
    # Library status and allowed assembly service are independent. The
    # service appears in the listing's rendered specification table.
    service = re.search(r'>PCBA Type</dt>\s*<dd[^>]*>(.*?)</dd>', html, re.S)
    pcba = re.sub(r'<[^>]+>', '', service[1]).strip() if service else 'Unknown'
    return dict(JLC=code, MPN=card['componentModelEn'], Manufacturer=card['componentBrandEn'],
                Package=card['componentSpecificationEn'], Library=kind, PCBA=pcba,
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
            if isinstance(error, HTTPError) and error.code == 429:
                delay = error.headers.get('Retry-After', '')
                time.sleep(int(delay) if delay.isdigit() else 30)
            else:
                time.sleep(2**attempt)


def fetch(codes):
    # Concurrent requests for a whole BOM trigger supplier rate limiting.
    records = {}
    for code in sorted(set(codes)):
        if records:
            time.sleep(2)
        records[code] = lookup(code)
    return records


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
