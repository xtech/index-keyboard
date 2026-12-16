"""Small KiCad S-expression reader and writer preserving quoted atoms."""

import json
import re
from pathlib import Path


class Q(str):
    """String to be quoted on output."""


_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')


def parse(text):
    stack = [[]]
    for match in _TOKEN.finditer(text):
        atom = match.group()
        if atom == '(':
            stack.append([])
        elif atom == ')':
            item = stack.pop()
            stack[-1].append(item)
        elif atom.startswith('"'):
            stack[-1].append(Q(json.loads(atom, strict=False)))
        else:
            stack[-1].append(atom)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError('Expected one complete KiCad expression')
    return stack[0][0]


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def many(data, tag):
    return [v for v in data if isinstance(v, list) and v and v[0] == tag]


def one(data, tag, default=None):
    return next((v for v in data if isinstance(v, list) and v and v[0] == tag), default)


def dump(expr, level=0):
    if isinstance(expr, Q):
        return json.dumps(expr, ensure_ascii=False)
    if isinstance(expr, float):
        return f'{expr:.7f}'.rstrip('0').rstrip('.') if abs(expr) > 5e-8 else '0'
    if not isinstance(expr, (list, tuple)):
        return str(expr)
    fields = [dump(value, level + 1) for value in expr]
    if sum(map(len, fields)) + len(fields) + level * 2 < 105:
        return '(' + ' '.join(fields) + ')'
    indent = '\n' + '\t' * (level + 1)
    return '(' + ''.join((indent if isinstance(value, (list, tuple)) else ' ' if i else '') + fields[i]
                         for i, value in enumerate(expr)) + '\n' + '\t' * level + ')'
