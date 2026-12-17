"""Estimate the cash outlay for one finished INDEX keyboard. See docs/bom/cost.md."""

import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

import bom
import jlc
from pcb import ROOT
from sexpr import load, many
import stock


PRICES = bom.BOM/'prices-2026-12-17.csv'
LOOSE = bom.BOM/'loose-2026-12-17.csv'
ASSEMBLED = 2
BOARDS = {'L': 'left', 'R': 'right', 'T': 'touchpad'}
# JLC public Web Price for five copies per job. LRT now includes the flipped
# touchpad on a 320 × 194.5 mm board. LR compares the old 320 × 188 mm outline.
FOUR_LAYER = {'L': '46.90', 'R': '51.90', 'T': '13.10', 'LR': '68.60', 'LRT': '70.00'}
# The historical LRT was a hypothetical 306 × 196 mm rectangle.
HISTORICAL_TWO_LAYER = {'L': '18.40', 'R': '22.30', 'T': '5.20', 'LR': '35.50',
                        'LT': '23.20', 'RT': '27.10', 'LRT': '35.40'}
# Leadless packages for a planning allowance. Checkout decides actual coverage.
XRAY = {'L': {'U1','U3','U6'}, 'R': {'U1','U6','U7','U8','MIC1','MIC2'}, 'T': {'U1'}}


def read_prices(path):
    with path.open(encoding='utf-8-sig') as file:
        rows = list(csv.DictReader(file))
    prices = {row['JLC']: row for row in rows}
    if len(prices) != len(rows):
        raise ValueError(f'{path}: duplicate part number')
    return prices


def demand(prices):
    orders, joints = {}, 0
    for key, board in BOARDS.items():
        pcb = load(ROOT/board/(board+'.kicad_pcb'))
        fitted = jlc.factory_parts(board, pcb)
        if not XRAY[key].issubset(fitted):
            raise ValueError(f'{board}: review inspection allowance')
        orders[key] = Counter(code for _, code in fitted.values())
        joints += sum(1 for fp, _ in fitted.values() for pad in many(fp, 'pad')
                      if pad[1] and pad[2]=='smd')
    combined = read_prices(bom.BOM/'combined.csv')
    if set(prices) != set(combined) or set(combined) != stock.HAND.union(*orders.values()):
        raise ValueError('Update prices and assembly lists for this BOM')
    for code, part in combined.items():
        row = prices[code]
        if part['MPN'] != row['MPN']:
            raise ValueError(f'{code}: MPN mismatch')
        if code in stock.HAND:
            continue
        if row['PCBA'] != 'Economic and Standard' or row['Library'] not in ('Basic','Preferred','Extended'):
            raise ValueError(f'{code}: check assembly eligibility and feeder fee')
        if not Decimal(row['USD']).is_finite() or Decimal(row['USD']) <= 0:
            raise ValueError(f'{code}: invalid unit price')
        for key, name in BOARDS.items():
            if orders[key][code] != int(part[name]):
                raise ValueError(f'{code}: {name} demand changed')
    return orders, joints


def loose_parts():
    loose = read_prices(LOOSE)
    combined = read_prices(bom.BOM/'combined.csv')
    if set(loose) != stock.HAND:
        raise ValueError('Update loose part prices')
    subtotal, substitutes = Decimal(0), []
    for code, row in loose.items():
        qty = int(row['Buy'])
        if qty < int(combined[code]['Qty']):
            raise ValueError(f'{code}: order more loose parts')
        if row['Substitute']:
            substitutes.append(f"{code} uses {row['Substitute']}")
        subtotal += qty*Decimal(row['USD'])
    return subtotal, substitutes


def estimate(jobs, orders, joints, prices, bare=FOUR_LAYER):
    """Charge each feeder, minimum and loss once per distinct code per job."""
    if sorted(''.join(jobs)) != sorted(orders):
        raise ValueError('Each design must be counted once')
    parts, loads, inspection = Decimal(0), 0, Decimal(0)
    for job in jobs:
        counts = sum((orders[key] for key in job), Counter())
        for code, count in counts.items():
            row = prices[code]
            loads += row['Library']=='Extended'
            parts += Decimal(row['USD'])*bom.job_quantity(row, [count], ASSEMBLED)
        devices = ASSEMBLED*sum(len(XRAY[key]) for key in job)
        inspection += devices*Decimal('1.64' if devices<=10 else '0.82')
    return dict(bare=sum(Decimal(bare[job]) for job in jobs),
                setup=len(jobs)*Decimal('9.71'), feeders=loads*Decimal('3.07'),
                parts=parts, smt=joints*ASSEMBLED*Decimal('0.0016'), xray=inspection)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prices', type=Path, default=PRICES, help='JLC price snapshot or stock.csv')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--historical-2layer', action='store_true',
                         help='reproduce the former two-layer layout study')
    options.add_argument('--joined-bare', metavar='USD',
                         help='replace the four-layer fabrication total for five joined boards')
    args = parser.parse_args()
    if args.historical_2layer:
        bare = HISTORICAL_TWO_LAYER
        scenarios = ('L R T', 'LR T', 'LT R', 'L RT', 'LRT')
        print('Historical two-layer study only. LRT was a hypothetical 306 × 196 mm rectangle.')
    else:
        bare = FOUR_LAYER.copy()
        if args.joined_bare is not None:
            try:
                quote = Decimal(args.joined_bare)
            except InvalidOperation:
                parser.error('--joined-bare requires a USD amount')
            if not quote.is_finite() or quote < 0:
                parser.error('--joined-bare requires a nonnegative finite USD amount')
            bare['LRT'] = quote
        scenarios = ('L R T', 'LR T', 'LRT')
        print('Four layers. LRT is the 320 × 194.5 mm joined board with top-side assembly.')
        print('LR T compares the previous 320 × 188 mm outline with a separate touchpad.')
    prices = read_prices(args.prices)
    orders, joints = demand(prices)
    loose, substitutes = loose_parts()
    print(f'USD, five bare and {ASSEMBLED} reflowed per job, one hand kit. JLC prices from {args.prices}')
    for key, counts in orders.items():
        basic = sum(qty for code, qty in counts.items() if prices[code]['Library']=='Basic')
        loads = sum(prices[code]['Library']=='Extended' for code in counts)
        print(f'{key} {BOARDS[key]}: {basic}/{sum(counts.values())} Basic placements, {loads} Extended feeders')
    print(f'Loose parts ${loose:.2f}. {", ".join(substitutes)}. Excludes freight, tax and extras.')
    print('Jobs      Bare   Setup Feeders   Parts     SMT   X-ray     JLC  +loose   Saved')
    base = None
    for jobs in scenarios:
        fees = estimate(jobs.split(), orders, joints, prices, bare)
        total = sum(fees.values())
        if base is None:
            base = total
        print(f'{jobs:6}', *(f'{n:7.2f}' for n in (*fees.values(), total, total+loose, base-total)))
    print('Joined jobs assume single-PCB pricing and pooled parts. Confirm classification with JLCPCB.')
    print('X-ray is an allowance. Cutting and any added design fees are excluded.')


if __name__ == '__main__':
    main()
