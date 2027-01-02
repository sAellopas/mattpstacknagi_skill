### Artifact map · 产物地图（中间产物落哪、何时创建）

**中间产物乱放 = 接手的人读不懂做到哪一步。** 解法不是约束「少写」，是把每类产物钉死在固定落点：agent 没有自由发挥空间，接手的人按图索骥。落点表是约定，不是建议——写错位置等于没写。

## 固定落点表

| 产物 | 落点 | 谁要求它 |
|---|---|---|
| 决策日志（decision.tsv） | 项目根 `决策/decision.tsv` | [hillclimb](hillclimb.md) §3 |
| 谓词红绿输出、实验证据 | 项目根 `决策/evidence/` | [prove-it-works](../principles/prove-it-works.md) |
| 复核报告（复核员/批评员 finding） | 项目根 `决策/review/` | [independent-review](independent-review.md) |
| 检查点 / 续接笔记 | 项目根 `续接.md` | [pause-safely](pause-safely.md) §4、[autonomous-run](autonomous-run.md) §5 |
| 跨端交接 | 项目根 `HANDOFF.md` / `交接.md` | [session-pickup](session-pickup.md) 跨端节 |
| 交付物（代码/配置本身） | 代码目录本身，进 git | 交付三件套 |
| 调研材料 | [research §9](../../research/SKILL.md) 三选一 | research 线 |

**落点命名**：目录名按项目主语言定——中文项目用 `决策/`、英文项目用 `decisions/`，本表以 `决策/` 示例。`docs/adr/` 与 `NNNN-title.md` 是行业标准格式（Nygard 2011 / MADR），项目已采用就沿用，不强迫迁移。

三条禁区：

- **不许落技能目录**——那会让技能目录变成杂物间（research §9 同款规则，工程线同守）。
- **不许落 `/tmp`**——重启即清空；唯一例外是 [session-pickup](session-pickup.md) 的 `/tmp/<slug>-resume.md` 次选路径。
- **不许新发明文档类型**——表里没有的产物类别，先查现有工序能不能组合出来；组合不出来才按 [decision-log](decision-log.md) 双门槛加一行，并更新本表。

## Lazy 创建

**产物在第一次有真实内容要写时才创建。** 不许预制空模板、不许为小任务预建目录结构——预制的空 `GLOSSARY.md`、占位的 spec 文件都是杂物，接手的人无法分辨哪些是活的哪些是死的。目录随第一个文件一起建，不留空目录。

## 写「规范/设计说明」类文档前过三问

来自 matt 上游 domain-modeling 的 ADR 三门槛。想写一份新的说明文档（规范、设计说明、约定文档）时，三个都过才写：

1. **难逆转**：以后改主意代价很大
2. **没上下文会觉得奇怪**：未来的读者会问「当时为什么这么做」
3. **真取舍**：有真实的备选项，你为具体理由选了一个

缺任何一条就不写成文档：一句话规则进项目契约或 `decision.tsv` 一行，几段话并进已有的 spec/交接文件。**大多数 agent 写的「规范」都过不了这三条**——它们是过程描述，不是决策记录。

## 与现有工序的衔接

本表不新增产物类别，只钉死已有工序各自要求的产物的落点：hillclimb 的 tsv、pause-safely 的续接.md、autonomous-run 的检查点行、independent-review 的复核报告，全部按上表落位。工序文档里写了「默认落点」的，以本表为准（冲突时更新工序文档，不留两份地图）。

**项目已有落点约定（SSOT/交接约定）时以项目为准，本表只是缺省。** 冲突时按开工对齐读到的项目契约落位，并在交付「产物落点」行列出偏差（「artifact-map 说 `决策/`，本项目用 `调研/`，按项目契约」）。2027-01-02 实跑：项目已有 `调研/` + `HANDOFF.md` + `docs/AI_COLLAB.md` 约定，agent 按上位约定落位并声明偏差——这是正确姿势。

**仓外文件（HANDOFF.md 等不进 git 的）的「复核期间冻结」只能手动保证**：diff 纪律管不到它们，交付「没验证到的」里注明「仓外状态另记」。

**回复**：本任务产生了哪些产物、各自落点、有没有命中三问、有没有表里装不下要过双门槛的。
