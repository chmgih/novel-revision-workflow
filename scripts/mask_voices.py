# -*- coding: utf-8 -*-
"""声口遮名尺：把台词从旁白里抽出来，按说话人聚合，量"换个名字还认得出是谁在说吗"。

用法:
    python mask_voices.py [ROOT] --names "甲,乙,丙" [--min-lines 8] [--show 30]

思路不是让机器判风格，而是给出三样东西：
  1. 每个角色的台词数、平均字长、问句率、语气词率、平均分句数；
  2. 特征最接近的 8 对角色（距离 <0.18 标"高危"）；
  3. 抽样台词（`--show` 条/人，默认 0＝不抽样），供人盲读。

说话人归属：一段台词里**恰好出现一个名字**才归给这个人；出现两个或零个记为"未知"。
宁可漏掉，不要乱记——错误的归属会让相似度全盘失真。
--names 要把同一人的所有称法都写进去（本名、绰号、职务），否则会漏掉大半台词。
"""
import glob
import io
import os
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

QUOTE = re.compile(u"[“「]([^”」]+)[”」]")
PARTICLES = u"吧啊呢嘛呀哦嗯唉呗啦哈么"
QWORDS = u"吗|呢|怎么|什么|哪|谁|几|多少|是不是|要不要|能不能|会不会"
SPLIT = re.compile(u"[，。！？；：…、]")


def find_live(root):
    p = os.path.join(root, u"正文")
    return p if os.path.isdir(p) else root


def chapters(live):
    hits = []
    for pat in (u"卷*/*.md", u"*.md"):
        hits.extend(glob.glob(os.path.join(live, pat)))
    seen, out = set(), []
    for p in hits:
        rp = os.path.realpath(p)
        if rp in seen:
            continue
        seen.add(rp)
        m = re.search(u"第0*(\\d+)章", os.path.basename(p))
        if m:
            out.append((int(m.group(1)), p))
    out.sort()
    return [p for _, p in out]


def read(p):
    t = io.open(p, encoding="utf-8", newline="").read()
    return t.replace("\r\n", "\n")


def paragraphs(text):
    return [ln for ln in text.split("\n") if ln.strip()]


def speaker_of(para, names):
    """整段里出现的人名集合。恰好一个才算数。"""
    found = [n for n in names if n in para]
    if len(found) == 1:
        return found[0]
    return u"未知"


def make_vocative(names):
    # 只剥"已知名字＋逗号"开头的称呼，避免把"你走吧，"这类正常起句一起削掉
    if not names:
        return None
    return re.compile(u"^(?:%s)[，、]" % u"|".join(re.escape(n) for n in names))


def clean(line, voc):
    if voc:
        line = voc.sub(u"", line)
    return line.strip()


def feats(lines):
    n = len(lines)
    chars = sum(len(re.sub(u"\\s", u"", l)) for l in lines)
    q = sum(1 for l in lines if re.search(u"[？?]", l) or re.search(QWORDS, l))
    exc = sum(1 for l in lines if re.search(u"[！!]", l))
    part = sum(len(re.findall(u"[%s]" % PARTICLES, l)) for l in lines) / float(max(chars, 1)) * 100
    seg = sum(len([s for s in SPLIT.split(l) if s.strip()]) for l in lines) / float(max(n, 1))
    return {
        u"条数": n,
        u"均长": chars / float(max(n, 1)),
        u"问句%": q * 100.0 / max(n, 1),
        u"叹句%": exc * 100.0 / max(n, 1),
        u"语气词‰": part * 10,
        u"分句/条": seg,
    }


def dist(a, b, span):
    """归一化特征距离，0 最近。span 是全体的极差，用来抹平量纲。"""
    ks = [u"均长", u"问句%", u"叹句%", u"语气词‰", u"分句/条"]
    s = 0.0
    for k in ks:
        s += abs(a[k] - b[k]) / max(span[k], 1e-6)
    return s / len(ks)


def main():
    argv = sys.argv[1:]
    names, min_lines, show = [], 8, 0
    consumed = set()
    for i, a in enumerate(argv):
        if i + 1 >= len(argv):
            continue
        if a == "--names":
            names = [x.strip() for x in re.split(u"[，,|、；;]", argv[i + 1]) if x.strip()]
            consumed.add(i + 1)
        if a == "--min-lines":
            min_lines = int(argv[i + 1])
            consumed.add(i + 1)
        if a == "--show":
            show = int(argv[i + 1])
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = pos[0] if pos else "."

    if not names:
        print(u"必须给 --names \"甲,乙,丙\"，否则说话人认不出来。")
        return
    voc = make_vocative(names)

    live = find_live(root)
    files = chapters(live)
    if not files:
        print(u"没找到章节文件，检查 ROOT。")
        return

    lines = defaultdict(list)
    for p in files:
        for para in paragraphs(read(p)):
            who = speaker_of(para, names)
            for q in QUOTE.findall(para):
                q = clean(q, voc)
                if len(re.sub(u"\\s", u"", q)) < 2:
                    continue
                lines[who].append(q)

    rows = {}
    for who, ls in lines.items():
        if who == u"未知" or len(ls) < min_lines:
            continue
        rows[who] = feats(ls)

    if len(rows) < 2:
        print(u"够条数的角色不足 2 个，调小 --min-lines 或检查 --names。")
        return

    span = {}
    for k in (u"均长", u"问句%", u"叹句%", u"语气词‰", u"分句/条"):
        vals = [r[k] for r in rows.values()]
        span[k] = max(vals) - min(vals)

    print(u"### 声口特征（台词数 ≥ %d）" % min_lines)
    print(u"%-10s %6s %7s %7s %7s %9s %8s" % (u"角色", u"条数", u"均长", u"问句%", u"叹句%", u"语气词‰", u"分句/条"))
    order = sorted(rows.items(), key=lambda kv: -kv[1][u"条数"])
    for who, r in order:
        print(u"%-10s %6d %7.1f %7.1f %7.1f %9.2f %8.2f" % (
            who, r[u"条数"], r[u"均长"], r[u"问句%"], r[u"叹句%"], r[u"语气词‰"], r[u"分句/条"]))

    pairs = []
    for i in range(len(order)):
        for j in range(i + 1, len(order)):
            a, b = order[i], order[j]
            pairs.append((dist(a[1], b[1], span), a[0], b[0]))
    pairs.sort()
    print(u"")
    print(u"### 最可能认错的组合（距离越小越像）")
    for d, a, b in pairs[:8]:
        flag = u"← 高危" if d < 0.18 else u""
        print(u"  %.3f  %s / %s  %s" % (d, a, b, flag))
    print(u"")
    print(u"提示：距离小不代表要改。先遮住名字读这几对的高危台词，")
    print(u"      如果读三句就分不清谁是谁，才动；只差在说话内容上的不算。")

    if show:
        print(u"")
        print(u"### 抽样台词")
        for who, r in order:
            print(u"--- %s ---" % who)
            for l in lines[who][:show]:
                print(u"  " + l)
            print(u"")


if __name__ == "__main__":
    main()
