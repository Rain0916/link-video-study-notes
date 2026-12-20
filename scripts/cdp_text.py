#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CDP: 读抖音视频页的可见文本(标题/作者/数据/AI章节要点/评论),不下载视频"""
import json, sys, time, urllib.request
import websocket

CDP_HTTP = "http://127.0.0.1:9222"

def http_get(path):
    with urllib.request.urlopen(CDP_HTTP + path, timeout=10) as r:
        return json.loads(r.read().decode())

def http_put(path):
    req = urllib.request.Request(CDP_HTTP + path, method="PUT")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())

def main():
    url = sys.argv[1]
    for _ in range(20):
        try:
            http_get("/json/version"); break
        except Exception:
            time.sleep(0.5)
    tab = http_put("/json/new?about:blank")
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=60)
    mid = [0]
    def send(method, params=None):
        mid[0] += 1
        ws.send(json.dumps({"id": mid[0], "method": method, "params": params or {}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == mid[0]:
                return msg.get("result", {})

    send("Page.enable")
    send("Page.navigate", {"url": url})
    time.sleep(18)

    expr = r"""(() => {
      const t = document.body.innerText || '';
      return JSON.stringify({title: document.title, len: t.length, text: t.slice(0, 20000)});
    })()"""
    res = send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
    try:
        d = json.loads(res["result"]["value"])
        print("TITLE:", d["title"][:150])
        print("LEN:", d["len"])
        print("=== BODY TEXT ===")
        print(d["text"])
    except Exception as e:
        print("ERR reading body:", e)
        print(str(res)[:500])
    ws.close()

if __name__ == "__main__":
    main()
