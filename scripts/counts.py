# -*- coding: utf-8 -*-
"""硬账：章数／非空白字数／段数／引号／破折号／冒号／分号／省略号串／句数。

用法：
    python counts.py [作品根目录] [--json out.json] [--min-words 2000]
作品根目录下应有 正文/ 或直接就是章节目录；章节文件名需含「第N章」。
--min-words 是短章告警线（默认 2000，按这部稿子自己的口径调），只影响提示，不影响统计。
"""
import io
import json
import os
import re
import sys
import glob

sys.stdout.reconfigure(encoding="utf-8")

DASH = "[—－–]"


def find_live(root):
    live = os.path.join(root, "正文")
    if os.path.isdir(live) and glob.glob(os.path.join(live, "**", "*.md"), recursive=True):
        return live
    return root


def chapters(live):
    pats = [os.path.join(live, "卷*", "*.md"), os.path.join(live, "*.md")]
    seen = set()
    for pat in pats:
        for p in glob.glob(pat):
            m = re.search(r"第0*(\d+)章", os.path.basename(p))
            if not m or p in seen:
                continue
            seen.add(p)
            yield int(m.group(1)), p


def stats(text):
    paras = [x for x in text.split("\n") if x.strip() and not x.strip().startswith("#")]
    sent = [x for x in re.split(u"[。！？…]+", text)
            if re.sub(u"\\s|　|[”“、，：；]", "", x)]
    return dict(
        nw=len(re.sub(r"\s", "", text)),
        para=len(paras),
        qo=text.count(u"“") + text.count(u"「"),
        qc=text.count(u"”") + text.count(u"」"),
        dash=len(re.findall(DASH, text)),
        colon=text.count(u"："),
        semi=text.count(u"；"),
        ell=len(re.findall(u"…+", text)),
        sent=len(sent),
    )


def main():
    argv = sys.argv[1:]
    out = None
    min_words = 2000
    consumed = set()
    for i, a in enumerate(argv):
        if i + 1 >= len(argv):
            continue
        if a == "--json":
            out = argv[i + 1]
            consumed.add(i + 1)
        if a == "--min-words":
            min_words = int(argv[i + 1])
            consumed.add(i + 1)
    args = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = args[0] if args else "."
    live = find_live(root)

    chs = list(chapters(live))
    nums = [ch for ch, _ in chs]
    dup = sorted(set(n for n in nums if nums.count(n) > 1))

    # 口径自检：扫不到的章比扫得到的更危险
    matched = set(os.path.realpath(p) for _, p in chs)
    missed = [os.path.relpath(os.path.join(d, f), live)
              for d, _, fs in os.walk(live) for f in fs
              if f.endswith(".md") and re.search(r"第0*(\d+)章", f)
              and os.path.realpath(os.path.join(d, f)) not in matched]

    per = {}
    tot = {}
    for ch, p in sorted(chs):
        t = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        d = stats(t)
        per[ch] = d
        for k, v in d.items():
            tot[k] = tot.get(k, 0) + v

    if not per:
        print("没找到章节。检查目录与文件名（需含「第N章」）。")
        return

    print("章数 %d（文件 %d）" % (len(per), len(chs)))
    if missed:
        print("*** 这些文件带章号却没被扫到：%s（多半在 正文/ 的根层、子目录，或目录以「章」开头；跨章尺不会看它们，台账按本口径记） ***"
              % missed[:6])
    if dup:
        print("*** 章号重复：%s。重号的章会被合并统计，跨章尺也会把两章当成一章 ***" % dup)
    for k in ["nw", "para", "qo", "qc", "dash", "colon", "semi", "ell", "sent"]:
        print("%-6s %d" % (k, tot[k]))

    ws = sorted(((v["nw"], k) for k, v in per.items()))
    print("\n最短 %d 字（第%d章）｜最长 %d 字（第%d章）｜均值 %d 字"
          % (ws[0][0], ws[0][1], ws[-1][0], ws[-1][1], tot["nw"] // len(per)))
    short = [(k, w) for w, k in ws if w < min_words]
    if short:
        print("低于 %d 字的章：%s" % (min_words, short))

    if tot["qo"] != tot["qc"]:
        print("\n*** 引号开闭不等：开 %d 闭 %d，先查被改坏的对话 ***" % (tot["qo"], tot["qc"]))

    if out:
        json.dump(per, io.open(out, "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True)
        print("\nsaved %s" % out)


if __name__ == "__main__":
    main()
