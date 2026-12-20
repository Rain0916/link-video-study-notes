#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B 站视频取真音频：公开 API -> DASH 最高码率音轨 -> m4s + 16k mono wav
用法: python bili_audio.py <BV号> <输出目录>
说明: 免登录；B 站不像抖音需要无头 Chrome / CDP。
"""
import json, os, subprocess, sys, urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Referer": "https://www.bilibili.com/",
    "Origin": "https://www.bilibili.com",
}


def api(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    if len(sys.argv) < 3:
        print("usage: python bili_audio.py <BV号> <输出目录>")
        sys.exit(1)
    bvid, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)

    v = api(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}")
    if v.get("code") != 0:
        raise RuntimeError(f"view api failed: {v.get('code')} {v.get('message')}")
    d = v["data"]
    cid = d["cid"]
    print(f"title   = {d.get('title')}")
    print(f"owner   = {(d.get('owner') or {}).get('name')}")
    print(f"aid/cid = {d.get('aid')} / {cid}")
    print(f"duration= {d.get('duration')}s")
    print(f"desc    = {(d.get('desc') or '')[:400]}")
    pages = d.get("pages") or []
    print(f"pages   = {[(p.get('page'), p.get('cid'), p.get('part'), p.get('duration')) for p in pages]}")
    if len(pages) > 1:
        print("!! 多 P 视频，默认取第 1 页；如需指定请把 cid 写进 playurl 手动跑")

    p = api(f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&fnval=16&fourk=1")
    if p.get("code") != 0:
        raise RuntimeError(f"playurl api failed: {p.get('code')} {p.get('message')}")
    data = p.get("data") or {}
    audios = (data.get("dash") or {}).get("audio") or []
    if not audios:
        raise RuntimeError("no DASH audio; may need login cookie")
    pick = max(audios, key=lambda a: a.get("bandwidth", 0))
    print(f"audio   = id {pick.get('id')}, {pick.get('bandwidth')}bps, {pick.get('codecs')}")

    m4s = os.path.join(outdir, f"{bvid}_audio.m4s")
    wav = os.path.join(outdir, f"{bvid}_audio.wav")
    req = urllib.request.Request(pick["baseUrl"], headers=HEADERS)
    with urllib.request.urlopen(req, timeout=120) as r, open(m4s, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    print(f"saved   = {m4s} ({os.path.getsize(m4s)} bytes)")

    dur = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", m4s,
    ], text=True).strip()
    print(f"ffprobe = {dur}s  (API {d.get('duration')}s)")
    try:
        if abs(float(dur) - float(d["duration"])) > 5:
            print("!! 时长与接口不符，可能是截断片段，请核对")
    except ValueError:
        pass

    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", m4s,
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav,
    ], check=True)
    print(f"wav     = {wav}")
    print("DONE")


if __name__ == "__main__":
    main()
