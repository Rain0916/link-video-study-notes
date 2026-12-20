# -*- coding: utf-8 -*-
"""把链接学习笔记拆成 Obsidian 三级目录树：<书名>/<编>/<章>.md + 总目录 + 入口页。

用法：
    python build_obsidian_tree.py <配置文件.json>

配置文件结构见 assets/obsidian_config.example.json。路径、章节清单、
导读、总目录文案全部从配置读取；截图按配置里的映射自动搬进对应编；
章节数动态统计。脚本本身不含任何个人路径、笔记名或日期。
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


def safe_name(title):
    """Windows 文件名非法字符替换。"""
    return re.sub(r'[\\/:*?"<>|]', lambda m: {
        ":": "：", "?": "？", "*": "·", "/": "／", "\\": "＼",
        '"': "“", "<": "〈", ">": "〉", "|": "｜",
    }[m.group(0)], title)


def chapter_body(text, chapter_title):
    """一级标题换成章标题，其余标题原样保留（章内形成 二/三级标题）。"""
    out = []
    done = False
    for line in text.splitlines():
        if re.match(r"^#\s+\S", line):
            if not done:
                out.append("# " + chapter_title)
                done = True
            # 忽略源文件里剩余的其它一级标题
        else:
            out.append(line)
    if not done:
        out.insert(0, "# " + chapter_title)
    return "\n".join(out).strip() + "\n"


def main():
    if len(sys.argv) < 2:
        print("用法: python build_obsidian_tree.py <配置文件.json>")
        sys.exit(1)
    cfg = load_config(sys.argv[1])
    src, vault = cfg["src"], cfg["vault"]
    book_title = cfg.get("book_title", "学习笔记")
    root = os.path.join(vault, book_title)
    entry = os.path.join(vault, book_title + ".md")
    os.makedirs(root, exist_ok=True)

    # 截图搬进对应编的文件夹（映射写在配置里，不写死）
    # 配置格式: "screenshot_moves": [{"folder": "主题_截图", "book": "1 主题分类一"}]
    for move in cfg.get("screenshot_moves", []):
        folder, part = move.get("folder"), move.get("book")
        s = os.path.join(vault, folder)  # build_obsidian_book.py 已复制到库根
        d = os.path.join(root, part, folder)
        if os.path.isdir(s):
            os.makedirs(os.path.dirname(d), exist_ok=True)
            if os.path.exists(d):
                shutil.rmtree(d)
            shutil.move(s, d)

    total = sum(len(p["chapters"]) for p in cfg["books"])
    toc = [
        "# %s · 总目录\n\n" % book_title,
        "> 链接分析学习 · 三级目录结构\n",
        "> 一级：%s　二级：各编主题　三级：每章笔记\n\n" % book_title,
        "> 收录范围：%s｜共 %d 章\n\n" % (cfg.get("date_range", "自行填写"), total),
        "\n## 凡例\n\n",
        "- 每章来自视频真实音频流的离线逐字转写；页面简介、分享文案、平台 AI 章节摘要不算正文。\n",
        "- 每章保留原始元信息、ASR 校正表、画面字幕核对与联网核查标注。\n",
        "- 配图与对应章放在同一编的文件夹里，图片引用不会断。\n",
        "- 本目录为分类整理副本，未改动源文件。\n",
        "\n---\n\n## 目录\n\n",
    ]

    count = 0
    for part in cfg["books"]:
        folder = os.path.join(root, part["name"])
        os.makedirs(folder, exist_ok=True)
        toc.append("## %s\n\n" % part["name"])
        toc.append("> %s\n\n" % part.get("intro", ""))
        for ch in part["chapters"]:
            raw = open(os.path.join(src, ch["file"]), encoding="utf-8").read()
            md = safe_name(ch["title"]) + ".md"
            with open(os.path.join(folder, md), "w", encoding="utf-8") as f:
                f.write(chapter_body(raw, ch["title"]))
            toc.append("- [[%s]]\n" % md[:-3])
            count += 1
        toc.append("\n")

    with open(os.path.join(root, "00 总目录.md"), "w", encoding="utf-8") as f:
        f.write("".join(toc))

    # 库根原单文件改为入口页，双链跳转到目录树
    with open(entry, "w", encoding="utf-8") as f:
        f.write(
            "# %s\n\n已按主题拆成三级目录：\n\n" % book_title
            + "- [[00 总目录|打开%s总目录]]\n" % book_title
            + "- 目录位置：`%s/`\n" % book_title
        )

    print("CHAPTERS=%d" % count)
    print("ROOT=%s" % root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        print("  %s/  (%d md, %d subdirs)" % (
            rel, len([x for x in filenames if x.endswith('.md')]), len(dirnames)))


if __name__ == "__main__":
    main()
