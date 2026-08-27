# Contributing to RoomRearm

RoomRearm welcomes focused bug reports and small changes that preserve the v0.1 contract.

## Report a problem

Open a GitHub issue with the command, the smallest room JSON that reproduces the behavior, the
actual output, the expected output, your operating system, and `roomrearm --version`. Remove
customer names, access codes, and other private room details first.

## Make a change

1. Install Python 3.11+ and [uv](https://docs.astral.sh/uv/).
2. Run `uv sync --locked --dev`.
3. Add a failing behavior test before changing production logic.
4. Make the smallest change that passes that test.
5. Run `uv run --no-sync python scripts/check.py`.

Pull requests should explain the user-visible behavior and include tests. Runtime dependencies,
network access, hardware control, new input formats, and public schema changes need design
discussion before implementation.
