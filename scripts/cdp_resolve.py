import json, sys, time, urllib.request
import websocket

short = sys.argv[1]
tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=10))
pages = [t for t in tabs if t.get("type") == "page"]
if not pages:
    print("NO_PAGE_TAB")
    raise SystemExit(1)
tab = pages[0]
ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=30)
seq = [0]

def cmd(method, params=None):
    seq[0] += 1
    mid = seq[0]
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg

cmd("Page.enable")
cmd("Page.navigate", {"url": short})
for _ in range(12):
    time.sleep(1)
    r = cmd("Runtime.evaluate", {"expression": "location.href", "returnByValue": True})
    href = (r.get("result") or {}).get("result", {}).get("value", "")
    if "/video/" in href or "/note/" in href:
        print("RESOLVED=" + href)
        break
else:
    print("LAST_URL=" + href)
ws.close()
