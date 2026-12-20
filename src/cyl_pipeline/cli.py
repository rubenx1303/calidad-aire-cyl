"""Punto de entrada: `cyl backfill | ingest | transform | daily`."""

import argparse
import sys

from . import ingest, transform


def main() -> None:
    p = argparse.ArgumentParser(prog="cyl", description="Pipeline de calidad del aire y clima de Castilla y León")
    p.add_argument("comando", choices=["backfill", "ingest", "transform", "daily"],
                   help="backfill: histórico completo | ingest: solo bronce de hoy | "
                        "transform: dbt build (plata, oro y tests) | daily: ingest + transform")
    a = p.parse_args()

    if a.comando == "backfill":
        ingest.run_backfill()
    elif a.comando in ("ingest", "daily"):
        ingest.run_daily()

    ok = True
    if a.comando in ("backfill", "transform", "daily"):
        ok = transform.build()

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
