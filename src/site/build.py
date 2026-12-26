"""Builds the website: its numbers from the tables, then the finished folder.

    python -m src.site.build            # writes site/data.js and outputs/site/
    python -m src.site.build --serve    # the same, and shows it at http://localhost:8000
    python -m src.site.build --games    # plays the game again: reports/tables/site_game.csv

`site/` holds the source. It is plain HTML, CSS and JavaScript without a
framework. `site/data.js` is written here and committed; a test fails if it is
not what this script writes. The numbers inside the text of `index.html` are
checked against their tables (`src/checks/claims_website.py`).

The finished folder has the paper and the summary beside the page. The
addresses of the website, the dashboard and the repository come from
`assets/addresses.json`, for the website, the dashboard and the README.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

from src.dashboard.tables import APP_DATA, ROOT, TABLES

SITE = ROOT / "site"
OUT = ROOT / "outputs" / "site"
ADDRESSES = ROOT / "assets" / "addresses.json"
GAME_TABLE = TABLES / "site_game.csv"
PDFS = ("paper", "summary")
SEED = 12110                       # the main scoring seed of the thresholds and of all 800 settings
NOISE = 0.10
CARD = re.compile(r"\s*<!-- dashboard:.*?-->(.*?)<!-- /dashboard -->", re.S)


# --------------------------------------------------------------- the numbers

def _app(name: str) -> pd.DataFrame:
    return pd.read_csv(APP_DATA / f"{name}.csv")


def _js(value) -> str:
    """JSON with spaces, and names without quotes where JavaScript allows it."""
    return re.sub(r'"([A-Za-z_]\w*)":', r"\1:", json.dumps(value, ensure_ascii=False)) \
        .replace("{", "{ ").replace("}", " }")


def points(x: float, digits: int = 2) -> float:
    """A share of the best possible performance, in points."""
    return round(100 * float(x), digits) + 0.0


def gains() -> tuple[dict, float]:
    """Finding 1: one case. The gain of a second look by r, and of asking for a clear gain."""
    t = _app("bar_gains")
    t = t[(t["seed"] == SEED) & (t["structure"] == "random") & (t["k"] == 4) & (t["attention"] == 4)
          & (t["sigma"] == NOISE)]
    twice = t[t["firm"] == "second look"].set_index("r")["diff"]
    clear = t[t["firm"] == "tuned bar"]["diff"].unique()
    assert len(clear) == 1                                   # it does not depend on r
    return {f"{r:.1f}": points(v) for r, v in twice.items()}, points(clear[0])


def search() -> dict:
    """Finding 2: conditions won by head office, by the units, by neither, and all."""
    t = _app("bar_who_searches")
    t = t[(t["seed"] == SEED) & (t["version"] == "tuned")].set_index("links")
    return {k: [int(t.loc[k, c]) for c in ("head", "units", "neither", "conditions")]
            for k in ("none", "few", "many")}


def decide() -> dict:
    """Finding 3: how often each design is best."""
    t = _app("bar_who_decides")
    t = t[(t["seed"] == SEED) & (t["group"] == "all")]
    return {v: {d: int(w) for d, w in t[t["version"] == v].set_index("design")["wins"].items()}
            for v in ("none", "tuned")}


def advice() -> dict:
    """Finding 4: the lead of advice by the manager's noise, with its 95% interval."""
    t = _app("bar_advice_or_joint")
    t = t[(t["seed"] == SEED) & (t["group"] == "all")].sort_values("noise_low")
    return {v: [[points(r[c]) for c in ("diff", "lo", "hi")] for _, r in t[t["version"] == v].iterrows()]
            for v in ("none", "tuned")}


def countries() -> list:
    t = pd.read_csv(ROOT / "data" / "processed" / "institutional_index.csv").sort_values("country_name")
    parts = ("infrastructure", "finance", "digital", "friction", "turbulence")
    return [[r["country_name"], *(round(float(r[c]), 2) + 0.0 for c in parts)] for _, r in t.iterrows()]


def predictions() -> tuple[int, int]:
    """The predictions made without a prototype: held, failed (a prediction holds on both seeds)."""
    held = failed = 0
    for name in ("all_settings", "objections", "equal_looks"):
        t = pd.read_csv(TABLES / f"{name}.csv", low_memory=False)
        t = t[t["table"] == "verdicts"]
        for _, own in t.groupby("prediction")["supported"]:
            good = set(own.astype(str)) == {"True"}
            held, failed = held + good, failed + (not good)
    return held, failed


def game() -> dict:
    t = pd.read_csv(GAME_TABLE).set_index("item")["value"]
    return {"games": int(t["games"]), "any": round(t["any"], 1), "clear": round(t["clear"], 1)}


def data_js() -> str:
    fresh, clear = gains()
    held, failed = predictions()
    who, lead = decide(), advice()
    rows = ",\n    ".join
    return f"""// Written by `python -m src.site.build`. Do not edit by hand.
// Every number the page shows from the study, with its table and its seed.
const DATA = {{
  // app/data/bar_gains.csv, seed {SEED}: random links, K = 4, 4 options, noise {NOISE:.2f}, in points
  fresh: {_js(fresh)}, clear: {clear},
  // app/data/bar_who_searches.csv, seed {SEED}, suitable thresholds: head office, units, neither, conditions
  search: {_js(search())},
  // app/data/bar_who_decides.csv, seed {SEED}, 800 settings: how often each design is best
  decide: {{
    {rows(f"{v}: {_js(who[v])}" for v in who)}
  }},
  // app/data/bar_advice_or_joint.csv, seed {SEED}: lead of advice in points, with its 95% interval
  advice: {{
    {rows(f"{v}: {_js(lead[v])}" for v in lead)}
  }},
  // data/processed/institutional_index.csv (no seed): infrastructure, finance, digital, friction, turbulence
  countries: {_js(countries())},
  // reports/tables/all_settings.csv (seeds 12110, 12111), objections.csv (14110, 14111),
  // equal_looks.csv (15110, 15111): predictions written without a prototype
  held: {held}, failed: {failed},
  // reports/tables/site_game.csv, seeds 1 to {game()["games"]}: average end of the game (src/site/play_games.js)
  game: {_js(game())}
}};
"""


def play_games() -> str:
    """The table of the game's averages, played by Node with the website's own engine."""
    return subprocess.run(["node", str(ROOT / "src" / "site" / "play_games.js")], capture_output=True,
                          text=True, check=True).stdout


# ------------------------------------------------------- the finished folder

def addresses() -> dict:
    return json.loads(ADDRESSES.read_text(encoding="utf-8"))


def base_path(address: str) -> str:
    return urlsplit(address).path or "/"


def fill(text: str, a: dict, base: str, dashboard: str) -> str:
    """Puts the addresses into a page. The card of the dashboard stays only if it has one."""
    text = CARD.sub(lambda m: "\n    " + m[1] if dashboard else "", text)
    for name, value in (("repository", a["repository"]), ("website", a["website"]["address"]),
                        ("dashboard", dashboard), ("base", base)):
        text = text.replace(f"%{name}%", value)
    return text


def build(out: Path = OUT, base: str | None = None, as_if_online: bool = False) -> Path:
    """The finished website in `out`. `base`: the folder it is served under."""
    a = addresses()
    dash = a["dashboard"]
    dashboard = dash["address"] if dash["online"] else dash["local"] if as_if_online else ""
    base = base or base_path(a["website"]["address"])
    files = {f.relative_to(SITE): f for f in SITE.rglob("*") if f.is_file()} \
        | {Path(f"{name}.pdf"): ROOT / "reports" / f"{name}.pdf" for name in PDFS}
    # File by file: deleting whole folders fails where a program that syncs files holds them.
    for old in [f for f in out.rglob("*") if f.is_file() and f.relative_to(out) not in files]:
        old.unlink()
    for name, source in files.items():
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        if source.suffix == ".html":
            (out / name).write_text(fill(source.read_text(encoding="utf-8"), a, base, dashboard),
                                    encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(source, out / name)
    (out / ".nojekyll").touch()                              # GitHub Pages: serve the files as they are
    return out


# ------------------------------------------------------------- the local view

class Handler(SimpleHTTPRequestHandler):
    """Serves a folder under a base path, with the website's own 404 page."""

    def __init__(self, *args, base: str = "/", quiet: bool = False, **kwargs):
        self.base, self.quiet = base, quiet
        super().__init__(*args, **kwargs)

    def translate_path(self, path: str) -> str:
        inside = path.startswith(self.base)
        return super().translate_path("/" + path[len(self.base):] if inside else "/no-such-page")

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_error(self, code, message=None, explain=None) -> None:
        page = Path(self.directory) / "404.html"
        if code != 404 or not page.exists():
            return super().send_error(code, message, explain)
        body = page.read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, *args) -> None:
        if not self.quiet:
            super().log_message(*args)


def server(folder: Path, port: int = 0, base: str = "/", quiet: bool = True) -> ThreadingHTTPServer:
    """Port 0: any free port. Only this computer can open it."""
    return ThreadingHTTPServer(("127.0.0.1", port),
                               partial(Handler, directory=str(folder), base=base, quiet=quiet))


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("--serve", action="store_true", help="show the website on this computer")
    ask.add_argument("--port", type=int, default=8000)
    ask.add_argument("--games", action="store_true", help="play the game again and write its table")
    ask.add_argument("--as-if-online", action="store_true",
                     help="with the card of the dashboard, also if the dashboard is not online")
    chosen = ask.parse_args()
    if chosen.games:
        GAME_TABLE.write_text(play_games(), encoding="utf-8", newline="\n")
    (SITE / "data.js").write_text(data_js(), encoding="utf-8", newline="\n")
    out = build(base="/" if chosen.serve else None, as_if_online=chosen.as_if_online)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"Built {out.relative_to(ROOT).as_posix()}/ ({size / 1e6:.1f} MB)")
    if chosen.serve:
        with server(out, chosen.port) as running:
            print(f"The website: http://localhost:{chosen.port}   (stop with Ctrl+C)", flush=True)
            try:
                running.serve_forever()
            except KeyboardInterrupt:
                print("Stopped.")


if __name__ == "__main__":
    main()
