#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CDP: 从 aweme/detail 接口响应体里直接掏播放地址(不依赖视频自动播放)"""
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
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=120)
    mid = [0]
    events = []

    def send(method, params=None, wait=True):
        mid[0] += 1
        myid = mid[0]
        ws.send(json.dumps({"id": myid, "method": method, "params": params or {}}))
        if not wait:
            return {}
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == myid:
                return msg.get("result", {})
            elif "method" in msg:
                events.append(msg)

    send("Page.enable")
    send("Network.enable", wait=False)
    send("Page.navigate", {"url": url})

    # 收集所有 detail 接口响应(可能多次)，最多 40 秒
    detail_rids = []
    deadline = time.time() + 40
    while time.time() < deadline:
        try:
            ws.settimeout(1.0)
            msg = json.loads(ws.recv())
            if msg.get("method") == "Network.responseReceived":
                rsp = msg.get("params", {}).get("response", {})
                u = rsp.get("url", "")
                if "aweme/detail" in u and rsp.get("status") == 200:
                    rid = msg["params"].get("requestId")
                    if rid not in detail_rids:
                        detail_rids.append(rid)
        except Exception:
            pass
    print("FOUND detail responses:", len(detail_rids))

    if not detail_rids:
        print("NO DETAIL RESPONSE")
        ws.close()
        return

    # 逐个试取 body，取最长非空那个
    ws.settimeout(30)
    body = ""
    for rid in detail_rids:
        try:
            br = send("Network.getResponseBody", {"requestId": rid})
            b = br.get("body", "")
            if br.get("base64Encoded"):
                import base64
                b = base64.b64decode(b).decode("utf-8", "ignore")
            if len(b) > len(body):
                body = b
        except Exception as ex:
            print("  body err for", rid[:12], str(ex)[:80])
    print("BODY LEN:", len(body))
    if not body:
        print("EMPTY BODY - detail 响应体取不到")
        ws.close()
        return
    open("detail_body.json", "w", encoding="utf-8").write(body)

    # 解析 play_addr
    try:
        d = json.loads(body)
    except Exception as e:
        print("JSON parse err:", e)
        ws.close()
        return

    def find_urls(o, out, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("desc", "nickname", "duration", "aweme_id") and isinstance(v, (str, int)):
                    print(f"  {path}/{k}: {str(v)[:120]}")
                if k in ("play_addr", "download_addr", "playApi") and isinstance(v, dict):
                    ul = v.get("url_list") or []
                    for u in ul:
                        if u and u not in out:
                            out.append(u)
                find_urls(v, out, path + "/" + k)
        elif isinstance(o, list):
            for i, v in enumerate(o[:3]):
                find_urls(v, out, path + f"[{i}]")

    urls = []
    find_urls(d, urls)
    print("PLAY URLS:", len(urls))
    for i, u in enumerate(urls):
        print(f"[{i}] {u[:200]}")
        open(f"detail_url_{i}.txt", "w", encoding="utf-8").write(u)
    ws.close()

if __name__ == "__main__":
    main()
