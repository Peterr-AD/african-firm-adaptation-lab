"""Writes the addresses of the website and the dashboard into README.md.

    python -m src.site.addresses

`assets/addresses.json` is the only place where an address is typed. As long as
one is not online, the README says so. A test fails if the README is not what
this script writes, so no placeholder can stay in once an address is set.
"""

from __future__ import annotations

import re

from src.dashboard.tables import ROOT
from src.site.build import addresses

README = ROOT / "README.md"
WORDS = {"website": ("Open the website", "not online yet"),
         "dashboard": ("Open the full research dashboard", "not online yet")}


def place(name: str) -> re.Pattern:
    return re.compile(rf"(<!-- address of the {name} -->)(.*?)(<!-- end -->)", re.S)


def fill(text: str, a: dict) -> str:
    for name, (words, not_yet) in WORDS.items():
        here = a[name]
        if here["online"] and not here["address"].startswith("https://"):
            raise ValueError(f"assets/addresses.json says that the {name} is online, but has no address for it")
        value = f"[{words}]({here['address']})" if here["online"] else f"*{not_yet}*"
        text, found = place(name).subn(lambda m: m[1] + value + m[3], text)
        if found != 1:
            raise ValueError(f"README.md has {found} places for the address of the {name}, not one")
    return text


def main() -> None:
    README.write_text(fill(README.read_text(encoding="utf-8"), addresses()), encoding="utf-8", newline="\n")
    for name in WORDS:
        print(f"{name}: {place(name).search(README.read_text(encoding='utf-8'))[2]}")


if __name__ == "__main__":
    main()
