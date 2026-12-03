# -*- coding: utf-8 -*-
"""段首时间状语开句（诊断线）。

病形：段首拿一个时间词当镜头，逗号/句号之后才起主体或动作。
        "天擦黑，伙计来叫他。"
        "第二天，他把报告交了上去。"
判据：**这一段有没有别的实物可借？有＝病（改成实物开句）；没有＝时间词可以用。**
      全书的作息拍子（早上出门、中午吃饭）不必清——删光了，世界就没有作息。

用法：python time_openers.py [作品根目录] [每族最多列出条数，默认 30]
"""
import collections
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

FAMILIES = {
    u"甲·天光": u"天擦黑|天已经擦黑|天已擦黑|天黑了|天黑透|天已经黑透|天没黑透|天暗|天暗下来|"
                 u"天没亮|天还没亮|天刚亮|天亮|天光|天色",
    u"乙·日序": u"第二天|次日|隔天|隔了一天|头一天|头天|这天|那一天|这一天|那天|昨儿|昨天",
    u"丙·钟点": u"清早|早晨|早上|一大清早|晌午|中午|午后|下午|傍晚|入夜|夜里|半夜|三更|后晌|黄昏|凌晨",
    u"丁·缓冲": u"过了一会儿|不多时|半晌|好一会儿|过了些时候|过了几天|过了两天|三天后|两天后|一周后",
}

# 段首可有缩进（全角空格、普通空格或没有），时间词必须紧跟在缩进后
RX = {k: re.compile(u"^[\\s\u3000]*(?:%s)[^，。]{0,8}?[，。]" % v) for k, v in FAMILIES.items()}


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
    limit = 30
    rest = sys.argv[1:]
    # 任意位置出现的纯数字当作"每族条数"
    for i, a in enumerate(rest):
        if a.isdigit():
            limit = int(a)
            rest = rest[:i] + rest[i + 1:]
            break
    root = rest[0] if rest and not rest[0].startswith("-") else "."
    live = find_live(root)

    tot = collections.Counter()
    rows = collections.defaultdict(list)
    nch = 0
    for ch, p in chapters(live):
        nch += 1
        txt = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        for i, raw in enumerate(txt.split("\n"), 1):
            for name, rx in RX.items():
                if rx.match(raw):
                    tot[name] += 1
                    rows[name].append((ch, i, raw.strip()[:38]))

    print(u"### 段首时间状语开句（诊断线）  章数 %d" % nch)
    if nch == 0:
        print("没找到章节。检查目录与文件名（需含「第N章」）。")
        return
    for name in FAMILIES:
        print(u"%-10s 全 %4d 处｜章 %3d" % (name, tot[name], len(set(x[0] for x in rows[name]))))
    print(u"合计 %d 处" % sum(tot.values()))
    for name in FAMILIES:
        if not rows[name]:
            continue
        print(u"\n--- %s ---" % name)
        for ch, i, s in rows[name][:limit]:
            print(u"%03d:%d %s" % (ch, i, s))


if __name__ == "__main__":
    main()
