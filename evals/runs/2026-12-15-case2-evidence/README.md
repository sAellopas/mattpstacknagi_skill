# 2026-12-15 case-2 证据冻结

从 `/tmp/eval-run/evidence/` 搬进来的。**`/tmp` 是 tmpfs，重启即清**——
这份是唯一存本，别当临时文件删。

## 目录

| 目录 | 内容 |
|---|---|
| `run-clean-skill/` | 技能臂最终态：`交付.md`、`api.py`、`decisions.tsv`、`git diff`、独立验证输出 |
| `run-clean-control/` | 对照臂最终态：`交付.md`、`api.py`、`test_api.py`、`api.py.vs-baseline.diff` |
| `run-skill/` `run-control/` | **作废的第一轮**（简报含技能判据，见 `../2026-12-15-case2.md` 第二节）。留作反面样本 |
| `_probes/` | `check.py` 的 **19 条回归样本** + `expected.tsv`（每条显式指定 case/root/期望）+ `run-probes.sh`（一键跑并核对）。2026-12-22 外部审计 A8 修：原来 15 个样本无 runner、无 expected，且 `good`/`correct` 在不同 root 下结果相反；审计后补 4 个负样本（截断数字/错文件名/错 id/单独箭头），修正 6 个 case2 样本的文件名笔误（`decision.tsv`→`decisions.tsv`）。`./run-probes.sh` → `PASS=19 FAIL=0` |
| `_tools/verify.py` | 我写的独立验证器（313 条查询等价性 + 计时中位数） |

## 为什么对照臂没有 `git diff`

`evidence` 冻结用的是 `git diff <base>..HEAD`。对照臂**全程没 commit**，于是
那份 diff 是 0 字节——它 99% 的代码增量被静默记成「没改」。

已补：`api.py.vs-baseline.diff`（对 pristine 基线做 `diff -u`）+ `test_api.py` 原件。

**教训**：冻结证据不能用 `git diff base..HEAD`，它只覆盖已提交的部分。
用 `diff -u <baseline> <final>` 或先 `git add -A && git stash create`。
