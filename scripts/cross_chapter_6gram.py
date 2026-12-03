# -*- coding: utf-8 -*-
"""跨章同形：同一个 N 字串出现在 ≥M 章（默认 6 字 / 3 章）。

用途：抓"自己抄自己"。数字是诊断线，重点看内容是不是**重演**：
  - 制度原文、口令、公文条款出现在多章，是应当的；
  - 动作句、比喻、转场句跨章重复，才是病。
改完一批后这个数字**只许降不许升**；升了，先查是不是自己的改动造了新串
（改数量词、量词、称呼最容易撞）。

用法：python cross_chapter_6gram.py [作品根目录] [--n 6] [--min-chapters 3] [--top 20]
"""
import collections
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def find_live(root):
    live = os.path.join(root, "正文")
    if os.path.isdir(live) and glob.glob(os.path.join(live, "**", "*.md"), recursive=True):
        return live
    return root


def chapters(live):
    seen = set()
    for pat in (os.path.join(live, "卷*", "*.md"), os.path.join(live, "*.md")):
        for p in sorted(glob.glob(pat)):
            m = re.search(r"第0*(\d+)章", os.path.basename(p))
            if not m or p in seen:
                continue
            seen.add(p)
            yield int(m.group(1)), p


def main():
    argv = sys.argv[1:]
    n, min_ch, top = 6, 3, 20
    consumed = set()
    for i, a in enumerate(argv):
        if i + 1 >= len(argv):
            continue
        if a == "--n":
            n = int(argv[i + 1])
            consumed.add(i + 1)
        if a == "--min-chapters":
            min_ch = int(argv[i + 1])
            consumed.add(i + 1)
        if a == "--top":
            top = int(argv[i + 1])
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = pos[0] if pos else "."
    live = find_live(root)

    where = collections.defaultdict(set)
    nch = 0
    for ch, p in chapters(live):
        nch += 1
        txt = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        # 只在句子内部取串：跨句、跨段的串没有意义，全是噪声
        for sent in re.split(u"[。！？…\n]+", txt):
            body = u"".join(re.findall(u"[\u4e00-\u9fff]", sent))
            for i in range(len(body) - n + 1):
                where[body[i:i + n]].add(ch)

    if nch == 0:
        print("没找到章节。检查目录与文件名（需含「第N章」）。")
        return

    hits = sorted(((len(v), k, sorted(v)) for k, v in where.items() if len(v) >= min_ch),
                  reverse=True)
    print(u"### 跨章同形  %d 字串 / ≥%d 章   章数 %d" % (n, min_ch, nch))
    print(u"不同字串 %d 个｜命中 %d 个" % (len(where), len(hits)))
    for cnt, g, chs in hits[:top]:
        print(u"%s  ×%d章  %s" % (g, cnt, chs[:12]))


if __name__ == "__main__":
    main()
