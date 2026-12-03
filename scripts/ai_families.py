# -*- coding: utf-8 -*-
"""十二族 AI 味密度扫描（词面近似尺，只提示不判定）。

用法:
    python ai_families.py [ROOT] [--top 3] [--family F3]

ROOT 下若有 正文/ 则扫 正文/，否则扫 ROOT。
输出每族命中数、每万字的密度、命中率最高的几章，用于横向比较和
前后两批之间的趋势（同一族数字持续下降才是真在收敛）。
注意：这是**密度尺**，不是判据。命中的句子大多数是正常的，
真正要读的是"同一族在相邻段落里反复出现"和"改完数字反升"。
"""
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

FAMILIES = {
    "F1 否定转折": [r"不是[^，。！？、]{1,14}(?:[，、](?:而|也|就)?|(?:而|也|就))是", r"并不是[^，。]{1,12}[，]?(?:而是|只是)"],
    "F2 四短拍": [r"[^。！？\n]{1,6}。\s*[^。！？\n]{1,6}。\s*[^。！？\n]{1,6}。\s*[^。！？\n]{1,6}。"],
    "F3 了一X尾": [r"了[一那此][个阵会儿下声眼步句]"],
    "F4 明喻词": [r"(?:像是|仿佛|好似|宛如|犹如|如同)"],
    "F5 时间指示": [r"(?:这时候|那一刻|那一瞬|下一瞬|片刻后|半晌后|不知过了多久)"],
    "F6 无主句起": [r"(?:^|。)(?:忽然|突然|猛然|这才|于是|终于|后来|现在|当时)?"
                 r"(?:看|听|闻|想|猜|知道|明白|觉得|发现|意识到)[得到出着]?"],
    "F7 很加形容": [r"很[好大小多少久快慢轻重远近高低深浅长短]"],
    "F8 把字句": [r"把[^，。]{1,10}(?:往|向|朝|到)[^，。]{1,10}"],
    "F9 感官开头": [r"(?:^|。)\s*[^。\n]{0,3}(?:空气|风|光|声音|味道|气息|温度)[^。\n]{0,8}(?:变|淡|浓|静|凉|热|沉|紧)"],
    "F10 句尾的了": [r"[^，。！？\n]{2,12}的了[。！？]"],
    "F11 顿号清单": [r"[^，。\n]{1,8}、[^，。\n]{1,8}、[^，。\n]{1,8}"],
    "F12 重复主语": [r"(?:^|。)(他|她|它|我|你)[^。]{1,12}。\1[^。]{1,12}。"],
}


def find_live(root):
    p = os.path.join(root, "正文")
    return p if os.path.isdir(p) else root


def chapters(live):
    hits = []
    for pat in ("卷*/*.md", "*.md"):
        hits.extend(glob.glob(os.path.join(live, pat)))
    seen = {}
    for p in hits:
        rp = os.path.realpath(p)
        if rp in seen:
            continue
        seen[rp] = p
    out = []
    for p in seen.values():
        m = re.search(r"第0*(\d+)章", os.path.basename(p))
        if m:
            out.append((int(m.group(1)), p))
    out.sort()
    return [p for _, p in out]


def read(p):
    t = io.open(p, encoding="utf-8", newline="").read()
    return t.replace("\r\n", "\n")


def strip_quotes(t):
    # 旁白尺：把引号内的话替换掉，只量叙述
    return re.sub(r"[“「][^”」]*[”」]", "口" * 2, t)


def main():
    argv = sys.argv[1:]
    top = 3
    only = None
    consumed = set()
    for i, a in enumerate(argv):
        if a == "--top" and i + 1 < len(argv):
            top = int(argv[i + 1])
            consumed.add(i + 1)
        if a == "--family" and i + 1 < len(argv):
            only = argv[i + 1].upper()
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = pos[0] if pos else "."

    live = find_live(root)
    files = chapters(live)
    if not files:
        print("没找到章节文件，检查 ROOT。")
        return

    compiled = {}
    for fam, pats in FAMILIES.items():
        code = fam.upper().split()[0]
        if only and code != only:
            continue
        compiled[fam] = [re.compile(p, re.M) for p in pats]
    if only and not compiled:
        print("--family 要写族号：%s" % " ".join(sorted(f.split()[0] for f in FAMILIES)))
        return

    total_chars = 0
    fam_total = dict((f, 0) for f in compiled)
    fam_chaps = dict((f, []) for f in compiled)

    for p in files:
        t = strip_quotes(read(p))
        n = len(re.sub(r"\s", "", t))
        total_chars += n
        for fam, rxs in compiled.items():
            c = sum(len(rx.findall(t)) for rx in rxs)
            if c:
                fam_total[fam] += c
                fam_chaps[fam].append((c, c * 10000.0 / max(n, 1), os.path.basename(p)))

    print("样本：%d 章，%d 字（旁白，已剥引号）" % (len(files), total_chars))
    print("")
    print("%-14s %8s %10s  %s" % ("族", "命中", "每万字", "命中率最高的章"))
    rows = sorted(fam_total.items(), key=lambda kv: -kv[1])
    for fam, c in rows:
        per = c * 10000.0 / max(total_chars, 1)
        tops = sorted(fam_chaps[fam], reverse=True)[:top]
        tail = "  ".join("%s×%d" % (os.path.splitext(name)[0], cnt) for cnt, _, name in tops)
        print("%-14s %8d %10.2f  %s" % (fam, c, per, tail))
    print("")
    print("提醒：密度高不等于有病。先读命中率最高的那几章，")
    print("      看同一族是不是在相邻段落里反复落地；单独出现的一律放过。")


if __name__ == "__main__":
    main()
