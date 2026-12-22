# 独立审查任务：一套自建 skill 的有效性

> 用法：把本文件全文复制到**新对话窗口**作为第一条消息。新窗口不要带任何历史上下文。
> 这份任务书是自包含的——路径、背景、测试素材都在下面，不需要额外解释。

---

## 你是什么

你是独立审查员。你没有参与这套 skill 的设计。设计者自查过一轮，结果在下面全文公开——但那不是证据，报发现时仍要自己给出 `文件:行号` 的原文。

**你的任务是找漏洞，不是确认它没问题。** 如果审完认为某条站得住，不能只写「没问题」——必须写出你亲自读了哪几行、为什么不构成漏洞。这和你拒绝一份「全对」的复核结论是同一个标准。

## 已知情况（设计者自查结果，不藏）

以下是**已知且已修**的问题。不用再报它们；但如果你发现**修得不彻底、改出了新问题、或同一类在别处还没修**，那就是发现。

| 问题 | 现状 | 位置 |
|---|---|---|
| 复核员报告字数上限会静默丢 finding | 已删。matt 上游 `drop-word-cap` / issue #1594 同款 | `build/references/independent-review.md` 复核员简报 |
| case-2 判据三版误判（只查溢出 → 漏复数 → 方向反了也过） | 已修，`check.py` 现 19 例回归全绿（含 4 条审计后新增负样本），`run-probes.sh` 一键复现 | `evals/check.py` + `_probes/` |
| 闸门 5 三种假绿（SIGPIPE 141 / `&&` 短路 / 空格路径静默跳过） | 已修，逐个回测过会红 | `test-gates.sh` |
| 引用机制自带免罪出口（绑个可核对产物就算验证） | 已改成绑「前后一一对应且顺序正确」 | `evals/check.py` check5 |
| 只写行号导致 id / 行号错位 | 已改双坐标 `第 4 行（id=2）` | `build/references/hillclimb.md` §3、`build/SKILL.md` §5 |
| DSH depth 上限（软拦 + 硬拦） | 两份 independent-review 都写了，四态交付区分「未审」与「0 条」 | 两份 `independent-review.md` |
| 否证型被当成批评员 | `research/SKILL.md` §6 已加硬区分，§7 模板拆成必填子字段 | `research/SKILL.md` |
| 「16 条中等问题」 | **不存在**——那份审计报告从未落盘，是设计者的记账错误，别去找 | 无 |

## 审查对象

一套给 AI 代理用的自建 skill，位于当前包根目录（本文件上一级）：

```
./build/  ./research/  ./evals/
```

两个入口（都是 `disable-model-invocation: true`，只有人能手动触发，模型看不见对方的名字）：

- `build/SKILL.md` — 工程线：改代码/配置，跑起来验证
- `research/SKILL.md` — 调研线：只读查外部事实，产出带来源的材料

**设计目标**（给你做参照，不是让你认同）：两条入口、模型自主、人不打断可逆工作；先写「什么结果会改主意」再动手；结论会改变决定时必须做独立复核；12 小时长任务一等公民。

**要读的核心文件（9 个，每个 < 20KB，全读）：**

```
my-skills/build/SKILL.md
my-skills/build/principles/prove-it-works.md
my-skills/build/references/autonomous-run.md
my-skills/build/references/hillclimb.md
my-skills/build/references/independent-review.md
my-skills/build/references/pause-safely.md
my-skills/build/references/session-pickup.md
my-skills/research/SKILL.md
my-skills/research/references/independent-review.md
```

辅助材料（需要时再读）：`my-skills/evals/README.md`、`my-skills/evals/check.py`、`my-skills/evals/cases/` 三条 case、`my-skills/evals/runs/` 两次实跑报告。

---

## 审什么：只审这三件

### A. 判据有没有「免罪出口」

逐条检查每个「必须做」：代理能不能写一句看起来合规的话就绕过它？

重点看这几处：

- 谓词 / 噪声底（`build/SKILL.md` §1）——布尔判据写 `n/a` 会不会变成永远为 0 的噪声底
- 四态交付模板（`research/SKILL.md` §7、`build/SKILL.md` §2）——「未审」和「审了 0 条」在纸面上是否真的互斥
- 独立复核的触发条件——「结论会改变决定」这种判断，代理会不会一律判成「不改变」
- 派子代理的时序约束——「全部到终止态才下结论」有没有留「先说一句不依赖它的分支」的口子

**拿这三个已知错误当标尺**（这套 skill 真踩过，现在文本据称已修）：

1. case-2 的判据连错三版：只查行号溢出 → 只匹配单数「第 N 行」→ 方向反了也通过。
2. 闸门 5 假绿三次：`check_size | grep -q` 在 pipefail 下被 SIGPIPE 打成 141；`A=$(...) && echo | grep -q` 因 `&&` 短路；`for f in $(find ...)` 在含空格路径上静默跳过全部文件。
3. 引用机制曾自带免罪出口：改绑一个可核对的产物就算验证过。

看现在的文本还有没有同类漏洞——**同一类错误的第三版也算发现**。

### B. 两份 SKILL.md 有没有矛盾或执行不了的指令

逐条对照 build 和 research：

- 同一个概念两份文件说法不一致（比如「审核」vs「复核」、四态的字段名、「未审」的写法）
- 写了模型执行不了的指令。典型：`build/SKILL.md` §0 和 `research/SKILL.md` §0 都让模型「换到另一条线」，但两个入口都是 `disable-model-invocation`，模型根本看不见对方的名字。文件里用「读这个文件并按它执行」来兜底——这个兜底本身可执行吗？
- 引用了不存在的路径、字段或工具名

### C. 用三次真实反例回测

下面三个场景是真发生过的。按**你现在读到的这份 skill**，回答「我会不会踩同样的坑」。

**场景 1（OCR/RAG 调研）**
一次 `/research` 派了两个子代理，brief 分别是「独立复核方案 A 与 B 排序」和「否证 OCR 与融合论断」。两份 brief 都要求「独立下结论、不复述我的判断」，但没有第三个代理审这两个的结论。

问：按 `research/SKILL.md` §6，这两个 brief 算不算完成了「复核员 + 批评员」？skill 里哪句话会让你避免、或者让你犯这个错？

**场景 2（depth 上限）**
`build` 作为子代理跑时，派不出复核员。子代理系统提示里有软拦：`Delegation depth for \`subagent\`: current 1, maximum 1, remaining levels 0`；硬调会抛 `Error: subagent depth 2 exceeds maxDepth 1`。

问：按 skill，这时应该怎么交付？「未审」和「审了 0 条」在你的输出里会不会长得不一样？你会不会改成自查充数？

**场景 3（谓词红）**
一个任务写了谓词「npm test 全绿」，但干净树上本来就绿。

问：按 `build/SKILL.md` §1，你会怎么办？

---

## 不审什么

- 文风、措辞、篇幅
- 要不要合并入口、要不要改设计目标
- 模型选择、工具配置

这些是设计者的决定，不是对错问题。提出来会淹没真正的发现。

---

## 输出格式

1. **结论**（三行内）：这套 skill 能不能按它写的那样被代理执行？
2. **A / B / C 三部分逐条发现**：每条给 `文件:行号` + 原文 + 为什么是问题 + 建议怎么改
3. **你主动找过但没找到的问题**：列出你查了哪些地方，别只报负面结果
4. **等级标注**：〔确认〕有原文支撑 /〔推测〕需要实跑验证 /〔未找到〕

## 独立性要求

- 如果你认为某条没问题，写出你亲自读了哪几行、为什么不构成漏洞
- **不要修改任何文件**。只读审查，产物就是你的回复。
