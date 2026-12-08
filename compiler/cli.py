"""python -m compiler.cli spec/examples/portfolio_overview.json  -> print compiled SQL per widget."""
import sys

from .catalog import Catalog
from .compile import compile_spec, load_spec


def main() -> None:
    cat = Catalog()
    for c in compile_spec(cat, load_spec(sys.argv[1])):
        print(f"-- {c.widget_id}\n{c.sql}\n-- params: {c.params}\n-- lineage: {c.lineage}\n")


if __name__ == "__main__":
    main()
