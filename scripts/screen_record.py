#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
screen_record.py — 一键录屏（画面 + 系统声音），无人值守

用法:
    python screen_record.py 输出.mp4 时长秒 [--fps 15] [--no-audio]

原理:
    画面: ffmpeg gdigrab 直接抓桌面（命令行，无需真人点共享框）
    声音: soundcard 回环从扬声器抓系统正在播的声音
          —— 纯软件，无需虚拟音频线 / 无需改系统设置 / 无需真人点共享框
    自动录全部回环设备，录完选能量最高的一条音轨合成，
    适应"声音走不同声卡"的情况（耳机 / 音箱 / HDMI 随时切换都不怕）。

依赖: ffmpeg/ffplay（在 PATH 里）、soundcard、numpy
"""
import sys
import os
import time
import wave
import shutil
import argparse
import subprocess
import tempfile

import numpy as np
import soundcard as sc


def find_ffmpeg(name="ffmpeg"):
    # 只从 PATH 找；找不到就明确提示使用者把 ffmpeg 加入 PATH
    p = shutil.which(name)
    if p:
        return p
    raise RuntimeError("找不到 {}，请把它加入 PATH".format(name))


def pick_loopbacks():
    """所有可回环的扬声器设备"""
    return [m for m in sc.all_microphones(include_loopback=True) if m.isloopback]


def record_audio(loops, seconds, sr=48000):
    """同时录所有回环设备，选能量最高的音轨。返回 (float32 data[frames,2], rms, dev_name)"""
    recs = []
    for m in loops:
        try:
            r = m.recorder(samplerate=sr, channels=2)
            r.__enter__()
            recs.append((m.name, r))
        except Exception as e:
            print("  [跳过音轨] {} : {}".format(m.name, e), flush=True)
    if not recs:
        return None

    total = int(sr * seconds)
    chunk = sr  # 每块 1 秒，避免一次性申请巨大内存
    bufs = [[] for _ in recs]
    got = 0
    while got < total:
        n = min(chunk, total - got)
        for idx, (_, r) in enumerate(recs):
            try:
                bufs[idx].append(r.record(numframes=n))
            except Exception:
                bufs[idx].append(np.zeros((n, 2), dtype=np.float32))
        got += n
        print("  ...已录 {} / {} 秒".format(got // sr, seconds), flush=True)

    for _, r in recs:
        try:
            r.__exit__(None, None, None)
        except Exception:
            pass

    best_i, best_e = -1, -1.0
    for idx, (name, _) in enumerate(recs):
        d = np.concatenate(bufs[idx], axis=0)
        e = float(np.sqrt(np.mean(d ** 2)))
        print("  音轨「{}」能量 {:.5f}".format(name, e), flush=True)
        if e > best_e:
            best_e, best_i = e, idx

    data = np.concatenate(bufs[best_i], axis=0)
    return data, best_e, recs[best_i][0]


def save_wav(data, path, sr=48000):
    w = wave.open(path, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()


def main():
    ap = argparse.ArgumentParser(description="录屏（画面+系统声音）")
    ap.add_argument("output", help="输出 mp4 路径")
    ap.add_argument("seconds", type=float, help="录制时长（秒）")
    ap.add_argument("--fps", type=int, default=15, help="画面帧率，默认 15")
    ap.add_argument("--no-audio", action="store_true", help="只录画面不录声音")
    args = ap.parse_args()

    ffmpeg = find_ffmpeg("ffmpeg")
    tmpdir = tempfile.mkdtemp(prefix="wbrec_")
    tmp_video = os.path.join(tmpdir, "video.mp4")
    tmp_audio = os.path.join(tmpdir, "audio.wav")

    # 1) 画面 + 声音 同时开录
    cmd = [
        ffmpeg, "-y", "-v", "error",
        "-f", "gdigrab", "-framerate", str(args.fps), "-i", "desktop",
        "-t", str(args.seconds),
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        tmp_video,
    ]
    print("[1/3] 开始录画面（{} 秒，{} fps）...".format(args.seconds, args.fps), flush=True)
    vp = subprocess.Popen(cmd)

    audio_info = None
    if not args.no_audio:
        loops = pick_loopbacks()
        print("[2/3] 回环设备 {} 个，开始录系统声音...".format(len(loops)), flush=True)
        audio_info = record_audio(loops, args.seconds)

    vp.wait()

    # 2) 选音轨存 wav
    has_audio = False
    if audio_info and audio_info[1] > 0.005:
        data, rms, dev = audio_info
        save_wav(data, tmp_audio)
        has_audio = True
        print("  采用音轨「{}」(能量 {:.5f})".format(dev, rms), flush=True)
    elif audio_info:
        print("  ⚠ 所有回环设备能量都极低，可能视频静音或声音走了别的设备", flush=True)

    # 3) 音视频合成
    print("[3/3] 合成 mp4...", flush=True)
    if has_audio:
        merge = [
            ffmpeg, "-y", "-v", "error",
            "-i", tmp_video, "-i", tmp_audio,
            "-c:v", "copy", "-c:a", "aac", "-shortest",
            args.output,
        ]
    else:
        merge = [ffmpeg, "-y", "-v", "error", "-i", tmp_video, "-c", "copy", args.output]
    subprocess.run(merge, check=True)

    size = os.path.getsize(args.output)
    print("完成: {} ({:.1f} MB, 有声音={})".format(args.output, size / 1048576, has_audio), flush=True)
    shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
