"""The README, the workflow for GitHub Pages and the addresses."""

import json
import re
from pathlib import Path

import pytest

from src.site import addresses, build

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
A = build.addresses()


def online(website="https://a.example/lab/", dashboard="https://b.example"):
    return {"website": {"address": website, "online": True}, "dashboard": {"address": dashboard, "online": True}}


def test_the_readme_has_the_addresses_that_are_online_and_no_placeholder_for_them():
    assert addresses.fill(README, A) == README, "run python -m src.site.addresses"
    for name in ("website", "dashboard"):
        assert ("not online yet" in addresses.place(name).search(README)[2]) != A[name]["online"]
    full = addresses.fill(README, online())
    assert "not online yet" not in full and "](https://a.example/lab/)" in full and "](https://b.example)" in full
    assert addresses.fill(full, A) == README


def test_github_formats_every_line_with_an_address():
    """A line that starts with a comment is shown as it is typed, and its link cannot be clicked."""
    assert [line for line in README.splitlines() if line.lstrip(" -*").startswith("<!--")] == []
    for name in ("website", "dashboard"):
        assert re.search(rf"^.*\w.*<!-- address of the {name} -->", README, re.M)


def test_an_address_cannot_be_forgotten():
    with pytest.raises(ValueError, match="dashboard is online, but has no address"):
        addresses.fill(README, online(dashboard=""))
    with pytest.raises(ValueError, match="0 places for the address of the website"):
        addresses.fill(README.replace("<!-- address of the website -->", ""), A)


def test_the_readme_shows_the_website_before_the_dashboard():
    assert README.index("site/preview.png") < README.index("**The website**") < README.index("**The dashboard**") \
        < README.index("## Four findings")
    assert "python -m src.site.build --serve" in README and len(README.split()) < 1500


def test_one_list_of_addresses():
    assert set(json.loads((ROOT / "assets" / "addresses.json").read_text(encoding="utf-8"))) == {
        "repository", "website", "dashboard"}
    workflow = (ROOT / ".github" / "workflows" / "website.yml").read_text(encoding="utf-8")
    assert A["website"]["address"] in workflow and A["website"]["address"].endswith("/african-firm-adaptation-lab/")


def test_the_website_is_published_only_by_hand():
    text = (ROOT / ".github" / "workflows" / "website.yml").read_text(encoding="utf-8")
    start = re.search(r"^on:\n((?:  .*\n)+)", text, re.M)[1]
    assert start == "  workflow_dispatch:\n"
    for action in ("configure-pages", "upload-pages-artifact", "deploy-pages"):
        assert re.search(rf"uses: actions/{action}@v\d+$", text, re.M)
    assert "path: " + build.OUT.relative_to(ROOT).as_posix() in text
    assert "deploy-pages" not in (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
