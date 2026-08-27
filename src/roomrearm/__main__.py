"""Allow ``python -m roomrearm`` to use the installed CLI contract."""

from roomrearm.cli import main

raise SystemExit(main())
