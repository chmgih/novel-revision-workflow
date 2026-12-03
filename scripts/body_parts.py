# -*- coding: utf-8 -*-
"""身体部位拟人动作（诊断线）。

病形＝把身上某处当施事，派一个它做不到的动作：
  甲 方向性位移：往颈里缩／往里收（皮肉不会往里走）
  乙 精确量位移：缩了一寸／缩了一截（皮肉没有可量的距离）
  丙 自主前缀：那块地方自己紧（给部位派"自己"）
  丁 心里那处"掉了一截／塌了一截"（部位当物体往下掉）

真反应（紧、发麻、绷、跳、抽、缩成团、心往下一沉）不算病。
只许降不许升。用法：python body_parts.py [作品根目录] [--limit 每条最多列出多少]
"""
import glob
import io
import os
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

PARTS = (u"后颈|脖|颈|心口|心窝|胸口|肩胛|脊背|后背|头皮|耳根|太阳穴|"
         u"指尖|掌心|嗓子|喉咙|喉结|胃|肚|膝盖")

F = {
    u"甲·部位往里缩": re.compile(u"(?:%s)[^。]{0,8}往里(?:缩|收|凹|钻|退)" % PARTS),
    u"乙·部位缩了量": re.compile(u"(?:%s)[^。]{0,8}缩了[半一二三四五六七八九十两]?" % PARTS),
    u"丙·部位自己动": re.compile(u"(?:%s)[^。]{0,10}，?[^。]{0,4}自己(?:紧|缩|收|跳|抽|鼓|挪|往)" % PARTS),
    u"丁·部位掉一截": re.compile(u"(?:那块地方|那一小块|那一点|心里)[^。]{0,6}(?:往下)?(?:掉|塌|沉)了[一][截沉]"),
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
    limit = 0  # 0 = 不限
    if "--limit" in argv:
        i = argv.index("--limit")
        limit = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    root = argv[0] if argv and not argv[0].startswith("-") else "."
    live = find_live(root)
    rows = Counter()
    hits = set()
    total = 0
    shown = 0
    for ch, p in chapters(live):
        total += 1
        t = io.open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
        for k, r in F.items():
            for m in r.finditer(t):
                rows[k] += 1
                hits.add((ch, m.start()))
                if not limit or shown < limit:
                    shown += 1
                    print(u"%s %03d  %s" % (k, ch, t[max(0, m.start() - 14):m.end() + 6].replace("\n", " ")))

    print()
    if total == 0:
        print("没找到章节。检查目录与文件名（需含「第N章」）。")
        return
    for k in F:
        print(u"%s  %d 处" % (k, rows[k]))
    print(u"合计 %d 处（按位置去重；同一句可能被多族命中。诊断线：命中不等于都要改，逐句读判）" % len(hits))


if __name__ == "__main__":
    main()
