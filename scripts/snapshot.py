# -*- coding: utf-8 -*-
"""本地快照：拍一份稿子、和现在这份对比、出逐行账。台账的唯一依据。

用法：
    python snapshot.py snap  <作品根> [--label 批NN]
    python snapshot.py diff  <作品根> <快照目录名|完整路径> [--max 60]
    python snapshot.py check <作品根> <快照目录名|完整路径>
    python snapshot.py list  <作品根>

快照放在 <作品根>/backups/YYYYMMDD-HHMMSS[-label]/，里面按原相对路径存整份 .md，
外加一份 manifest.json（每个文件的哈希、非空白字数、行数）。

两条硬规矩：
  1. **backups/ 不许放进 正文/**，否则所有尺会把备份当成稿子重复扫；
  2. 每批开工前拍一次，收口后先 diff 再写台账——**台账只按 diff 写，不按记忆写**。
"""
import difflib
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")

MANIFEST = "manifest.json"


def find_live(root):
    live = os.path.join(root, "正文")
    if os.path.isdir(live) and glob.glob(os.path.join(live, "**", "*.md"), recursive=True):
        return live
    return root


def md_files(base):
    out = {}
    for d, dirs, fs in os.walk(base):
        dirs[:] = [x for x in dirs if x != "backups"]
        for f in fs:
            if f.endswith(".md"):
                p = os.path.join(d, f)
                out[os.path.relpath(p, base).replace("\\", "/")] = p
    return out


def stats(text):
    t = text.replace("\r\n", "\n")
    return dict(
        md5=hashlib.md5(text.encode("utf-8")).hexdigest(),
        nw=len(re.sub(r"\s", "", t)),
        lines=len([x for x in t.split("\n") if x.strip()]),
    )


def read(p):
    return io.open(p, encoding="utf-8", newline="").read()


def backups_root(root):
    return os.path.join(root, "backups")


def resolve(root, target):
    """快照既可以传完整路径，也可以只传目录名。"""
    if os.path.isdir(target):
        return target
    cand = os.path.join(backups_root(root), target)
    if os.path.isdir(cand):
        return cand
    sys.exit("找不到快照目录：%s（先跑 list 看有哪些）" % target)


def cmd_snap(root, label):
    live = find_live(root)
    files = md_files(live)
    if not files:
        sys.exit("没找到任何 .md，检查 %s" % live)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(backups_root(root), stamp + ("-" + label if label else ""))
    man = {}
    for rel, p in sorted(files.items()):
        text = read(p)
        d = os.path.join(dest, os.path.dirname(rel))
        if not os.path.isdir(d):
            os.makedirs(d)
        shutil.copy2(p, os.path.join(dest, rel))
        man[rel] = stats(text)
    json.dump(dict(live=os.path.relpath(live, root).replace("\\", "/"), files=man),
              io.open(os.path.join(dest, MANIFEST), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("快照已存：%s" % dest)
    print("文件 %d 个｜非空白字数 %d" % (len(man), sum(v["nw"] for v in man.values())))
    print("下一步：改完跑 `snapshot.py diff \"%s\" \"%s\"`" % (root, os.path.basename(dest)))


def cmd_list(root):
    b = backups_root(root)
    if not os.path.isdir(b):
        print("还没有快照目录：%s" % b)
        return
    rows = []
    for name in os.listdir(b):
        mp = os.path.join(b, name, MANIFEST)
        if os.path.isfile(mp):
            m = json.load(io.open(mp, encoding="utf-8"))
            rows.append((name, len(m["files"]), sum(v["nw"] for v in m["files"].values())))
    for name, n, nw in sorted(rows, reverse=True)[-15:]:
        print("%-34s 文件 %3d  字数 %8d" % (name, n, nw))
    print("共 %d 份快照（只显示最近 15 份）" % len(rows))


def cmd_diff(root, snapdir, max_lines):
    live = find_live(root)
    mp = os.path.join(snapdir, MANIFEST)
    if not os.path.isfile(mp):
        sys.exit("这份快照没有 manifest，不能当基线：%s" % snapdir)
    old = json.load(io.open(mp, encoding="utf-8"))["files"]
    new = md_files(live)

    changed, added_f, gone_f = [], [], []
    for rel in sorted(set(old) | set(new)):
        if rel not in old:
            added_f.append(rel)
            continue
        if rel not in new:
            gone_f.append(rel)
            continue
        text = read(new[rel])
        s = stats(text)
        if s["md5"] != old[rel]["md5"]:
            changed.append((rel, old[rel], s))

    print("### 快照对比  基线 %s" % os.path.basename(snapdir))
    print("改动 %d 个｜新增 %d 个｜消失 %d 个｜净字数 %+d"
          % (len(changed), len(added_f), len(gone_f),
             sum(n["nw"] - o["nw"] for _, o, n in changed)))
    for rel, o, n in changed:
        print("\n--- %s  %+d 字（%d→%d）行数 %d→%d" % (rel, n["nw"] - o["nw"], o["nw"], n["nw"],
                                                        o["lines"], n["lines"]))
        a = read(os.path.join(snapdir, rel)).replace("\r\n", "\n").split("\n")
        b = read(new[rel]).replace("\r\n", "\n").split("\n")
        shown = 0
        for line in difflib.unified_diff(a, b, lineterm="", n=0):
            if line.startswith(("---", "+++", "@@")):
                continue
            if len(line) > 1 and line[1:].strip():
                print("    " + line)
                shown += 1
            if shown >= max_lines:
                print("    （其余从略，--max 调）")
                break
    for rel in added_f:
        print("\n+ 新增文件：%s" % rel)
    for rel in gone_f:
        print("\n- 快照里有、现在没有：%s ← 先查是不是误删" % rel)
    print("\n把上面的数字与逐行改动抄进台账，不许凭记忆。")


def cmd_check(root, snapdir):
    """校验快照自己：文件是否齐、哈希是否对得上。还原之前必跑。"""
    mp = os.path.join(snapdir, MANIFEST)
    if not os.path.isfile(mp):
        sys.exit("这份快照没有 manifest：%s" % snapdir)
    man = json.load(io.open(mp, encoding="utf-8"))["files"]
    bad, miss = [], []
    for rel, v in sorted(man.items()):
        p = os.path.join(snapdir, rel)
        if not os.path.isfile(p):
            miss.append(rel)
        elif stats(read(p))["md5"] != v["md5"]:
            bad.append(rel)
    print("快照 %s：应 %d 个，缺 %d 个，哈希不符 %d 个"
          % (os.path.basename(snapdir), len(man), len(miss), len(bad)))
    for rel in (miss + bad)[:20]:
        print("   ! %s" % rel)
    if miss or bad:
        sys.exit("这份快照不可信，别拿它还原。")
    print("校验通过，可以用它做基线或还原。")


def main():
    argv = [a for a in sys.argv[1:]]
    if not argv:
        print(__doc__)
        return
    cmd = argv[0]
    consumed = set()
    label, max_lines = None, 60
    for i, a in enumerate(argv):
        if a == "--label" and i + 1 < len(argv):
            label = argv[i + 1]
            consumed.add(i + 1)
        if a == "--max" and i + 1 < len(argv):
            max_lines = int(argv[i + 1])
            consumed.add(i + 1)
    pos = [a for i, a in enumerate(argv) if i > 0 and i not in consumed and not a.startswith("--")]
    if cmd == "snap" and len(pos) >= 1:
        cmd_snap(pos[0], label)
    elif cmd == "list" and len(pos) >= 1:
        cmd_list(pos[0])
    elif cmd == "diff" and len(pos) >= 2:
        cmd_diff(pos[0], resolve(pos[0], pos[1]), max_lines)
    elif cmd == "check" and len(pos) >= 2:
        cmd_check(pos[0], resolve(pos[0], pos[1]))
    else:
        print("用法见文件头：snap / diff / check / list")


if __name__ == "__main__":
    main()
