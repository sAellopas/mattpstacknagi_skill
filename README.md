# mattpstacknagi_skill

两个给 AI 代理用的手动技能：**`/build`**（工程线）和 **`/research`**（调研线）。

它们不是运行时库，也没有宿主硬依赖——**就是两份 Markdown 指令文件**，加上按需加载的 `references/` 和一套用来证明「它真的会红」的判据。任何能读 Markdown、能手动触发技能的代理宿主都能用；不需要装包、不需要配置 API、不需要改代码。

设计来源：mattpocock/skills（MIT, © 2026 Matt Pocock）、backnotprop/pstack（MIT, © 2026 Lauren Tan）、nagi-studio-skills（MIT, © 2026 Nagi Studio）的取长补短，再按实测重做。三个上游均为 MIT，本包是独立重写，只在 `references/` 里转引了各一两句并注明出处；三份上游 LICENSE 原文见 `THIRD_PARTY_LICENSES.md`。

## 到底依赖什么

| 层 | 依赖 | 说明 |
|---|---|---|
| **方法本身** | 无 | 两份 `SKILL.md` 是纯文本纪律；不调用任何专有工具 |
| **触发方式** | 宿主支持「手动调用技能」 | DSH、opencode、Claude Code 等都可以；两入口 `disable-model-invocation: true`，模型不会自动调用 |
| **独立复核（可选但重要）** | 宿主能派新上下文代理 | 派不出去时技能有明确兜底：写「未审」+ 宿主拒绝原话，不许自查冒充 |
| **无人值守长跑（可选）** | 宿主定时器，或 shell 轮询 | 两条路都写在 `build/references/autonomous-run.md`，都没有也能用检查点文件续跑 |
| **上位规则** | 无（有则优先） | 若你的项目/宿主有 `AGENTS.md` 等规则，以它为准；技能已写明冲突时让位 |

**一句话**：宿主越能派子代理，复核越完整；派不了也能照常跑，只是必须在交付里如实写「未审」。

## 安装

把整个包放到一个固定位置，然后让宿主指向 `build/` 和 `research/` 两个目录。

### DSH

DSH 的本地技能发现顺序见其 `docs/subsystems/skills.md`：项目根 `<project>/.dsh/skills` → `<project>/.agents/skills` → 用户级 `<dshHome>/skills` → `<agentsHome>/skills`。选一个根，建两个软链即可：

```bash
# 假设把本包放在 ~/mattpstacknagi_skill
mkdir -p ~/.agents/skills
ln -s "$HOME/mattpstacknagi_skill/build"    ~/.agents/skills/build
ln -s "$HOME/mattpstacknagi_skill/research" ~/.agents/skills/research
```

`disable-model-invocation: true` 会把入口从模型目录里隐藏，**只能手动 `/build` 或 `/research` 触发**——这是故意的，不是安装失败。

### opencode

opencode 用 `~/.config/opencode/commands/` 下的命令文件触发。建两个：

```bash
mkdir -p ~/.config/opencode/commands
cat > ~/.config/opencode/commands/build.md <<'EOF'
---
description: "工程线：改代码/配置，先写谓词、跑红再交证据。"
---
读 <本包绝对路径>/build/SKILL.md 并严格按它执行。用户补充输入：$ARGUMENTS
EOF
cat > ~/.config/opencode/commands/research.md <<'EOF'
---
description: "调研线：只读查资料，交带来源分级和「没验证到的」的材料。"
---
读 <本包绝对路径>/research/SKILL.md 并严格按它执行。用户补充输入：$ARGUMENTS
EOF
```

把 `<本包绝对路径>` 换成实际路径。其他宿主按各自的「手动技能 / 斜杠命令」机制指向同一对 `SKILL.md` 即可。

### 跨技能跳转

两个入口 §0 互相指向 `../research/SKILL.md` 和 `../build/SKILL.md`。**这是包内相对路径**，所以要么把两目录一起装进同一个技能根，要么保持包目录结构完整；不要把 `build/` 单独拷走。

## 省 token 机制清单

这套技能自带的省 token 设计，全部是**文本契约**（不是宿主硬截断），分布如下：

| 机制 | 位置 | 效果 |
|---|---|---|
| **入口容量纪律** | build §4 / research §7 | `SKILL.md` 全量进上下文（16KB 告警 / 20KB 硬限），`references/` 按需加载（20KB 硬限）；规则进入口、长解释进 references，入口新增条款默认「一行指针」 |
| **派活紧凑契约** | build §4 | 首条派活 ≤1,500 字符，正文超了才给 read pointer；材料分页 4000/8000 UTF-16 code units、列表 20/50 |
| **回传紧凑契约** | build §4 | 子代理回传 `summary` ≤600 字符，超了显式标 `chars=<n>` + read pointer，不许静默截断、不许贴整段日志；唯一例外是独立复核员 finding 报告不设上限 |
| **消息极简** | build §4 | 给人消息默认一句、硬限 100 words；路由注记 ≤30 words；不逐条播报进度 |
| **要点不要原文** | build §4 / research §8 | 主代理收子代理回传后留结论和证据、丢中间过程 |
| **产物落点固定** | build §1 + [artifact-map](build/references/artifact-map.md) | 中间产物落固定位置、lazy 创建，避免重复生成和「到处找产物」的重复读取 |

宿主侧能力（不属于本包，但配合使用）：

- **DSH**：会话折叠（Live Compact）由宿主自动做，无需技能配合。
- **opencode**：没有折叠工具链；省 token 完全靠上表的紧凑契约条款。

## 自测

```bash
./test-gates.sh
```

16 项全绿。它不是「跑一遍没报错」，而是**每个闸门都做了正反两向回测**：完好样本必须绿、故意破坏必须红。包含 19 例引用判据负样本（`evals/check.py` 的截断数字、错文件名、错 id、单独箭头等绕过手法）。

自测只需要 `python3` 和 `bash`，不依赖本包以外的任何文件。

## 目录

```
build/SKILL.md                  工程线入口（全量进上下文，<16KB）
build/principles/               什么算「验证过」
build/references/               按需加载：长跑、暂停、续接、调指标、独立复核
research/SKILL.md               调研线入口（全量进上下文，<16KB）
research/references/            按需加载：独立复核
evals/                          3 条 case + 机械判据 + 19 例负样本 + 实跑记录
test-gates.sh                   自测（16 项，正反双向）
LICENSE                         MIT
```

## 这套技能主张什么

- **先写「什么结果会改主意」，再动手。** 谓词必须先跑红，没见过红的谓词不算合同。
- **人不打断可逆工作。** 除不可逆动作外自主做到满足为止。
- **结论会改变决定时必须独立复核。** 复核员 + 批评员，新上下文，不自查冒充；派不出去就如实写「未审」。
- **全部后台任务到终止态才下结论。** 中途回来的只是进度。
- **交付必须绑在别人能核对的产物上。** 引用 tsv 给双坐标 `第 4 行（id=2）`，数字顺序必须一致。

`evals/README.md` 记了三条 case 和两次实跑，包括**作废的第一轮**和**判据自身的漏检**。要独立审计这套技能本身，用 `evals/external-audit-prompt.md`。

## 已知边界

- `evals/` 里的实跑记录是设计者在本机跑出来的历史证据，换模型/换宿主结果会不同；不要拿它当「本包在你机器上也会如此」的承诺。
- case-2 的结论是**技能改变流程产物，不提高答案质量**；不要拿它论证「用了技能答案更好」。
- case-3（子代理全部到终止态）的机械判据尚未在真实长跑中独立验证，见 `evals/cases/case-3-subagents-must-settle.md`。
