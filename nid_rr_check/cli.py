"""Command line checker for one saved NID line."""

import os
import sys


def check_bytes(data):
    """Return the exit code and output for a saved line."""
    def error(reason):
        return 1, 'error ' + reason + '\n'

    if len(data) > 2048:
        return error('too-large')
    if b'\0' in data:
        return error('bad-encoding')
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return error('bad-encoding')
    # CRLF is one line ending, as is a lone CR or LF.
    line = line.replace('\r\n', '\n').replace('\r', '\n')
    if line.endswith('\n'):
        line = line[:-1]
    if '\n' in line:
        return error('extra-line')

    tokens = []
    token = ''
    for char in line:
        if char in ' \t':
            if token:
                tokens.append(token)
                token = ''
        else:
            token += char
    if token:
        tokens.append(token)
    if tokens and all('A' <= c <= 'Z' or 'a' <= c <= 'z' for c in tokens[0]):
        if tokens[0].lower() != 'nid':
            return error('bad-type')
        tokens.pop(0)
    if len(tokens) != 2 or '(' in line or ')' in line:
        return error('bad-shape')
    preference, node = tokens
    if len(preference) > 5 or not all('0' <= c <= '9' for c in preference):
        return error('bad-preference')
    value = int(preference)
    if value > 65535:
        return error('bad-preference')
    if '::' in node:
        return error('bad-nodeid')
    if len(node) != 19 or any(
        (char != ':' if index in (4, 9, 14) else char not in '0123456789abcdefABCDEF')
        for index, char in enumerate(node)
    ):
        return error('bad-nodeid')
    return 0, 'preference: {}\nnode-id: {}\n'.format(value, node)


def main(args=None):
    if args is None:
        args = sys.argv[1:]
    if len(args) == 1 and args[0] in ('--help', '-h'):
        sys.stdout.write('usage: nid-rr-check <file>\n')
        return 0
    if len(args) != 1 or not args[0] or args[0].startswith('-') or any(c in args[0] for c in '\n\r\0'):
        sys.stderr.write('nid-rr-check: usage error\n')
        return 2
    try:
        fd = os.open(args[0], os.O_RDONLY)
        try:
            data = os.read(fd, 2049)
        finally:
            os.close(fd)
    except OSError:
        sys.stderr.write('nid-rr-check: unreadable\n')
        return 2
    code, output = check_bytes(data)
    sys.stdout.write(output)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
