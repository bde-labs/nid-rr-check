import os
import subprocess
import sys
import unittest

from cases import CASES
from nid_rr_check.cli import check_bytes, main


class Entry:
    def __init__(self, name, symlink=False, directory=False):
        self.name = name
        self.symlink = symlink
        self.directory = directory

    def is_symlink(self):
        return self.symlink

    def is_dir(self, follow_symlinks=False):
        return self.directory


def entry_action(entry):
    if entry.is_symlink():
        raise ValueError('symlink')
    if entry.name == '.git' and entry.is_dir(follow_symlinks=False):
        return 'skip'
    if entry.name == '__pycache__':
        raise ValueError('cache')
    return 'visit'


def walk(path):
    with os.scandir(path) as entries:
        for entry in entries:
            if entry_action(entry) == 'skip':
                continue
            if entry.is_dir(follow_symlinks=False):
                walk(entry.path)
            else:
                with open(entry.path, 'rb') as file:
                    data = file.read()
                if b'\0' in data:
                    raise ValueError('NUL byte')
                data.decode('utf-8')


def run_module(module, args, env=None):
    return subprocess.run([sys.executable, '-B', '-m', module] + args,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


class Tests(unittest.TestCase):
    def test_file_cases(self):
        for name, code, stdout, stderr in CASES:
            with self.subTest(name=name):
                result = run_module('nid_rr_check', ['samples/cases/' + name + '.txt'])
                self.assertEqual((result.returncode, result.stdout, result.stderr), (code, stdout, stderr))

    def test_memory_cases(self):
        clean = b'preference: 7\nnode-id: abcd:ef01:2345:6789\n'
        cases = [
            ('too-large', b'A' * 2049, 1, b'error too-large\n'),
            ('exact-cap', b'A' * 2048, 1, b'error bad-type\n'),
            ('nul-byte', b'7 abcd:ef01:2345:6789\0\n', 1, b'error bad-encoding\n'),
            ('bad-utf8', bytes([255, 10]), 1, b'error bad-encoding\n'),
            ('vt-glued', b'7\x0babcd:ef01:2345:6789\n', 1, b'error bad-shape\n'),
            ('ff-glued', b'7\x0cabcd:ef01:2345:6789\n', 1, b'error bad-shape\n'),
            ('u2028-glued', ('7' + chr(0x2028) + 'abcd:ef01:2345:6789\n').encode(), 1, b'error bad-shape\n'),
            ('crlf', b'NID 7 abcd:ef01:2345:6789\r\n', 0, clean),
            ('lone-cr', b'NID 7 abcd:ef01:2345:6789\r', 0, clean),
            ('mid-cr', b'NID 7\r abcd:ef01:2345:6789\n', 1, b'error extra-line\n'),
        ]
        for name, data, code, output in cases:
            with self.subTest(name=name):
                actual_code, actual_output = check_bytes(data)
                self.assertEqual((actual_code, actual_output.encode()), (code, output))

    def test_cli_cases(self):
        for name, args, env, code, stdout, stderr in [
            ('help-long-40', ['--help'], {'COLUMNS': '40'}, 0, b'usage: nid-rr-check <file>\n', b''),
            ('help-long-80', ['--help'], {'COLUMNS': '80'}, 0, b'usage: nid-rr-check <file>\n', b''),
            ('help-short', ['-h'], None, 0, b'usage: nid-rr-check <file>\n', b''),
            ('usage-none', [], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-two', ['a', 'b'], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-unknown', ['--unknown'], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-empty', [''], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-dash', ['-'], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-newline', ['x\ny'], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('usage-cr', ['x\ry'], None, 2, b'', b'nid-rr-check: usage error\n'),
            ('unreadable-missing', ['samples/missing-file'], None, 2, b'', b'nid-rr-check: unreadable\n'),
            ('unreadable-dir', ['samples'], None, 2, b'', b'nid-rr-check: unreadable\n'),
        ]:
            with self.subTest(name=name):
                result = run_module('nid_rr_check', args, env)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (code, stdout, stderr))

    def test_usage_nul(self):
        class Capture:
            def __init__(self):
                self.text = ''
            def write(self, text):
                self.text += text
        stdout, stderr = Capture(), Capture()
        old_out, old_err = sys.stdout, sys.stderr
        try:
            sys.stdout, sys.stderr = stdout, stderr
            code = main(['x\0y'])
        finally:
            sys.stdout, sys.stderr = old_out, old_err
        self.assertEqual((code, stdout.text, stderr.text), (2, '', 'nid-rr-check: usage error\n'))

    def test_modules(self):
        for name, path, code, output in [
            ('module-clean', 'samples/clean.txt', 0, b'preference: 7\nnode-id: abcd:ef01:2345:6789\n'),
            ('module-failing', 'samples/failing.txt', 1, b'error bad-nodeid\n'),
        ]:
            for module in ('nid_rr_check', 'nid_rr_check.cli'):
                with self.subTest(name=name, module=module):
                    result = run_module(module, [path])
                    self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, b''))

    def test_walk_git_dir(self):
        self.assertEqual(entry_action(Entry('.git', directory=True)), 'skip')

    def test_walk_git_symlink(self):
        with self.assertRaises(ValueError):
            entry_action(Entry('.git', symlink=True))


walk('.')
