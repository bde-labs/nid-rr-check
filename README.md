Check one saved NID line for a well-formed preference and node identifier.

[![Checks](https://github.com/bde-labs/nid-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/nid-rr-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly, install, or use the module from a checkout:

```sh
uvx --from git+https://github.com/bde-labs/nid-rr-check nid-rr-check samples/clean.txt
pipx install git+https://github.com/bde-labs/nid-rr-check
python3 -B -m nid_rr_check samples/clean.txt
```

The clean sample prints:

```text
preference: 7
node-id: abcd:ef01:2345:6789
```

## What it checks

The input is one line with an optional NID type, a decimal preference from 0 to 65535, and four groups of four hexadecimal digits. Spaces and tabs separate fields. It reports errors without repeating input values. Exit codes are 0 for valid input, 1 for an invalid line, and 2 for usage or file errors.

## Scope and non-goals

This checks one saved line. It does not rank records, parse IPv6 addresses, or query DNS.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
