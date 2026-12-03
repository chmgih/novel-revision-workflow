# -*- coding: utf-8 -*-
"""单字形容词占名词位扫描（判据：作谓语＝可；被按进名词位＝病）。

用法:
    python noun_slot.py LIVE.md [BASE.md] [--selftest]

LIVE = 现稿；BASE = 原稿（可省，省了就不分"我方新写／底本自带"）。

三条臂：
    N1 数量＋量词＋单字形（「一片／一层／一阵／一股／一点／那片」＋形）
    N2 的＋那种／这种＋形（指代位把形当名词）
    N3 行首单字形作主语（形＋了/过/着/把/被…）

两条闸（判据的核心，别去改它们）：
    形后面跟名词（一层薄泥、那种黑漆小匣、一片空地）＝修饰语 ⇒ 放过；
    形后面跟动词／虚词（那一片白到晌午）＝形自己当主语 ⇒ 候选。
    数量形前面只有处所词、中间没有动词（外头一片黑、上头一片白、没扫的地方一层黄）
    ＝谓语位 ⇒ 放过；中间有动词（火盆只剩一点红、带进来一阵香）＝名词位 ⇒ 候选。

输出：候选（要读）／放过（附放过理由，便于复核闸有没有走偏）／出处（原=底本自带，新=我方写的）。
"""
import argparse
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

ADJ = "黑白红黄绿青蓝紫亮暗明冷热潮暖温凉寒香臭腥臊甜苦辣咸静吵闹闷湿干滑涩软硬厚薄深浅高低长短新旧破净清浊浑空"
MEAS = "片层阵股丝点种抹"
END = "，。；：、？！”）"
LOC = "头上中里面外角前后间边方处"      # 处所后缀 ⇒ 谓语位
PUNCT = "，。；：、？！”‘’（）《》…—－·,.!?;:\"'() \t\r　"
# 形后面只跟这些字才算"形当主语/宾语中心词"（后面是动词或虚词）；
# 跟别的字（名词）就是修饰语在后，一层薄泥／那种黑漆小匣／一片空地，全部放过。
VERB_MARK = "到了不过又再就才还很太起来去得着出上下降褪化散漫显沉没剩余变作当"

RE_N1 = re.compile("[一两几半满那这每各整][" + MEAS + "]([" + ADJ + "])")
RE_DEIX = re.compile("的(那种|这种)([" + ADJ + "])")
RE_HEAD = re.compile("^(" + ADJ + ")(了|过|着|把|被)")


def strip_punct(s):
    return "".join(ch for ch in s if ch not in PUNCT)


def load(path):
    t = io.open(path, "rb").read().decode("utf-8", "replace")
    return t.replace("\r\n", "\n").replace("\r", "\n")


def clause_of(s, start):
    prev = max(s.rfind("，", 0, start), s.rfind("。", 0, start), s.rfind("；", 0, start),
               s.rfind("：", 0, start), s.rfind("？", 0, start), s.rfind("！", 0, start))
    nxt = len(s)
    for ch in END:
        j = s.find(ch, start)
        if j != -1:
            nxt = min(nxt, j)
    return s[prev + 1:nxt], prev + 1


def scan(live_lines, base_clauses):
    cand, kept = [], []
    for i, raw in enumerate(live_lines, 1):
        s = raw.strip().replace("　", "")
        if not s:
            continue
        taken = []  # 已计过的字符区间：防「的那种闷」被 N2 与 N1 双计
        for rx, tag in ((RE_DEIX, "N2指代位+形"), (RE_N1, "N1数量+形"), (RE_HEAD, "N3形作主语")):
            for m in rx.finditer(s):
                if any(m.start() < e and st < m.end() for st, e in taken):
                    continue
                taken.append((m.start(), m.end()))
                nxt = s[m.end():m.end() + 1]
                clause, off = clause_of(s, m.start())
                back = clause[:m.start() - off]
                if rx is RE_HEAD:
                    src = "原" if strip_punct(clause) in base_clauses else ("新" if base_clauses else "?")
                    cand.append((i, tag, src, m.group(0), clause.strip()[:52]))
                    continue
                if nxt and nxt not in END:
                    if nxt in VERB_MARK:
                        tag = tag + "|主语位"        # 形后面直接跟动词 ⇒ 形当主语
                    else:
                        kept.append((i, tag, m.group(0), clause.strip()[:52], "修饰语在后（形＋名词）"))
                        continue
                if back and back[-1] in ADJ:
                    kept.append((i, tag, m.group(0), clause.strip()[:52], "并列谓语（一片X一片Y）"))
                    continue
                if back and back[-1] in LOC and not re.search("[了着过得]", back):
                    kept.append((i, tag, m.group(0), clause.strip()[:52], "谓语位（处所＋数量＋形，中间没有动词）"))
                    continue
                if not back:
                    kept.append((i, tag, m.group(0), clause.strip()[:52], "谓语位（数量形直接开头）"))
                    continue
                src = "原" if strip_punct(clause) in base_clauses else ("新" if base_clauses else "?")
                cand.append((i, tag, src, m.group(0), clause.strip()[:52]))
    return cand, kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("live", nargs="?")
    ap.add_argument("base", nargs="?")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        pos = ["　宫墙那边压着一片黑，看不见人。", "　靴子是新的，进门的时候带进来一阵香。",
               "　檐角上积了一层白。", "　这一声还是隔着宫墙的那种闷。",
               "　火盆只剩一点红，时明时暗。", "　墙根那一片白到晌午才化净。",
               "　檐前檐后一排排挂着灯，照得砖地上一层亮。"]
        neg = ["　外头一片黑，宫墙之外什么也看不见。", "　梓宫停在大殿中心，上头一片白。",
               "　没扫的地方一层黄。", "　抬起脸来，额上一点红，很快就褪了。",
               "　地面一片深一片浅。", "　船帮上结着一层薄泥。", "　他圈画得和往常一样慢。",
               "　匣子是宫里统一用的那种黑漆小匣。", "　就是街心的一片空地，没人走。"]
        pc, pk = scan(pos, set())
        nc, nk = scan(neg, set())
        print("阳性臂（该命中 7）：候选 %d  %s" % (len(pc), [x[3] for x in pc]))
        print("阴性臂（该放过 9）：候选 %d  误报=%s" % (len(nc), [x[3] for x in nc]))
        ok = len(pc) == 7 and len(nc) <= 1
        print("对照：%s" % ("通过" if ok else "不通过，别上全书"))
        return 0 if ok else 1

    if not a.live:
        print(__doc__)
        return 1
    lines = load(a.live).split("\n")
    base = set()
    if a.base:
        base = set(strip_punct(c) for c in re.split("[，。；：？!]", load(a.base)) if len(c) > 3)
    cand, kept = scan(lines, base)
    print("现稿 %d 行｜原稿出处：%s" % (len(lines), "已配" if base else "未配"))
    print("")
    print("=== 候选（名词位，逐条读上下文定罪）===")
    for r in cand:
        print("L%-6d [%s|%s] %s  ← %s" % (r[0], r[1], r[2], r[3], r[4]))
    print("")
    print("=== 放过（谓语位或形后还有中心词）===")
    for r in kept:
        print("L%-6d [%s·%s] %s  ← %s" % (r[0], r[1], r[4], r[2], r[3]))
    print("")
    print("候选 %d 条｜放过 %d 条" % (len(cand), len(kept)))
    print("提醒：定罪前还要排除惯用语（黑压压的一片、一声好）与真名词（一层灰、一片坑、一声响）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
