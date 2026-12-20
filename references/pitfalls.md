# 历史踩坑与修复（都是实测，别再重踩）

## 内容真实性（最惨的一类）

| 坑 | 后果 | 正解 |
|---|---|---|
| 早期用分享页标题 / 公开文章 / 用户文案「命题作文」 | 用户追问「你提取音频转文字分析了吗」「前面的都没读取到音频那你怎么总结的」 | 必须真音频流 → 离线全片逐字稿 |
| 用页面自带 AI（人工智能）章节要点当正文 | 用户：「你这个是捷径，读取的内容不全面」 | 章节只用来了解结构，**不作数** |
| 搜到同题材文章就拼成笔记 | 同题材 ≠ 这一篇，等于骗人 | 拿不到原文就直说，向用户要链接 / 文字 / 分段截图 |
| 演示型视频只交音频逐字稿 | 口播只有 9 句「什么叫 XX」+ 9 句「OK 你学会了」，等于交白纸 | 抽帧读画面，音频定名称 + 画面定内容，双证据 |
| 猜字补齐压糊截图 | 违反「不脑补」底线 | 看不清就写「看不清」，不写笔记 |

**用户格式纠正（两次）**：第一次误以为「不要复述」= 删掉第一板块；用户明确真实结构是 **① 视频讲了什么（逐条）② 建议我们做哪些（逐条）**，不要改成「该做 / 别做 / 现在做」，要精炼。此后固定。

## 抖音取流

| 坑 | 修复 |
|---|---|
| `yt-dlp --cookies-from-browser` 在 Windows（视窗操作系统）失败（DPAPI（系统加密接口）解密 / Chrome 锁 cookie（浏览器凭证））、`403`（禁止访问） | 改走无头 Chrome（浏览器）+ CDP（浏览器调试协议），或用 `aweme/detail` 响应体 |
| `cdp_video.py` 依赖视频自动播放 → 拿不到媒体事件 | 写 `cdp_detail.py`，从 `aweme/detail` 响应体取 `bit_rate_audio` |
| 只取第一个 detail（详情）响应的 body（响应体）→ 空 | 收集**所有** `aweme/detail` 的 `requestId`，逐个取，取最长非空那个 |
| 写死 CDN（内容分发网络）域名 `douyinvod.com`，漏掉 `zjcdn.com` | 改为只按 `media-audio` 泛匹配，不写死域名 |
| `bit_rate_audio` 里没有 `media-audio` 字样（candidates=0），**多条视频都这样** | 全局递归扫所有 URL（含 `url_list` / `backup_url` / `fallback_url`）再泛匹配；这是最高频救场点 |
| 完全没有独立音轨（`bit_rate_audio=0`、全局也扫不到），声音内嵌在 mp4（AAC + H.264） | 从 `detail_url_0.txt` 下载 mp4（带 `Referer`），`dy_pick_audio.py` 第 4 参数传本地 mp4 自动回退；已验证 |
| 用户目录路径写错：漏掉用户名那一段 | 正确写法应带完整的用户主目录路径 |
| **本机代理挂了**：环境变量 `http_proxy/https_proxy=http://127.0.0.1:<端口>` 但端口无人监听 → 所有 curl / urllib 请求 `502 Bad Gateway` 或超时；`--noproxy '*'` 直连也不通 | **Chrome（浏览器）进程有独立网络通道**：CDP（浏览器调试协议）能打开抖音页、拿到 detail（详情）响应。用 `cdp_resolve.py <短链>` 让浏览器自己跳转还原视频 ID；音频 CDN（内容分发网络）下载失败时，用 `cdp_download.py <音频URL> <输出>`（在页面内 `fetch`（网络请求）→ base64 分块回传写文件）。已实测：4.6 MB 音频完整取回、`ffprobe`（媒体探测工具）时长吻合。**不要擅自改用户系统代理设置**，只在脚本层绕开 |
| 短链 `curl` 解析连续返回原短链（`502` / 超时） | 先查代理环境变量与端口；别判成坏链，改用 `cdp_resolve.py` |

## 转写（ASR，自动语音识别）

| 坑 | 修复 |
|---|---|
| Hermes（智能体）自带 `asr.py` 报 `av` 库版本参数错误 | 自写 `asr_local.py`：ffmpeg 解码成 numpy（数值计算库）浮点数组直接喂 `faster-whisper` |
| HuggingFace（模型托管平台）代理 502（网关错误） | 模型已缓存后，命令前加 `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` |
| 首次运行报 model not found（新人最常见） | 本机无模型缓存时**不要**加离线变量；`asr_local.py` 已配 `HF_ENDPOINT=https://hf-mirror.com` 镜像，首次联网自动下载 medium 模型（约 1.5GB），下好后再加离线变量 |
| 长命令接 `\| head -20` 把脚本截死 | 去掉管道，完整跑 |
| ASR 同音误识（`消防实验→消融实验`、`渐进式疲劳→渐进式披露`、`Cloud→Claude`、`Facebook CLI→飞书 CLI`、`简硬的工程文件→剪映工程文件`、`担当涉猎 见往事儿→但当涉猎，见往事耳`） | 笔记开头列校正表；拿不准的写「存疑未硬猜」 |
| 10~18 分钟音频转写耗时 8~21 分钟 | 后台任务跑，用 TaskOutput（任务输出）取结果，不前台死等 |

## B 站

| 坑 | 修复 |
|---|---|
| 照第三方文章写 `sand.ai/magi2` 之类路径 → 404（未找到） | 实测能打开再给链接，别抄搜索结果 |
| 写死音频 `id=30280` | 两条实测码率不同，一律 `max(bandwidth)`（最大码率） |
| 音频时长与接口 `duration` 对不上 | `ffprobe`（媒体探测工具）校验，差 >5 秒判截断，停止排查 |

## 文章口令 / 截图

| 坑 | 结论 |
|---|---|
| `︽︽C90GVXRj0WMb9︽︽` 这类文章口令拼 6 种 URL（统一资源定位符） | `v.douyin.com/...` 跳回首页；`/note/` `/article/` 读到推荐流里**别人的视频**；`iesdouyin` 404（未找到）。**没有 http 就读不了** |
| 搜索页 / Web 搜索接口 | 弹「验证码中间页」；接口返回 `data: []` + `invalid_app`（要登录签名） |
| 整条滚动长截图被聊天管道压成 **95×1920** | 大色块还在、细笔画没了；切 6 段放大 6 倍、再放大 10 倍加锐化提对比度，**一个完整词都认不出**；全机找更高清原图也没有 |
| 用户重发同一张图 | MD5（文件校验值）完全相同 = 同一压缩副本，换张图重发没用，得换发法（一屏一张 / 直接粘文字 / 发原图） |

**可复用判据**：能不能读，先看**有没有「能在电脑上打开的地址」**；再看**文字有没有以「字」的形式存在**（音频流、网页正文、可复制文字都是字；被压成墨点的像素只是「像字的东西」）。

## 其他

- 使用者可能会纠正硬件 / 环境信息，被纠正后别沿用旧结论。
- CodexBar 判重案例：短链和分享文案会变，**视频 ID 不变**，判重认 ID。
- 笔记归档：2026-11-30 起新笔记**直接写进 `学习笔记\`**，不再按日期开新目录；索引同步更新。原日期目录 21 份只复制、不搬动，避免历史对话里的路径全部失效。
- 任务通知里出现 `failed`（失败）不一定是出错：主动 TaskStop（停止后台任务）关 Chrome（浏览器）会报 `exit 127`，属预期。
- **2026-12-07 环境重置坑**：WorkBuddy 内置 Python（编程语言）环境的 `websocket` / `numpy` / `faster-whisper` 会被清掉，但 `~/.cache/huggingface/hub/models--Systran--faster-whisper-medium`（语音模型缓存）还在 → 只需重装库。pip 走环境代理会报 `Could not find a version that satisfies the requirement`；`--proxy ""` 直连官方源时大包（ctranslate2 23MB）超时、约 35KB/s。**可复用解法**：curl 取 pypi（Python 包索引）JSON（数据格式）元数据 → 把 `files.pythonhosted.org` 换成 `pypi.tuna.tsinghua.edu.cn` → curl 下 wheel（安装包）到工作区 `wheels/`（清华源实测 4MB/s）→ `pip install --no-index --find-links=wheels faster-whisper`；剩下几个小包用 `pip install --proxy "" -i https://pypi.org/simple pyyaml click httpx2 httpcore2`（安装时忽略代理、走官方源）。工作区留有 `fetch_wheels.py` 可直接复用。
- **2026-12-14 环境重置二次复现**：依赖再次被清空，但工作区 `wheels/`（19 个包）还在 → 这次不用重新联网下大包。**30 秒恢复法**：先 `pip install --proxy "" --timeout 25 -i https://pypi.org/simple websocket-client requests numpy pyyaml click httpx2 httpcore2`（小包直连官方源），再 `cd 工作区 && pip install --no-index --find-links=wheels faster-whisper`，最后 `python -c "import websocket,numpy,faster_whisper;print('ALL_DEPS_OK')"` 验证。教训：**每次转写前先跑这条 import 自检；wheels 目录是保命资产，别清理工作区时删掉**。
- **录屏取系统声音的选型（2026-12-20 实测）**：浏览器 `getDisplayMedia`（屏幕共享接口）会弹系统原生「选择要共享的内容」框、必须真人点，自动授权参数（`--auto-select-desktop-capture-source`）在此环境实测无效，会一直 pending → **放弃它改用 soundcard 回环**（纯软件、不弹框、不装驱动、不改系统设置）。关键点：声音走哪张声卡是动态的（实测声音走的是 USB 耳机那张卡，主板声卡和 HDMI 都是静音），所以 `screen_record.py` **同时录全部回环设备、按 RMS（均方根能量）选最高那条**，不要写死设备名。验证法：录 5 秒 → `ffprobe` 看有没有 audio 流 → 抽 1 秒 PCM 算 RMS > 0.005 才算抓到；RMS=0 先查系统音量是否打开、视频是否在播。`soundcard` 装在哪个 Python 环境，录屏脚本就得用那个解释器跑（多环境机器易踩）。
