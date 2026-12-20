#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CDP: 从抖音视频页掏出真实媒体地址(两路并取)
1) 读 <video> 元素的 src / currentSrc
2) 监听 Network 响应,抓 douyinvod / mp4 等媒体请求 URL
"""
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
    ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=90)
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

    # 边等边收事件
    deadline = time.time() + 22
    while time.time() < deadline:
        try:
            ws.settimeout(1.0)
            msg = json.loads(ws.recv())
            if "method" in msg:
                events.append(msg)
        except Exception:
            pass

    # 1) 读 video 元素
    expr = r"""(() => {
      const v = document.querySelector('video');
      const scripts = [...document.querySelectorAll('script')].map(s=>s.textContent||'').join('');
      const pick = (re) => { const m = scripts.match(re); return m ? m[0].slice(0,500) : null; };
      return JSON.stringify({
        title: document.title,
        videoSrc: v ? (v.currentSrc || v.src || '') : '',
        videoExists: !!v,
        readyState: v ? v.readyState : -1,
        duration: v ? v.duration : -1,
        playAddrHit: pick(/https?:\\/\\/[^"'\\s]*?(?:play_addr|douyinvod|bytevideo)[^"'\\s]*/),
        anyMp4: pick(/https?:\\/\\/[^"'\\s]+?\\.mp4[^"'\\s]*/)
      });
    })()"""
    res = send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
    try:
        d = json.loads(res["result"]["value"])
        print("TITLE:", d.get("title", "")[:100])
        print("VIDEO_EXISTS:", d.get("videoExists"), "READY:", d.get("readyState"), "DURATION:", d.get("duration"))
        print("VIDEO_SRC:", (d.get("videoSrc") or "")[:400])
        print("PLAY_ADDR_HIT:", (d.get("playAddrHit") or "")[:400])
        print("ANY_MP4:", (d.get("anyMp4") or "")[:400])
    except Exception as e:
        print("ERR reading video:", e, str(res)[:300])

    # 2) 从网络事件里筛媒体 URL
    print("=== NETWORK MEDIA HITS ===")
    seen = set()
    for ev in events:
        if ev.get("method") not in ("Network.responseReceived", "Network.requestWillBeSent"):
            continue
        params = ev.get("params", {})
        if ev["method"] == "Network.responseReceived":
            rsp = params.get("response", {})
            u = rsp.get("url", "")
            typ = rsp.get("type", "")
        else:
            req = params.get("request", {})
            u = req.get("url", "")
            typ = ""
        low = u.lower()
        if any(k in low for k in ("douyinvod", "bytevideo", ".mp4", "media", "video")) or typ == "Media":
            if u and u not in seen:
                seen.add(u)
                print(f"[{typ or 'req'}] {u[:500]}")

    # 保存全部事件供分析
    with open("cdp_events.json", "w", encoding="utf-8") as f:
        json.dump(events, f, ensure_ascii=False)
    print("=== events saved:", len(events), "===")
    ws.close()

if __name__ == "__main__":
    main()
