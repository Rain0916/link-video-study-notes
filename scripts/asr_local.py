#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""faster-whisper 转写: 用 ffmpeg 读音频为 numpy 数组,绕过 av 库版本冲突
用法: python asr_local.py <audio文件> <输出txt路径>
"""
import os, sys, time, subprocess, numpy as np
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ["HF_HUB_DISABLE_XET"] = "1"
t0 = time.time()

from faster_whisper import WhisperModel

audio_path = sys.argv[1]
out_path = sys.argv[2]

print("decoding audio via ffmpeg...", flush=True)
raw = subprocess.check_output([
    "ffmpeg", "-v", "error", "-i", audio_path,
    "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"
])
audio = np.frombuffer(raw, dtype=np.float32).copy()
print(f"audio samples={len(audio)} duration={len(audio)/16000:.1f}s", flush=True)

print("loading model (medium, int8 CPU)...", flush=True)
model = WhisperModel("medium", device="cpu", compute_type="int8")
print(f"model ready in {time.time()-t0:.0f}s", flush=True)

segments, info = model.transcribe(
    audio,
    language="zh",
    beam_size=5,
    vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=500),
)

out = []
for seg in segments:
    line = f"[{seg.start:7.1f}s] {seg.text.strip()}"
    print(line, flush=True)
    out.append(line)

with open(out_path, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print(f"\nDONE in {time.time()-t0:.0f}s, {len(out)} segments -> {out_path}", flush=True)
