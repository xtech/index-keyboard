"""One physical key per cell with independent anti-ghosting diodes."""

from geometry import MX, DIODE, MATRIX_COUNT, holes


def draw_matrix(sheet):
    s = sheet
    count = MATRIX_COUNT
    s.text(f"01    Scan matrix    /    {count} positions", (25.4, 22.86), 2.54, True)
    s.text("Pull columns high. Drive one row low at a time and leave the other rows high impedance.",
           (25.4, 30.48), 1.524)
    s.text("OUTER", (58.42, 40.64), 1.27, True)
    s.text("INNER", (320.04, 40.64), 1.27, True)
    for col in range(6):
        x = 58.42 + col * 50.8
        s.hlabel(f'COL{col}', (x, 50.8), 90)
        last_row = (count - 1 - col) // 6
        s.wire((x, 50.8), (x, 63.5 + last_row * 35.56))
    for row in range(5):
        y = 63.5 + row * 35.56
        s.hlabel(f'ROW{row}', (33.02, y + 20.32), 180)
        columns = min(6, count - 6 * row)
        s.wire((33.02, y + 20.32), (58.42 + (columns - 1) * 50.8 + 22.86, y + 20.32))
        for col in range(columns):
            n = row * 6 + col + 1
            x = 58.42 + col * 50.8
            sw = s.part('Switch:SW_Push', f'SW{n}', 'MX', MX, x + 12.7, y,
                        ref_at=(x + 12.7, y - 7.62), value_at=(x + 12.7, y - 5.08))
            d = s.part('Device:D', f'D{n}', '1N4148W', DIODE, x + 22.86, y + 10.16, 90,
                       ref_at=(x + 31.75, y + 8.89, 'center'), value_at=(x + 31.75, y + 11.43, 'center'))
            s.wire((x, y), sw['1'])
            s.wire(sw['2'], (x + 22.86, y), d['2'])
            s.wire(d['1'], (x + 22.86, y + 20.32))
    legend = 316.23
    wide = 'Space' if s.side == 'right' else 'Nav'
    labels = [('SW25–28', 'Bottom row   /   1u'), ('SW29', wide+'   /   1.75u')]
    for i, (ref, function) in enumerate(labels):
        y = 205.74 + 6.35 * i
        s.text(ref, (legend, y), 1.524, True)
        s.text(function, (legend + 13.97, y), 1.524, True)
    s.text('02    Mounting holes    /    Unplated', (25.4, 243.84), 1.778, True)
    # H1–9 mount the board. H10–12 secure the left LCD or the right motor.
    # H13–16 are shown with the trackpad interface.
    if s.side == 'left':
        s.text('H2 and H10–12   /   TFT supports', (148.59, 243.84), 1.524, True)
    mounts = [n for n in range(1, len(holes(s.side)) + 1) if n not in (13,14,15,16)]
    for i, n in enumerate(mounts):
        x = 30.48 + i * 17.78
        motor = s.side == 'right' and 10 <= n <= 12
        s.part('Mechanical:MountingHole', f'H{n}', 'M1.6' if motor else 'M2',
               'Keyboard:Motor_M1.6' if motor else 'MountingHole:MountingHole_2.2mm_M2',
               x, 256.54, ref_at=(x, 262.89), value_at=(x, 265.43))
