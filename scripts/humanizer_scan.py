# -*- coding: utf-8 -*-
"""篇章层绕法扫描（Humanizer 十式里能机械化的部分）。

十式：
  甲 假对比   不是A（而/也/就）是B，含不带"而"的"不是A，是B"
  乙 判词点破 这是…的意思／无异于／意味着／足以证明／可见
  丙 戏剧碎片 同段三连短句（每句 ≤5 字）
  丁 句首复读 同段连续三句同一主语开头
  戊 限定堆叠 也许/可能/似乎/好像 同句两见
  己 书面套语 进行/随着/足以/不禁/缓缓/默默/宛如/仿佛/彰显/诠释/见证
  庚 四字排比 四字、四字、四字
  辛 层叠的   一句里三个"的"，中间不超过六字
  壬 段末判词 段尾"这就是…的道理/意思/规矩"
  癸 起句铺垫 段首"要说/提到/谈起/说到/别看/单说"

只扫**旁白**：台词整段剥掉不计。台词层要单算，用 `mask_voices.py` 或直接派读者。
`--names` 只影响丁式（句首复读）：不给名字，就只能量到"他／她／它"开头的复读。
用法：python humanizer_scan.py [作品根目录] [--names "张三|李四"] [--top 40]
"""
import collections
import glob
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

Q = u"(?:\u201c[^\u201c\u201d]*\u201d|\u300c[^\u300c\u300d]*\u300d)"
MODAL = u"也许|可能|大概|似乎|像是|好像|或许|多半"


def build(names):
    subj = u"他|她|它" + ((u"|" + names) if names else "")
    return {
        u"甲·假对比": [r"不是[^。”」，。！？]{1,14}(?:[，、](?:而|也|就)?|(?:而|也|就))是"],
        u"乙·判词点破": [r"这就是[^。]{1,12}的(?:意思|道理|规矩)", r"无异于",
                        r"足以(?:证明|说明)", r"标志着", r"意味着",
                        r"可见[^。]{0,6}(?:就|才|是)", r"(?:这|那|他|她|它)说明(?![儿白])"],
        u"丙·戏剧碎片": [r"(?:^|。)(?:[^。]{1,5}。){3}"],
        u"丁·句首复读": [r"(?:^|。)(%s)[^。]{1,14}。\1[^。]{1,14}。\1" % subj],
        u"戊·限定堆叠": [r"(?:%s)[^。]{0,10}(?:%s)" % (MODAL, MODAL)],
        u"己·书面套语": [r"进行(?:了)?", r"随着", r"通过[^。]{1,10}的(?:方式|途径|办法)",
                        r"足以", r"不禁", r"缓缓", r"默默", r"宛如", r"仿佛",
                        r"彰显", r"诠释", r"见证", r"诉说着", r"无声地"],
        u"庚·四字排比": [r"[\u4e00-\u9fa5]{4}、[\u4e00-\u9fa5]{4}、[\u4e00-\u9fa5]{4}"],
        u"辛·层叠的": [r"的[^。，；]{0,6}的[^。，；]{0,6}的"],
        u"壬·段末判词": [r"(?:这|那)(?:就是|是)[^。]{1,16}的(?:道理|意思|规矩|事|分寸)。?$"],
        u"癸·起句铺垫": [r"^(?:让我们|要说|提到|谈起|说到|别看|单说)[^，。]{1,8}[，。]"],
    }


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
    names = None
    top = 40
    consumed = set()
    for i, a in enumerate(argv):
        if i + 1 >= len(argv):
            continue
        if a == "--names":
            names = re.sub(u"[，,|、；;]", u"|", argv[i + 1].strip()) or None
            consumed.add(i + 1)
        if a == "--top":
            top = int(argv[i + 1])
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i not in consumed and not a.startswith("-")]
    root = pos[0] if pos else "."
    live = find_live(root)
    fams = build(names)

    tot = collections.Counter()
    per = collections.defaultdict(list)
    nch = 0
    for ch, p in chapters(live):
        nch += 1
        txt = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        for i, raw in enumerate(txt.split("\n"), 1):
            body = raw.strip()
            if not body or body.startswith("#"):
                continue
            narration = re.sub(Q, u"", body)
            for name, pats in fams.items():
                for pat in pats:
                    for m in re.finditer(pat, narration):
                        tot[name] += 1
                        per[name].append((ch, i, m.group(0)))

    print(u"### 篇章绕法（旁白·诊断线）  章数 %d" % nch)
    if nch == 0:
        print("没找到章节。检查目录与文件名（需含「第N章」）。")
        return
    for name in fams:
        print(u"%-14s 全 %4d 处｜章 %3d" % (name, tot[name], len(set(x[0] for x in per[name]))))
    print(u"合计 %d 处" % sum(tot.values()))
    for name in fams:
        if not per[name]:
            continue
        print(u"--- %s（前 %d）" % (name, top))
        for ch, i, s in per[name][:top]:
            print(u"   %03d:%d  %s" % (ch, i, s))


if __name__ == "__main__":
    main()
