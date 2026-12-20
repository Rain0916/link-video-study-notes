# 完整命令手册

## 变量约定（执行前先替换）

| 变量 | 实际值 |
|---|---|
| `<SKILL_DIR>` | 本仓库根目录（相对路径即可） |
| `<WORK_DIR>` | 当前工作目录；`cdp_detail.py` 的输出落在这里 |
| `<EVIDENCE_DIR>` | 证据目录，如 `<用户目录>/Videos/.../YYYY-MM-DD 抖音视频转写` |
| `<NOTES_DIR>` | 笔记目录，如 `<用户目录>/Documents/.../学习笔记` |
| `<前缀>` | 中文短名，如 `AI7个关键词`、`网站9种动效` |
| `<UA>` | `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36` |

## 环境依赖（首次使用先检查）

```bash
which ffmpeg && ffmpeg -version 2>&1 | head -1
python -c "import faster_whisper,numpy,websocket;print('deps OK')"
ls "<CHROME_PATH>"  # 填本机 Chrome 可执行文件路径
ls -d "<NOTES_DIR>" "<EVIDENCE_DIR>"
```

依赖清单：Python 3、`faster-whisper`、`numpy`、`websocket-client`、ffmpeg / ffprobe（音视频转换与探测工具）、Google Chrome（浏览器）。模型 `medium` / `int8` 首次会从 HuggingFace（模型托管平台）缓存；离线环境变量只阻止联网请求，缓存必须已存在。

## 判重清单（用户问「分析过吗」或短链眼熟）

```bash
# 1) 还原短链拿 ID
curl -s -L -o /dev/null -w "%{url_effective}\n" "https://v.douyin.com/<短码>/" -H "User-Agent: <UA>"
# 2) 在笔记与证据目录里搜关键词
```

**若短链解析返回原短链 / 502 / 超时**：先查 `env | grep -i proxy`。若代理指向 `127.0.0.1:<端口>` 且端口无人监听（`curl --noproxy '*' --max-time 3 http://127.0.0.1:<端口>/` 也不通），说明本机代理软件没开——**不要改用户系统设置**，改用浏览器通道：

```bash
python "<SKILL_DIR>/scripts/cdp_resolve.py" "https://v.douyin.com/<短码>/"
# 输出 RESOLVED=https://www.douyin.com/video/<ID>
```

浏览器内的 `fetch`（网络请求）同样可用来下载音频 CDN（内容分发网络）地址（见下方「代理故障兜底」）。

用 Glob（文件查找）搜 `**/*<关键词>*`，命中后 Read（读取）笔记头部元信息比对 `视频 ID`。三处硬证据：视频 ID + 音频时长 + 逐字稿开头几句 + 文件时间戳。命中即说明已分析过，**不重跑、不塞重复文件**，只汇报当时的结论与文件位置，并可提议「换角度复查」。

## B 站完整链路（`bili_audio.py` 内部逻辑，便于手工排查）

```bash
curl -s "https://api.bilibili.com/x/web-interface/view?bvid=<BV号>" -H "User-Agent: <UA>" -H "Referer: https://www.bilibili.com/"
curl -s "https://api.bilibili.com/x/player/playurl?bvid=<BV号>&cid=<cid>&fnval=16&fourk=1" -H "User-Agent: <UA>" -H "Referer: https://www.bilibili.com/"
```

- `view` 返回 `title` / `owner` / `aid` / `cid` / `duration` / `desc` / `pages`；多 P（多分集）默认取第 1 页，脚本会打印全部 `pages`，要指定就手工把 `cid` 写进 `playurl`。
- `playurl` 返回 `data.dash.audio[]`，含 `id` / `bandwidth` / `codecs` / `baseUrl` / `backupUrl`；**一律 `max(bandwidth)`**，不要写死 `id=30280`（实测两条款率 191486 / 169944 不同）。
- 下载必须带 `Referer: https://www.bilibili.com/` 与 `Origin: https://www.bilibili.com`。
- 只要音频流，不抓视频流。

## 抖音完整链路（逐步）

```bash
# 1) 起浏览器（后台任务）
if curl -s --max-time 2 http://127.0.0.1:9222/json/version >/dev/null 2>&1; then echo CHROME_ALREADY_RUNNING; else "<CHROME_PATH>" --headless=new --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir="<CHROME_PROFILE_DIR>" --no-first-run --no-default-browser-check --disable-gpu --disable-extensions about:blank; fi

# 2) 抓 detail（注意先 cd，脚本输出写当前目录）
cd "<WORK_DIR>" && python "<SKILL_DIR>/scripts/cdp_detail.py" "https://www.douyin.com/video/<ID>"

# 3) 挑音频 + 转 wav
cd "<WORK_DIR>" && python "<SKILL_DIR>/scripts/dy_pick_audio.py" "detail_body.json" "<EVIDENCE_DIR>" "<前缀>"

# 4) 停浏览器（TaskStop 第 1 步的后台任务 id）

# 5) 离线转写（后台任务）
# 首次（本机无模型缓存）：不加离线变量，脚本走 hf-mirror 镜像下载 medium 模型（约 1.5GB）
python "<SKILL_DIR>/scripts/asr_local.py" "<EVIDENCE_DIR>/<前缀>_audio.wav" "<EVIDENCE_DIR>/<前缀>_transcript.txt"
# 缓存好后：加离线变量避免 HF 代理 502
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python "<SKILL_DIR>/scripts/asr_local.py" "<EVIDENCE_DIR>/<前缀>_audio.wav" "<EVIDENCE_DIR>/<前缀>_transcript.txt"
```

**首次 vs 后续**：判断本机是否已有缓存——`ls ~/.cache/huggingface/hub/models--Systran--faster-whisper-medium`。没有就第一次**不要**加离线变量（否则报 model not found），脚本已配 `HF_ENDPOINT=https://hf-mirror.com` 镜像自动下载；下好后后续都加离线变量。这是新人最容易踩的坑。

### 代理故障兜底（命令行下载失败时）

若 `dy_pick_audio.py` 报 `Tunnel connection failed: 502 Bad Gateway`，且 `env | grep -i proxy` 显示代理端口无人监听：脚本已经把挑中的音频 URL 打印在 `pick = ...` 那行，复制它，改用浏览器下载：

```bash
python "<SKILL_DIR>/scripts/cdp_download.py" "<pick 那行的完整 URL>" "<EVIDENCE_DIR>/<前缀>_audio.m4s"
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "<EVIDENCE_DIR>/<前缀>_audio.m4s"
ffmpeg -y -v error -i "<...>_audio.m4s" -vn -ac 1 -ar 16000 -c:a pcm_s16le "<...>_audio.wav"
```

`cdp_download.py` 在抖音页面内 `fetch` 音频 → `btoa` 转 base64 → 按 10 万字符分块经 CDP（浏览器调试协议）回传写文件。实测 4.6 MB 音频完整取回、时长与接口吻合。**别动用户系统代理设置**。

`cdp_detail.py` 输出：`detail_body.json`（最长非空响应体）与 `detail_url_0.txt` 起的一串播放地址。等待 40 秒收集网络事件，`Page.navigate` 后遍历**所有** `aweme/detail` 的 `requestId`。

## mp4 下载（无独立音轨时的回退）

```bash
cd "<WORK_DIR>" && python -c "
import urllib.request,os
UA='<UA>'
url=open('detail_url_0.txt',encoding='utf-8').read().strip()
out=r'<EVIDENCE_DIR>/<前缀>_video.mp4'
req=urllib.request.Request(url,headers={'User-Agent':UA,'Referer':'https://www.douyin.com/'})
with urllib.request.urlopen(req,timeout=120) as r, open(out,'wb') as f:
    while True:
        c=r.read(1<<20)
        if not c: break
        f.write(c)
print('saved',out,os.path.getsize(out),'bytes')
"
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name -of default=noprint_wrappers=1 "<EVIDENCE_DIR>/<前缀>_video.mp4"
python "<SKILL_DIR>/scripts/dy_pick_audio.py" "detail_body.json" "<EVIDENCE_DIR>" "<前缀>" "<EVIDENCE_DIR>/<前缀>_video.mp4"
```

也可手工：`ffmpeg -y -v error -i "<视频>.mp4" -vn -ac 1 -ar 16000 -c:a pcm_s16le "<前缀>_audio.wav"`。

## 抽帧与拼图（演示型视频）

```bash
mkdir -p "<EVIDENCE_DIR>/frames"
ffmpeg -y -v error -i "<EVIDENCE_DIR>/<前缀>_video.mp4" -vf "fps=1,scale=720:-1" -q:v 3 "<EVIDENCE_DIR>/frames/f_%02d.jpg"
# 12 格总览墙（每 4 秒取 1 帧）
ffmpeg -y -v error -framerate 1 -i "<EVIDENCE_DIR>/frames/f_%02d.jpg" -vf "select='not(mod(n,4))',setpts=N/FRAME_RATE/TB,scale=360:-1,tile=4x3" -frames:v 1 "<EVIDENCE_DIR>/contact_12.jpg"
# 9 段演示帧网格（按实际时间点挑帧号，select 用 eq(n,X) 相加）
ffmpeg -y -v error -framerate 1 -i "<EVIDENCE_DIR>/frames/f_%02d.jpg" -vf "select='eq(n,2)+eq(n,7)+eq(n,13)+eq(n,18)+eq(n,24)+eq(n,29)+eq(n,34)+eq(n,39)+eq(n,46)',setpts=N/FRAME_RATE/TB,scale=360:-1,tile=3x3" -frames:v 1 "<EVIDENCE_DIR>/contact_demos.jpg"
```

拼图后逐张 ViewImage（看图工具）：总览墙判断整体结构，再单独放大关键帧读文字。放大 10 倍 + `unsharp` / `eq=contrast` 增强对 95px 宽的长截图**无效**（插值不产生新笔画），但对正常宽度的抽帧有帮助。

## 录屏路径（网页能播就能分析）

网页视频不挑平台、DRM（数字版权保护）也挡不住——把屏幕上真实播出的画面和声音录成 mp4，再走通用流程。

```bash
# 0) 依赖：ffmpeg/ffplay 在 PATH；装回环抓声音的库（43KB 纯 Python）
python -m pip install soundcard

# 1) 首次验证声音：网页全屏播视频、音量打开，录 5 秒，确认有音轨且有声音
python "<SKILL_DIR>/scripts/screen_record.py" "<EVIDENCE_DIR>/probe.mp4" 5 --fps 15
ffprobe -v error -show_entries stream=codec_type -of default=nw=1 "<EVIDENCE_DIR>/probe.mp4"   # 应看到 audio
ffmpeg -v error -i "<EVIDENCE_DIR>/probe.mp4" -vn -ac 1 -ar 16000 -t 1 -f s16le -acodec pcm_s16le - | python -c "import sys,numpy as np; d=np.frombuffer(sys.stdin.buffer.read(),dtype=np.int16).astype(np.float32)/32768; print('RMS',float(np.sqrt(np.mean(d**2))))"   # >0.005 才算抓到声音

# 2) 录整段（时长按视频实际长度，宁可多几秒）
python "<SKILL_DIR>/scripts/screen_record.py" "<EVIDENCE_DIR>/<前缀>_video.mp4" <秒数> --fps 15

# 3) 从录屏文件抽 16k 单声道 wav（之后转写流程与路径 A/B/C 相同）
ffmpeg -y -v error -i "<EVIDENCE_DIR>/<前缀>_video.mp4" -vn -ac 1 -ar 16000 -c:a pcm_s16le "<EVIDENCE_DIR>/<前缀>_audio.wav"

# 只有画面、不需要声音时（如纯演示）：加 --no-audio
python "<SKILL_DIR>/scripts/screen_record.py" "<EVIDENCE_DIR>/<前缀>_video.mp4" <秒数> --no-audio
```

`screen_record.py` 原理：ffmpeg gdigrab 抓桌面画面 + soundcard 回环从扬声器抓系统声音；自动录全部回环设备、选能量最高的一条音轨合成，音箱/耳机/HDMI 切换都能自动选对。无需虚拟音频线、无需改系统设置、无需真人点共享框（这正是不用浏览器 `getDisplayMedia` 的原因）。录制期间不要操作电脑，否则画面会一起录进去。

## 两档分析精度（正常默认 / 精确）

默认**正常档**：全片转写 + 只在拿不准的句子 / 关键名词处按需截帧核对（走上面「抽帧与拼图」那套）。

使用者说"精确 / 逐句 / 仔细核对 / 每个字都对"时切**精确档**：逐字稿每行带时间戳 `[  72.3s]`，按时间戳逐句截高清帧比对画面字幕，把 ASR 同音误识全部纠正。

```bash
# 按逐字稿某句的时间戳定点截帧（例：72.3 秒）
ffmpeg -y -v error -ss 72.3 -i "<视频文件>.mp4" -frames:v 1 -vf "scale=720:-1" "<EVIDENCE_DIR>/frames/t072.3.jpg"
# 批量：可写小循环按时间戳列表逐个截，再逐张 ViewImage 读字幕
```

画面字幕与 ASR 冲突时以画面为准、在校正表标注；笔记头部注明档位（正常档·关键点核对 / 精确档·逐句截帧核对）。

## 备用脚本

```bash
python "<SKILL_DIR>/scripts/cdp_text.py" "<页面URL>"     # 读页面可见文本、标题、AI 章节（仅用于了解结构）
python "<SKILL_DIR>/scripts/cdp_video.py" "<页面URL>"    # 监听媒体流 / 读 video src（视频不自动播放时备用）
```

`cdp_video.py` 依赖视频自动播放，多数情况拿不到媒体事件；`cdp_detail.py` 从详情响应体取流更可靠，优先用它。

## 归档与收尾

```bash
mkdir -p "<NOTES_DIR>" "<EVIDENCE_DIR>"
# 写笔记到 NOTES_DIR/<主题>_要点与建议.md
# 更新 NOTES_DIR/00_目录索引.md（份数 + 日期分组 + 来源平台）
# 追加 <WORKSPACE>/memory/YYYY-MM-DD.md（若该 Agent 支持工作日志）
# present_files 交付笔记 + transcript.txt
```

证据文件保持原位（`<EVIDENCE_DIR>\`），不搬进笔记目录；原日期目录里的旧笔记不搬、不删。

## Obsidian 书籍目录汇编（可选第五步）

积累多篇笔记后，把笔记汇编成 Obsidian 书籍/目录树。所有路径与清单从配置读，脚本零硬编码。

**第 1 步 · 准备配置**：复制模板并填写。

```bash
cp "<SKILL_DIR>/assets/obsidian_config.example.json" "<WORK_DIR>/obsidian_config.json"
# 编辑 obsidian_config.json：src=笔记源目录，vault=Obsidian 库根目录，books=分类结构
```

`books` 结构示例（章标题会变成章文件名，file 是源笔记文件名）：

```json
{
  "src": "/绝对路径/学习笔记",
  "vault": "<你的 Obsidian 库目录绝对路径>",
  "book_title": "学习笔记",
  "subtitle": "链接分析学习 · 书籍式汇编本",
  "date_range": "YYYY-MM-DD 至 YYYY-MM-DD",
  "books": [
    {
      "name": "1 主题分类一",
      "intro": "这一编的导读。",
      "chapters": [
        { "title": "1.1 第一章 — 要点与建议", "file": "示例笔记一_要点与建议.md" }
      ]
    }
  ],
  "screenshot_moves": [
    { "folder": "示例笔记一_截图", "book": "1 主题分类一" }
  ]
}
```

**第 2 步 · 生成**（先 book 后 tree，顺序不能反）：

```bash
# 单文件书籍式汇编本（带可点击目录，复制 *_截图 到库根）
python "<SKILL_DIR>/scripts/build_obsidian_book.py" "<WORK_DIR>/obsidian_config.json"

# 三级目录树 + 00 总目录 + 入口页（按 screenshot_moves 把截图搬进对应编）
python "<SKILL_DIR>/scripts/build_obsidian_tree.py" "<WORK_DIR>/obsidian_config.json"
```

两个脚本都只读源笔记、不改动源文件。编名用阿拉伯数字前缀（`1 ` / `2 `）保证 Obsidian 里从上往下排序正确；中文数字会乱序。产出：`vault/<书名>.md`（入口页）、`vault/<书名>/00 总目录.md`、`vault/<书名>/<编>/<章>.md` 与对应截图文件夹。

**验收**：章节数对得上配置、`00 总目录.md` 的双链都能命中章文件、截图随章同编不丢图。用 Glob 搜 `vault/<书名>/**/*.md` 核对树结构。
