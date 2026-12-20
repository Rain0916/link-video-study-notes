#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 cdp_detail.py 产出的 detail_body.json 里挑抖音真音频流 -> 下载 + 16k mono wav
用法: python dy_pick_audio.py <detail_body.json> <输出目录> <文件名前缀> [本地mp4]
注意:
  1) 只按 'media-audio' 泛匹配，不要写死 CDN 域名(douyinvod.com / zjcdn.com 都出现过)。
  2) 有些视频没有独立 DASH 音轨(bit_rate_audio=0)，声音内嵌在 mp4 里。
     此时传第 4 个参数 <本地mp4>，脚本会直接从视频文件提取音频。
     视频可从 cdp_detail.py 产出的 detail_url_0.txt 下载(带 Referer)。
"""
import json, os, subprocess, sys, urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Referer": "https://www.douyin.com/"}


def walk_urls(o, out):
    """递归收集所有 http 字符串(含嵌套 url_list / backup_url / fallback_url)"""
    if isinstance(o, dict):
        for v in o.values():
            walk_urls(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_urls(v, out)
    elif isinstance(o, str) and o.startswith("http"):
        out.append(o)


def main():
    if len(sys.argv) < 4:
        print("usage: python dy_pick_audio.py <detail_body.json> <输出目录> <文件名前缀> [本地mp4]")
        sys.exit(1)
    body_path, outdir, prefix = sys.argv[1], sys.argv[2], sys.argv[3]
    local_mp4 = sys.argv[4] if len(sys.argv) > 4 else None
    os.makedirs(outdir, exist_ok=True)

    d = json.load(open(body_path, encoding="utf-8"))
    ad = d.get("aweme_detail") or d.get("aweme_list", [{}])[0] or {}
    print(f"aweme_id = {ad.get('aweme_id')}")
    print(f"desc     = {(ad.get('desc') or '')[:300]}")
    print(f"author   = {(ad.get('author') or {}).get('nickname')}")
    dur_ms = (ad.get("video") or {}).get("duration") or ad.get("duration") or 0
    print(f"duration = {dur_ms} ms")

    # 优先: bit_rate_audio[].audio_meta.url_list (真正的独立音频轨)
    bra = (ad.get("video") or {}).get("bit_rate_audio") or []
    cand = []
    for item in sorted(bra, key=lambda x: -(x.get("bit_rate") or 0)):
        am = item.get("audio_meta") or {}
        for key in ("url_list", "backup_url", "fallback_url"):
            v = am.get(key) or []
            if isinstance(v, list):
                cand += [u for u in v if isinstance(u, str) and "media-audio" in u]
            elif isinstance(v, str) and "media-audio" in v:
                cand.append(v)
    print(f"bit_rate_audio groups = {len(bra)}, candidates = {len(cand)}")

    # 兜底: 全局扫所有 URL
    if not cand:
        allu = []
        walk_urls(d, allu)
        cand = [u for u in dict.fromkeys(allu) if "media-audio" in u]
        print(f"fallback global scan candidates = {len(cand)}")

    m4s = os.path.join(outdir, f"{prefix}_audio.m4s")
    wav = os.path.join(outdir, f"{prefix}_audio.wav")

    if cand:
        url = cand[0]
        print(f"pick    = {url[:180]}")
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=120) as r, open(m4s, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        print(f"saved   = {m4s} ({os.path.getsize(m4s)} bytes)")
        src = m4s
    elif local_mp4 and os.path.exists(local_mp4):
        src = local_mp4
        print(f"!! 无独立音频流，回退到本地 mp4 提取: {src}")
    else:
        raise RuntimeError("NO media-audio url found; 可传第4参数 <本地mp4> 从视频提取音频")

    dur = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", src,
    ], text=True).strip()
    print(f"ffprobe = {dur}s  (detail {int(dur_ms)/1000:.1f}s)")
    try:
        if dur_ms and abs(float(dur) - int(dur_ms) / 1000) > 5:
            print("!! 时长与 detail 不符，可能是截断片段，请核对")
    except ValueError:
        pass

    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", src,
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav,
    ], check=True)
    print(f"wav     = {wav}")
    print("DONE")


if __name__ == "__main__":
    main()
