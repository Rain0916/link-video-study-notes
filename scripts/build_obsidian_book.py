# -*- coding: utf-8 -*-
"""把链接学习笔记汇编成 Obsidian 书籍式单文件（带可点击目录）。

用法：
    python build_obsidian_book.py <配置文件.json>

配置文件结构见 assets/obsidian_config.example.json。所有路径、章节清单、
导读文字都从配置读取，脚本本身不含任何个人路径或笔记名。
"""
import os
import re
import sys
import json
import shutil


def load_config(path):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    for key in ("src", "vault", "books"):
        if not cfg.get(key):
            raise ValueError("配置缺少必填字段: " + key)
    return cfg


def screenshot_dirs(src):
    """自动检测笔记源目录下所有 *_截图 子目录，不写死具体名字。"""
    if not os.path.isdir(src):
        return []
    return [d for d in os.listdir(src)
            if d.endswith("_截图") and os.path.isdir(os.path.join(src, d))]


def shift_headings(text, chapter_title):
    """原一级标题换成章节标题；其余标题统一降两级，代码块内不动。"""
    out = []
    in_fence = False
    replaced = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence and re.match(r"^#\s+\S", stripped):
            out.append("### " + chapter_title)
            replaced = True
        elif not in_fence and re.match(r"^#{2,6}\s+\S", stripped):
            out.append("##" + line)
        else:
            out.append(line)
    if not replaced:
        out.insert(0, "### " + chapter_title)
    return "\n".join(out).rstrip()


def main():
    if len(sys.argv) < 2:
        print("用法: python build_obsidian_book.py <配置文件.json>")
        sys.exit(1)
    cfg = load_config(sys.argv[1])
    src, vault = cfg["src"], cfg["vault"]
    book_title = cfg.get("book_title", "学习笔记")
    dst = os.path.join(vault, book_title + ".md")
    os.makedirs(vault, exist_ok=True)

    # 截图复制到库，保证相对路径引用不失效
    for folder in screenshot_dirs(src):
        s = os.path.join(src, folder)
        d = os.path.join(vault, folder)
        if os.path.isdir(s) and not os.path.exists(d):
            shutil.copytree(s, d)

    total = sum(len(p["chapters"]) for p in cfg["books"])
    front = [
        "# %s\n\n" % book_title,
        "> %s\n" % cfg.get("subtitle", "链接分析学习 · 书籍式汇编本"),
        "> 收录范围：%s｜共 %d 章｜按内容主题分类\n\n" % (cfg.get("date_range", "自行填写"), total),
        "## 凡例\n\n",
        "- 每章来自视频真实音频流的离线逐字转写；页面简介、分享文案、平台 AI 章节摘要不算正文。\n",
        "- 按内容主题分类，同类收在同一编；编有导读、章有编号，目录条目可点击跳转。\n",
        "- 每章保留原笔记的证据链：音频时长核对、ASR 校正表、画面字幕核对、联网核查标注。\n",
        "- 配图与对应章放在同目录的 `*_截图/` 文件夹中，与原笔记共用一套图。\n",
        "- 本册为汇编副本，不改动源文件。\n",
        "\n---\n\n## 目录\n\n",
    ]

    parts = ["".join(front)]
    for part in cfg["books"]:
        parts.append("- [[#%s]]\n" % part["name"])
        for ch in part["chapters"]:
            parts.append("  - [[#%s]]\n" % ch["title"])
        parts.append("\n")
    parts.append("\n---\n\n")

    count = 0
    for part in cfg["books"]:
        parts.append("## %s\n\n" % part["name"])
        parts.append("> %s\n\n" % part.get("intro", ""))
        for ch in part["chapters"]:
            path = os.path.join(src, ch["file"])
            if not os.path.isfile(path):
                raise FileNotFoundError(path)
            raw = open(path, encoding="utf-8").read()
            parts.append(shift_headings(raw, ch["title"]))
            parts.append("\n\n---\n\n")
            count += 1

    with open(dst, "w", encoding="utf-8") as f:
        f.write("".join(parts))

    print("CHAPTERS=%d" % count)
    print("OUTPUT=%s" % dst)
    print("BYTES=%d" % os.path.getsize(dst))


if __name__ == "__main__":
    main()
