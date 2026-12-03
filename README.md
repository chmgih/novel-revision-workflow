# 长篇修订工具包（novel-revision-workflow）

一套面向**任何一部中文长篇稿件**的工程化修订流程：方法论（SKILL.md／references）＋可直接跑的量尺（scripts）＋台账模板（templates）。纯文本＋Python 标准库，无第三方依赖。

## 适用定义

工具包本身不绑定任何作品——不含人名、章号、路径，也不含任何预置基线。它对一部稿子成立，只要求这部稿子提供四个口径，开工前钉死：

1. **认章**——文件名里有 `第N章`，**阿拉伯数字**（`第001章-章名.md`，写「第一章」认不出），且**全书唯一**（分卷各自从 1 重号会把两章并成一章，`counts.py` 会打重号警告）。这是脚本唯一的输入要求，认不到章先改文件名，不改脚本。
2. **目录**——`正文/卷*/*.md` 或 `正文/*.md`；有 `正文/` 就扫它，否则扫给定的根目录。结构更深或目录名不同，改各脚本里的 `chapters()`（八份都是同一段）。
3. **角色表**——`mask_voices.py --names "甲,乙,丙"`，别名一并写进去。声口尺比的是句长／问句率／语气词的骨架，名字只是它的输入。
4. **基线与阈值**——每把尺的读数是**这部稿子自己的**，开跑前当场建立；`--min`／`--top` 按这部稿子的体量和行文习惯调。同一把尺在不同作者手上能差一个量级，判据不变，数字不通用。

此外还有**追溯纪律**（不是稿件口径，是每批的动作）：每批开工前用 `snapshot.py snap` 拍一份本地快照，收口用 `snapshot.py diff` 出账。**台账只按这份 diff 写**，不靠记忆，也不靠任何托管服务。

尺的**判据**是通用的（跨章重口、部位拟人、段首时间状语、篇章绕法……），**读数**永远是个案。语言口径是中文（汉字、全角引号、“”与「」）。投放渠道差异与内容红线不在本工具包范围内——它只管稿子这一侧写得好不好、读得下去与否。

段落建议段首全角缩进两个空格：现在没有尺依赖它，但统一格式能让快照的逐行对比更干净。要求 Python 3.7+（脚本用了 `sys.stdout.reconfigure`），Windows 控制台输出中文正常。

## 怎么用

**当 skill 用**：整个文件夹拷到任意 skill 目录（如 `~/.qoder/skills/`），目录名保持 `novel-revision-workflow`，SKILL.md 的 frontmatter 会被识别。

**直接跑脚本**：不装也能用，指定作品根目录即可。

```bash
python scripts/counts.py "D:/你的作品目录"
python scripts/cross_chapter_6gram.py "D:/你的作品目录" --n 6 --top 20
python scripts/mask_voices.py "D:/你的作品目录" --names "角色甲,角色乙,角色丙"

python scripts/snapshot.py snap  "D:/你的作品目录" --label 批01   # 开工前拍基线
python scripts/snapshot.py diff  "D:/你的作品目录" 20260101-0930-批01  # 收口出账
```

第一次上手的顺序：跑一遍 `counts.py` 确认章数与引号开闭对得上 → 看它有没有报"带章号却没被扫到"的文件（工具文档、简介之类放在根目录的 md 不在此列） → `snapshot.py snap` 拍下第一批的基线 → 每把尺挑一条该命中的、一条该放过的做阳性对照 → 记下这部稿子的基线 → 才开始动刀（判据见 SKILL.md 铁律 10）。

## 目录

```
SKILL.md                         流程主体：五阶段、每批八步、十四条铁律、收口判据
references/01-rulers-catalog.md  尺目录与立尺方法 + 量化审计维度参考(aidetect 12项/fanqie 33维)
references/02-ai-flavor-checklist.md  去 AI 味八组清单
references/03-batch-workflow.md  读者轮怎么派、怎么收、怎么回刀
references/04-ledger-and-backup.md 台账、快照循环、行尾、还原纪律
references/05-continuity-audit.md    六本账互校 + 七条逻辑链 + 动态世界基石 + 时间线校验
references/06-submission.md      入口体检（体量／章名／简介／通读）
references/07-mass-revision-wave.md  大规模统一修改波（票制、机械落地、段落替换、清洗管线、收官）
references/08-structure-checklist.md  结构检查表（「好看」的可判定项）[融合 10 套 skill]
references/09-genre-revision-matrix.md  题材×平台修订要点 [融合 10 套 skill]
references/10-revision-lessons.md  修订教训库（常见改坏的坑）[融合 10 套 skill]
scripts/                         8 支量尺＋硬账 counts.py（诊断线，不是判据）＋ snapshot.py（出账用）
templates/                       台账节／读者卡／批次计划
```

## 融合 10 套网文 skill（2026-11-17 补充）

在原有工程化流程之上，融合了 `github-webnovel-skills/` 里 10 套高星网文写作 skill 的**修订相关资产**，让通用流程能落到具体稿子：

- **`08-structure-checklist.md`**——把 SKILL.md 里"好看"那条硬标准（章赌注／章末钩／对手戏回合／主角不是摄像头）展开成一张能逐项过的**结构检查表**，补上钩子十三式、爽点密度阈值、主角能动性判据、节奏张力模板。填的是原先"引用了却缺表"的空档。
- **`09-genre-revision-matrix.md`**——12 个题材（仙侠/玄幻/历史/都市/悬疑/言情/科幻/穿越/系统…）各自的必查病与检查点 + 平台差异。让"这个题材该重点查什么"一目了然。
- **`10-revision-lessons.md`**——修订本身会造新病；这份列"机械删改/结构改动/语义改坏/平台踩坑"的常见坑与改法。
- **`05-continuity-audit.md`** 增强——补七条逻辑链（行为/因果/资源/身份/伤势/战力/情绪）、动态世界基石（因果闭环/代价守恒/实体时序/关系向量）、时间线机器校验 12 条。
- **`01-rulers-catalog.md`** 增强——补 aidetect 12 项与 fanqie 33 维量化审计维度，作六层量尺之外的补充尺。

分工不变：本 skill 管**流程/量尺/验收/账目**；表达层"怎么改像人写的"归 `deai-humanizer`；从零创作归 `webnovel-writer`。

## 一句话原则

量尺只证伪不证真；读者卡是证据不是处方；台账只按快照对比写；只许降不许升；加字必复验。
