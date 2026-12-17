"""Audit fitted components against KiCad and JLCPCB. Offline unless --refresh-stock is used."""

from collections import Counter
import csv
from decimal import Decimal
from io import StringIO
from pathlib import Path

from sexpr import many, one
import stock


BOM = Path(__file__).resolve().parents[2]/'docs'/'bom'
COLUMNS = 'Refs,Value,Footprint,Qty,JLC,MPN'


def csv_text(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def read_placements(board, placed, path):
    with path.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    seen = set()
    demand = Counter()
    for row in rows:
        value, footprint = row['Value'], row['Footprint']
        code, mpn = stock.selection(value, footprint)
        if (row['JLC'], row['MPN']) != (code, mpn):
            raise ValueError(f"{board}: wrong JLC selection for {row['Refs']}")
        refs = row['Refs'].split(',')
        if int(row['Qty']) != len(refs):
            raise ValueError(f"{board}: wrong quantity for {refs}")
        for ref in refs:
            if ref in seen:
                raise ValueError(f'{board}: duplicate {ref}')
            seen.add(ref)
            demand[code] += 1
            if (board, ref) == ('left', 'LCD1'):
                if ref in placed or value != 'HS32B01A' or footprint:
                    raise ValueError('LCD1 must be the hand-fitted HS32B01A display')
                continue
            fp = placed[ref]
            props = {p[1]:p[2] for p in many(fp,'property')}
            if (not stock.orderable(board,ref) or fp[1] != footprint
                    or any(props.get(k)!=row[k] for k in ('Value','JLC','MPN'))):
                raise ValueError(f'{board}: schematic, PCB or selection mismatch at {ref}')
    if board == 'left' and 'LCD1' not in seen:
        raise ValueError('Missing LCD1 in the left BOM')
    for ref,fp in placed.items():
        attr = one(fp,'attr',[])
        excluded = 'dnp' in attr or 'exclude_from_bom' in attr
        if (ref in seen) == excluded or (ref in seen) != (stock.orderable(board,ref) and ref!='J2'):
            raise ValueError(f'{board}: unexpected BOM status for {ref}')
    return rows,demand


def job_quantity(part, counts, sets):
    """Conservative estimate when each board type is assembled separately."""
    minimum, loss = int(part['Minimum']), int(part['Loss'])
    if minimum < 0 or loss < 0:
        raise ValueError(f"{part['JLC']}: invalid minimum or assembly loss")
    return sum(max(minimum, n*sets+loss) for n in counts if n)


def combined(orders):
    """Count installed parts independently of supplier prices and availability."""
    expected = {}
    for code, mpn in stock.selections().values():
        if expected.setdefault(code, mpn) != mpn:
            raise ValueError(f'Conflicting MPN for {code}')
    codes = set().union(*orders.values())
    if codes != set(expected):
        raise ValueError(f'BOM and part selections disagree: {codes ^ set(expected)}')
    result = []
    for code in sorted(codes, key=lambda n: int(n[1:])):
        qty = {name: counts[code] for name, counts in orders.items()}
        result.append(dict(JLC=code, MPN=expected[code], **qty, Qty=sum(qty.values()), URL=stock.url(code)))
    return result


def summarize(orders, records, sets):
    parts = combined(orders)
    codes = {part['JLC'] for part in parts}
    if codes != set(records):
        raise ValueError(f'BOM and stock report disagree: {codes ^ set(records)}. Refresh stock.')
    result = []
    for part in parts:
        code = part['JLC']
        p = records[code]
        if code not in stock.HAND and p.get('PCBA') != 'Economic and Standard':
            raise ValueError(f"{code}: Economic PCBA not confirmed. Check the listing and refresh stock.")
        required = part['Qty']
        available = int(p['Stock'])
        unit = Decimal(p['USD'])
        if p['MPN'] != part['MPN'] or p['URL'] != part['URL'] or not unit.is_finite() or unit <= 0:
            raise ValueError(f'{code}: invalid quote or wrong MPN')
        if available < required*sets:
            raise ValueError(f'{code} {p["MPN"]}: {available} in stock, need {required*sets}')
        # A placement minimum and extra feeder parts can constrain separate
        # board orders even when enough pieces exist for the assembled product.
        allowance = job_quantity(p, (part[b] for b in orders), sets)
        if available < allowance:
            raise ValueError(f'{code}: {available} in stock, separate jobs may need {allowance}')
        if int(p['Presale']) < required*sets:
            print(f'Check {code} at checkout: {available} in stock, pre-sale {p["Presale"]}.')
        result.append(dict(part, USD=p['USD'], SetUSD=f'{unit*required:.4f}',
                           **{key:p[key] for key in ('Stock','Library','PCBA','Minimum','Loss','Presale',
                              'Manufacturer','Package','CheckedUTC')}))
    return sorted(result,key=lambda r:-Decimal(r['SetUSD']))


def verify(boards, reports, export, refresh, sets, *, from_csv=False):
    if sets is not None and sets < 1:
        raise ValueError('Enter at least one set')
    source = BOM if from_csv else reports
    orders, files, hand = {}, {}, []
    for board, placed in boards.items():
        path = board+'.csv'
        rows, orders[board] = read_placements(board, placed, source/path)
        files[BOM/path] = csv_text(rows)
        hand.extend(dict(Board=board, **row) for row in rows if row['JLC'] in stock.HAND)
    parts = combined(orders)
    files[BOM/'combined.csv'] = csv_text(parts)
    files[BOM/'hand.csv'] = csv_text(hand)
    for target, data in files.items():
        if export:
            target.write_text(data, encoding='utf-8')
        elif target.read_text(encoding='utf-8') != data:
            raise ValueError(f'{target} is stale. Use --export after checking the design.')
    print(f"{len(parts)} part numbers, {sum(row['Qty'] for row in parts)} installed items per keyboard.")
    if refresh or sets is not None:
        check_stock(orders, reports/'stock.csv', refresh, sets or 1)


def check_stock(orders, report, refresh, sets):
    if refresh:
        records = stock.fetch(set().union(*orders.values()))
    else:
        if not report.is_file():
            raise ValueError('No local stock report. Run with --refresh-stock first.')
        with report.open(encoding='utf-8') as f:
            records = {row['JLC']:row for row in csv.DictReader(f)}
        print(f'Using local prices and stock from {report}. Check CheckedUTC before ordering.')
    summary = summarize(orders, records, sets)
    if refresh:
        report.write_text(csv_text(summary), encoding='utf-8')
        print(f'Saved stock report to {report}')
    total = sum(Decimal(row['SetUSD']) for row in summary)
    budget = sum(Decimal(row['USD'])*job_quantity(row, (row[b] for b in orders), sets)
                 for row in summary)
    print(f'{len(summary)} JLC parts verified for {sets} set(s), '
          f'first-tier component cost ${total:.4f} per set before assembly.')
    print(f'All-item comparison for {sets} set(s) including hand parts, with separate jobs, '
          f'minimums and feeder loss: ${budget:.4f} before price breaks and fees.')
    print('Run keyboard/tools/cost.py with --prices build/checks/stock.csv for the one-keyboard estimate.')
