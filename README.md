# link-video-study-notes

**从视频平台链接，生成「真音频逐字稿驱动」的两段式学习笔记，并可汇编成 Obsidian 书籍目录。**

一个给 AI 智能体（Agent）用的 Skill（技能包）。你丢一条视频链接，它下载**真实音频流**、离线转写**全片逐字稿**、对着画面核对，然后产出固定格式的中文笔记：**① 视频讲了什么　② 建议我们做哪些**。积累多篇后，还能把笔记按主题汇编成 **Obsidian 单文件书籍**或**三级目录树**（编 / 章 / 总目录）。

---

## 首次使用 3 步走

> 给第一次用的人：按顺序做完这 3 步，之后丢链接给 Agent 即可。

**第 1 步 · 装依赖**（一次）

```bash
pip install faster-whisper numpy websocket-client
# 另需 ffmpeg / ffprobe；部分平台链路还需 Google Chrome
```

**第 2 步 · 首次联网下载转写模型**（只做一次）

```bash
# 关键：这一次不要加 HF_HUB_OFFLINE=1，否则报 model not found
python scripts/asr_local.py <任意一段音频.wav> <输出.txt>
```

脚本已配 `hf-mirror.com` 镜像，会自动下载 medium 模型（约 1.5GB）。看到 `DONE in ...` 即成功。缓存位置：`~/.cache/huggingface/hub/models--Systran--faster-whisper-medium`。

**第 3 步 · 之后正常使用**

把视频链接发给 Agent 说"分析一下"。模型已缓存，Agent 会在转写命令里加 `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` 走离线，更快更稳。要整理进 Obsidian 时，把 `assets/obsidian_config.example.json` 复制成 `obsidian_config.json` 填好路径和分类即可。

---

## 为什么做这个

视频太多、太长，没时间逐条看完；过两周想用就找不着。这套 Skill（技能包）把"代看 → 代记 → 留得住"做成一条固定链路：

- 代看：从链接或录屏取回真实音频，离线转写全片逐字稿，不用人守着播完。
- 代记：整理成两段式中文笔记（① 视频讲了什么 ② 建议我们做哪些），能扫读、能检索。
- 留得住：多篇按主题汇编成 Obsidian（笔记软件）书籍目录 / 三级目录树，以后查得到、能复用。

### 视频音频提取：

- 下载音频流（平台 DASH（基于 HTTP 的动态自适应流媒体）音轨 / 独立音频流），不抓视频画面省流量
- ffprobe（媒体探测工具）核对时长，差值 >5 秒就判为截断、停止排查
- faster-whisper（离线语音转写模型）本地全片转写
- 页面文案、智能章节、同题材文章一律不作正文，只在笔记里声明"未采用"

## 能处理的情况

| 输入 | 处理方式 |
|---|---|
| 标准视频链接 | 公开 API（应用程序接口）直取音轨，无需浏览器 |
| 短链 / 视频页 | 无头 Chrome（浏览器）+ CDP（浏览器调试协议）抓详情 |
| 视频无独立音轨 | 从 mp4 回退抽音频 |
| 演示型视频（口播很少） | 音频定名称 + 抽帧读画面，双证据 |
| 本地视频 / 录屏文件 | 直接抽音频分析；网页能播的视频先录成 mp4，跟平台无关 |
| 文章口令 / 长截图 | 读不了就直说，向用户要可打开的链接或文字 |
| 重复链接 | 用视频 ID（不是短链）判重，不重跑 |
| 分析精度 | 正常档（默认，关键点核对）/ 精确档（逐句按时间戳截帧核对） |
| 整理进 Obsidian | 按配置汇编成书籍目录 / 三级文件夹树 |

## 快速开始

### 安装到 Agent（智能体）

把整个仓库放到 Agent 的 skills（技能）目录，重新加载后即可用：

```
<skills 目录>/link-video-study-notes/
```

不同 Agent 的技能目录位置不同，把整个仓库（含 `SKILL.md` 和 `scripts/`）放进对应目录即可。

### 依赖

```bash
pip install faster-whisper numpy websocket-client soundcard
```

另需：ffmpeg / ffprobe（音视频转换与探测工具）、Google Chrome（浏览器，仅部分平台链路用）。`soundcard`（43KB 纯 Python）只在录屏路径用，用于回环抓系统声音。

**首次运行注意**：转写模型 `medium`（约 1.5GB）第一次会自动下载，脚本已配 `hf-mirror.com` 镜像；**这一次不要加 `HF_HUB_OFFLINE=1`**（否则报 model not found），下载完成后后续运行都加上离线变量以避免网络卡顿。判断是否已缓存：看 `~/.cache/huggingface/hub/models--Systran--faster-whisper-medium` 是否存在。

### 用法

把视频链接发给 Agent（智能体），说"分析一下"或"按老规矩处理"。它会自己走完整条链路。也可以在对话里问"这条分析过吗"——它先判重，不重复跑。

## 目录结构

```
link-video-study-notes/
├── SKILL.md              # 主说明：铁律、决策树、五条路径、落盘规范
├── references/
│   ├── commands.md       # 完整命令速查、参数、环境依赖、判重
│   ├── judgement.md      # 判断框架与使用者画像模板
│   └── pitfalls.md       # 历史踩坑与修复
├── scripts/              # 11 个 Python（编程语言）脚本
│   ├── bili_audio.py     # 取最高码率音轨（公开 API 链路）
│   ├── cdp_detail.py     # 抓视频详情响应
│   ├── dy_pick_audio.py  # 挑真音频 + 转 wav（含 mp4 回退）
│   ├── asr_local.py      # 离线转写
│   ├── screen_record.py  # 录屏：抓画面 + 回环抓系统声音，一键录 mp4
│   ├── cdp_resolve.py    # 代理故障时用浏览器还原短链
│   ├── cdp_download.py   # 代理故障时用浏览器下载音频
│   ├── cdp_text.py       # 读页面可见文本（备用）
│   ├── cdp_video.py      # 监听媒体流（备用）
│   ├── build_obsidian_book.py  # 汇编单文件书籍（带目录）
│   └── build_obsidian_tree.py  # 生成三级目录树 + 总目录
└── assets/
    ├── note_template.md             # 笔记模板（两段式）
    └── obsidian_config.example.json # Obsidian 汇编配置模板
```

## 输出长什么样

笔记是两段式、逐条、精炼的 Markdown（Markdown 文档）：

```markdown
# <主题> — 要点与建议

## ASR 校正（同音误识，按上下文还原）
| 逐字稿 | 应为 |
|---|---|
| <误识> | **<正解>** |

## 一、视频讲了什么
1. **<核心判断>**：<结论式一句，不复述画面>。

## 二、建议我们做哪些
1. **<最要紧的辨析>**：<落到实际项目>。

## 名词与事实校正（与正文分开标注）
```

## 录屏分析（网页能播就能分析）

网页视频不想逐个平台适配？直接把屏幕上播出的画面 + 声音录成 mp4，再走通用分析流程——跟平台无关，DRM（数字版权保护）内容也挡不住。

```bash
python scripts/screen_record.py output.mp4 60 --fps 15   # 录 60 秒：画面 gdigrab + 系统声音回环
```

- 原理：`ffmpeg gdigrab` 抓桌面画面，`soundcard` 回环从扬声器抓系统正在播的声音；自动录全部回环设备、选能量最高的一条音轨合成，音箱 / 耳机 / HDMI 切换都能自动选对。
- 纯软件方式，**不用虚拟音频线、不改系统设置、不用真人点共享框**（这是不用浏览器 `getDisplayMedia` 的原因——那个会弹系统共享框要人手点）。
- 前提：视频全屏播放、系统音量打开、录制期间别操作电脑；首次先录 5 秒确认有音轨且有声音（RMS > 0.005）再录整段。
- 录完 `ffmpeg -i output.mp4 -vn -ac 1 -ar 16000 -c:a pcm_s16le audio.wav` 抽音频，后面跟普通视频完全一样。

## 两档分析精度

默认**正常档**：全片转写 + 只在拿不准的句子 / 关键名词处按需截帧核对，快。

使用者要"精确 / 逐句 / 每个字都对"时切**精确档**：逐字稿每行带时间戳 `[  72.3s]`，按时间戳逐句截高清帧比对画面字幕，把 ASR 同音误识全部纠正——慢，但字幕密、名词多的视频更准。画面字幕与 ASR 冲突时以画面为准。

## 汇编进 Obsidian

积累多篇笔记后，可把它们按主题整理成 Obsidian 书籍目录。复制 `assets/obsidian_config.example.json` 为 `obsidian_config.json`，填好笔记源目录、Obsidian 库根目录和分类结构，然后：

```bash
python scripts/build_obsidian_book.py obsidian_config.json   # 单文件书籍式汇编本
python scripts/build_obsidian_tree.py obsidian_config.json   # 三级目录树 + 00 总目录
```

- **book**：所有章汇编成一个带可点击目录的 Markdown 文件，适合通读。
- **tree**：`<书名>/<编>/<章>.md` 三级结构 + `00 总目录.md`，用 Obsidian 双链导航，截图随章同编不丢图。
- 编名用阿拉伯数字前缀（`1 ` / `2 `）保证从上往下排序；章节数动态统计；两个脚本都只读源笔记、不改动源文件。

## 设计原则

1. **真实性优先**：宁可说"读不了"，也不用同题材文章拼凑。
2. **可验证**：音频、逐字稿、抽帧都留证据，笔记头部写明来源与时长吻合情况。
3. **诚实标注**：联网核查的结论与逐字稿分开写，搜索失败就如实说。
4. **不越界**：不替用户做破坏性操作，不删改原文件。

## 合规与免责声明

- 本 Skill（技能包）仅用于**个人学习与研究**。抓取平台内容请遵守对应平台的服务条款与当地法律。
- 转写依赖本地模型，音频不上传第三方服务；但下载与访问行为本身仍受平台规则约束。
- 请勿用于批量采集、再分发他人视频内容，或任何侵犯版权与隐私的用途。
- 判断框架里的"合规红线"部分（如真人肖像 / 声音授权、客户素材保密）请根据自身场景调整。

## License

MIT © 2026 Rain0916 — 见 [LICENSE](LICENSE)。
