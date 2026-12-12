"""Evaluate with browser-harness in a fresh CDP context."""
import json
import os
from pathlib import Path
from time import monotonic, sleep

port = int(os.environ["ITEM136_GATEWAY_PORT"])
assert port in (18891, 18892)
origin = "http://127.0.0.1:5199"
context_id = cdp("Target.createBrowserContext")["browserContextId"]
try:
    target_id = cdp("Target.createTarget", url="about:blank", browserContextId=context_id)["targetId"]
    switch_tab(target_id)
    rows = Path(os.environ["ITEM136_BROWSER_COOKIE"]).read_text().splitlines()
    cookies = []
    for row in rows:
        http_only = row.startswith("#HttpOnly_")
        if row.startswith("#") and not http_only:
            continue
        fields = row.removeprefix("#HttpOnly_").split("\t")
        if len(fields) == 7:
            cookies.append({
                "name": fields[5], "value": fields[6], "url": origin + "/",
                "path": fields[2], "secure": fields[3] == "TRUE", "httpOnly": http_only,
            })
    assert cookies, "synthetic session cookie is absent"
    cdp("Network.setCookies", cookies=cookies)
    installed = cdp("Network.getCookies", urls=[origin + "/"])["cookies"]
    assert {c["name"] for c in cookies} <= {c["name"] for c in installed}
    cdp("Page.addScriptToEvaluateOnNewDocument", source=r"""
      window.__fixtureTrace = [];
      window.WebSocket = new Proxy(window.WebSocket, {
        construct(Socket, args) {
          const ws = new Socket(...args);
          if (!ws.url.startsWith('ws://127.0.0.1:FIXTURE_PORT/')) return ws;
          const methods = new Map();
          const send = ws.send.bind(ws);
          ws.send = data => {
            try {
              const request = JSON.parse(data);
              if (request.type === 'req') methods.set(request.id, request.method);
            } catch {}
            return send(data);
          };
          ws.addEventListener('message', event => {
            try {
              const result = JSON.parse(event.data);
              if (result.event === 'connect.challenge') window.__fixtureTrace.push({method: 'challenge'});
              if (result.type === 'res' && methods.has(result.id)) {
                const method = methods.get(result.id);
                const row = {method, ok: result.ok};
                if (method === 'connect' && result.ok) {
                  const {protocol, server} = result.payload;
                  Object.assign(row, {protocol, version: server.version, commit: server.commit});
                }
                window.__fixtureTrace.push(row);
              }
            } catch {}
          });
          return ws;
        }
      });
    """.replace("FIXTURE_PORT", str(port)))
    goto_url(origin + "/en/home")
    wait_for_load()
    read_methods = {"health", "status", "agents.list", "sessions.list"}
    deadline = monotonic() + 40
    observation = {}
    while monotonic() < deadline:
        observation = js("({route: location.pathname,trace: window.__fixtureTrace || []})")
        if isinstance(observation, dict) and any(event.get("method") in read_methods and event.get("ok") for event in observation.get("trace", [])):
            break
        sleep(2)
    assert "/login" not in observation.get("route", ""), "synthetic session redirected to login"
    assert any(item.get("method") == "challenge" for item in observation.get("trace", [])), "gateway challenge was not observed"
    assert any(item.get("method") == "connect" and item.get("ok") and item.get("protocol") == 3
               for item in observation.get("trace", [])), "browser gateway did not authenticate with protocol 3"
    assert any(item.get("method") in read_methods and item.get("ok") for item in observation["trace"]), "no successful read RPC observed"
    print(json.dumps({"gatewayPort": port, **observation}))
finally:
    cdp("Target.disposeBrowserContext", browserContextId=context_id)
