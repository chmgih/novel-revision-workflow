# -*- coding: utf-8 -*-
"""台词重复检测（两段）。

一、同场复读：相邻两段台词，后一段把前一段几乎原样回一遍，且不带新信息。
    病形最重的是连着的两组（四段话只说一件事）。
    不算病：回声确认（口令、点名、复述数字）、对方没听清、说话人在下决心。

二、跨章同串：同一句台词里 --min 字以上的片段，在不同章里再次出现。
    不算病：制度原文、公文条款、口号、点名呼格。

用法：python dialogue_echo.py [作品根目录] [--min 7] [--top 30]
"""
import collections
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

Q = re.compile(u"[\u201c「]([^\u201c\u201d「」]+)[\u201d」]")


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


def hz(t):
    return re.findall(u"[\u4e00-\u9fff]", t)


def grams(s, n=3):
    j = "".join(hz(s))
    return set(j[i:i + n] for i in range(len(j) - n + 1))


def main():
    argv = sys.argv[1:]
    minlen = 7
    top = 30
    consumed = set()
    for i, a in enumerate(argv):
        if i + 1 >= len(argv):
            continue
        if a == "--min":
            minlen = int(argv[i + 1])
            consumed.add(i + 1)
        if a == "--top":
            top = int(argv[i + 1])
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = pos[0] if pos else "."
    live = find_live(root)

    adjacent = []
    where = collections.defaultdict(set)
    quotes = []

    for ch, p in chapters(live):
        lines = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n").split("\n")
        dl = [(i, l) for i, l in enumerate(lines) if Q.search(l)]

        for k in range(len(dl) - 1):
            i1, t1 = dl[k]
            i2, t2 = dl[k + 1]
            if i2 - i1 > 2:
                continue
            shared = grams(t1) & grams(t2)
            if len(shared) < 2:
                continue
            rest = [c for c in hz(t2) if c not in "".join(hz(t1))]
            if len(rest) > 6:
                continue
            adjacent.append((ch, i1 + 1, len(shared), len(rest),
                             t1.strip()[:40], t2.strip()[:40]))

        for i, l in dl:
            for q in Q.findall(l):
                body = "".join(hz(q))
                if len(body) < minlen:
                    continue
                quotes.append((ch, i + 1, body, q))
                for j in range(len(body) - minlen + 1):
                    where[body[j:j + minlen]].add(ch)

    # 把同一句里相邻的命中窗口拼成一段，避免一条长句拆成十几条
    runs = {}
    for ch, ln, body, q in quotes:
        hit = [j for j in range(len(body) - minlen + 1)
               if len(where[body[j:j + minlen]]) >= 2]
        if not hit:
            continue
        start = prev = hit[0]
        for nxt in hit[1:] + [None]:
            if nxt is not None and nxt == prev + 1:
                prev = nxt
                continue
            seg = body[start:prev + minlen]
            chs = set()
            for k in range(start, prev + 1):
                chs |= where[body[k:k + minlen]]
            old = runs.get(seg)
            if old is None or len(chs) > len(old[0]):
                runs[seg] = (chs, ln, q[:40])
            if nxt is None:
                break
            start = prev = nxt

    print(u"### 一、同场复读（候选 %d 组）" % len(adjacent))
    for ch, ln, ns, nr, a, b in adjacent[:top]:
        print(u"%03d:%d 共%d字·余%d字 %s → %s" % (ch, ln, ns, nr, a, b))

    dup = sorted(runs.items(), key=lambda kv: (-len(kv[1][0]), -len(kv[0])))
    print(u"\n### 二、跨章同串（%d 条，≥%d 字）" % (len(dup), minlen))
    for seg, (chs, ln, q) in dup[:top]:
        print(u"×%d章 %s  %s" % (len(chs), sorted(chs)[:10], q))


if __name__ == "__main__":
    main()
