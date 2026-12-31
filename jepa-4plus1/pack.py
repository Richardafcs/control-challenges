"""Drop comments, empty lines and extra indentation, without changing the AST."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def compact(source):
    lines = ['# Based on Copula Lab (MIT), see LICENSE.']
    for line in source.splitlines():
        text = line.strip()
        if text and not text.startswith('#'):
            indent = (len(line) - len(line.lstrip())) // 4
            lines.append(' ' * indent + text)
    packed = '\n'.join(lines) + '\n'
    if ast.dump(ast.parse(source)) != ast.dump(ast.parse(packed)):
        raise ValueError('AST changed during compaction')
    if len(packed.encode('utf-8')) > 5000:
        raise ValueError('over budget')
    return packed.encode('utf-8')


if __name__ == '__main__':
    data = compact((ROOT/'policy_readable.py').read_text('utf-8'))
    (ROOT/'sim/policy.py').write_bytes(data)
    print(len(data), 'bytes')
