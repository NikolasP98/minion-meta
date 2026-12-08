"""Run with Browser Harness and ITEM96_DEMO / ITEM96_PROOF set to absolute paths."""

import json
import os
from pathlib import Path
from time import monotonic, sleep


def equal(expression, expected):
    actual = js(expression)
    assert actual == expected, (expression, expected, actual)


def wait_for(expression):
    deadline = monotonic() + 3
    while not js(expression):
        assert monotonic() < deadline, expression
        sleep(0.05)


def screenshot(name):
    capture_screenshot(path=str(proof / f"{name}.png"))


proof = Path(os.environ["ITEM96_PROOF"])
proof.mkdir(parents=True, exist_ok=True)
url = Path(os.environ["ITEM96_DEMO"]).as_uri()
tab = new_tab()  # Explicitly create our own target before navigating.
try:
    goto_url(url)
    wait_for_load()
    cdp("Emulation.setDeviceMetricsOverride", width=1200, height=876, deviceScaleFactor=1, mobile=False)
    js("window.trusted = []; document.addEventListener('keydown', e => trusted.push(e.isTrusted))")
    press_key("Tab")
    equal("document.activeElement.id", "new-page")
    press_key("Enter")
    equal("document.activeElement.id", "name")
    press_key("Enter")
    equal("document.getElementById('version').textContent", "Saved · v1")
    equal("document.getElementById('components').hidden", True)
    screenshot("01-blank")
    press_key("Enter")
    equal("document.activeElement.id", "apply")
    equal("document.getElementById('refresh').disabled", True)
    equal("JSON.parse(sessionStorage.getItem('minion.item96.demo.page.v1')).revision", 1)
    screenshot("02-draft")
    press_key("Tab")
    equal("document.activeElement.id", "discard")
    press_key("Enter")
    equal("document.getElementById('components').hidden", True)
    press_key("Enter")
    press_key("Enter")
    equal("document.activeElement.id", "category")
    equal("document.getElementById('version').textContent", "Saved · v2")
    press_key("End")
    equal("document.activeElement.value", "Supplies")
    equal("document.querySelectorAll('#rows tr').length", 2)
    equal("document.getElementById('activity').textContent", "0 action calls")
    press_key("Tab")
    equal("document.activeElement.id", "refresh")
    press_key("Enter")
    equal("document.getElementById('components').getAttribute('aria-busy')", "true")
    wait_for("document.getElementById('components').getAttribute('aria-busy') === 'false'")
    equal("document.activeElement.id", "refresh")
    equal("document.querySelectorAll('#rows tr').length", 3)
    equal("document.querySelector('#rows tr:last-child td:nth-child(2)').textContent", "Procedure trays")
    equal("document.getElementById('activity').textContent", "1 action call")
    screenshot("03-result")
    press_key("Tab")
    equal("document.activeElement.tagName", "SUMMARY")
    press_key("Enter")
    press_key("Tab")
    equal("document.activeElement.id", "deny")
    press_key(" ")
    equal("document.activeElement.checked", True)
    press_key("Tab", modifiers=8)
    press_key("Tab", modifiers=8)
    equal("document.activeElement.id", "refresh")
    press_key("Enter")
    wait_for("document.getElementById('notice').textContent.startsWith('Access denied')")
    equal("document.querySelectorAll('#rows tr').length", 3)
    equal("document.getElementById('category').value", "Supplies")
    equal("window.trusted.length > 10 && window.trusted.every(Boolean)", True)
    cdp("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=False)
    equal("document.documentElement.scrollWidth <= innerWidth", True)
    screenshot("04-error-mobile")
    cdp("Page.reload")
    wait_for("document.getElementById('version')?.textContent === 'Saved · v2'")
    equal("Array.from(document.querySelectorAll('#category, #products-label, #refresh'), e => e.id)", ["category", "refresh", "products-label"])
    equal("performance.getEntriesByType('resource').length", 0)
    print(json.dumps({
        "blank": "v1",
        "draft": "no commit, refresh unavailable, discard preserves v1",
        "apply": "v2 persists on reload",
        "keyboard": "trusted Tab, Enter, End and Space",
        "selection": "local, 2 rows, 0 actions",
        "refresh": "3 matching rows, new Procedure trays row",
        "refusal": "keeps previous rows and selection",
        "mobile": "390px no document overflow",
        "scope": "standalone demo only, zero resource requests, no Hub or database"
    }))
finally:
    close_tab(tab)
