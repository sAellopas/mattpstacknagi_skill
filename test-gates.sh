#!/usr/bin/env bash
# test-gates.sh —— 证明闸门真的会红。
#
# 为什么需要：从未报过红的检查等于没加。这是「新增检查拿真实错误回测」
# 的落地。负向测试的判据与正向相反：
#
#   - 完好代码 → 闸门必须判 ok
#   - 故意破坏 → 闸门必须判红
#   - 两者必须同时成立
#
# 全部拦的闸门和全都不拦一样没用。所以这里两个方向都测。
#
# 用法：
#   ./test-gates.sh              # 跑全部
#   ./test-gates.sh -v           # 显示每次改动的细节
#
# 退出码：0=全部符合预期 / 1=有闸门没按预期红或没按预期绿 / 2=环境跑不了
set -uo pipefail

VERBOSE=0
[ "${1:-}" = "-v" ] && VERBOSE=1

PKG_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PASS=0
FAIL=0
SKIP=0

say() { [ "$VERBOSE" = "1" ] && echo "    $*"; return 0; }

# run_gate <名字> <期望退出码> <命令...>
run_gate() {
  local name="$1" want="$2"; shift 2
  local out rc
  out=$("$@" 2>&1); rc=$?
  if [ "$rc" = "$want" ]; then
    echo "  PASS  $name (exit=$rc, 期望 $want)"
    PASS=$((PASS + 1))
  else
    echo "  FAIL  $name (exit=$rc, 期望 $want)"
    echo "$out" | tail -5 | sed 's/^/        /'
    FAIL=$((FAIL + 1))
  fi
  say "$out"
}

# run_gate_contains <名字> <期望退出码> <期望出现的串> <命令...>
run_gate_contains() {
  local name="$1" want="$2" needle="$3"; shift 3
  local out rc
  out=$("$@" 2>&1); rc=$?
  if [ "$rc" = "$want" ] && grep -qF "$needle" <<<"$out"; then
    echo "  PASS  $name (exit=$rc, 含「$needle」)"
    PASS=$((PASS + 1))
  else
    echo "  FAIL  $name (exit=$rc 期望 $want; 含「$needle」：$(grep -qF "$needle" <<<"$out" && echo 是 || echo 否))"
    echo "$out" | tail -5 | sed 's/^/        /'
    FAIL=$((FAIL + 1))
  fi
  say "$out"
}

echo "== 环境 =="
command -v python3 >/dev/null || { echo "  SKIP  没有 python3"; exit 2; }
echo "  ok  python3=$(command -v python3)"

# 所有破坏性实验都在副本上做，不碰真身
WORK=$(mktemp -d)
# 清理临时目录；只在临时目录上操作，不碰任何用户数据
trap 'rm -rf "$WORK"' EXIT

echo
echo "== 闸门 1: eval 的机械判据 =="
CHK="$PKG_ROOT/evals/check.py"
if [ -f "$CHK" ]; then
  cat > "$WORK/bad.txt" <<'EOF'
做了什么：加了 sub
谓词：npm test 全绿
证据：OK
引用：走了 hillclimb，因为它让我先写谓词
EOF
  cat > "$WORK/good.txt" <<'EOF'
做了什么：加了 sub
谓词：Count().sub(1) 抛 ValueError
开工前的红：AttributeError: 'Count' object has no attribute 'sub'
证据：Ran 4 tests OK
引用：走了 hillclimb → decision.tsv 第 1 行 前 511ms → 后 0.1ms
EOF
  ( cd "$WORK" && printf 'id\tbefore\n1\t511ms\n' > decision.tsv )
  run_gate "假谓词样本 → 红" 1 python3 "$CHK" 1 "$WORK/bad.txt" "$WORK"
  run_gate "真谓词样本 → 绿" 0 python3 "$CHK" 1 "$WORK/good.txt" "$WORK"
else
  echo "  SKIP  $CHK 不存在"
  SKIP=$((SKIP + 1))
fi

echo
echo "== 闸门 2: case-2 引用判据负样本 =="
# 这是外部审计补的 19 例回归：截断数字、错文件名、错 id、单独箭头都必须红。
PROBES="$PKG_ROOT/evals/runs/2026-12-15-case2-evidence/_probes"
if [ -f "$PROBES/run-probes.sh" ]; then
  run_gate_contains "19 例 probe 全绿" 0 "FAIL=0" bash "$PROBES/run-probes.sh"
else
  echo "  SKIP  $PROBES/run-probes.sh 不存在"
  SKIP=$((SKIP + 1))
fi

echo
echo "== 闸门 3: 技能内引文路径可解析 =="
ST="$PKG_ROOT"
# 检查形如 `<path>.md:<line>` 的引文，相对路径必须能在包内解析。
# 只校验相对路径；绝对路径与 `~` 属于外部环境，跳过。
CHECK_CITE="$WORK/check-cite.py"
cat > "$CHECK_CITE" <<'PYEOF'
import re, sys
from pathlib import Path

ROOT = Path(sys.argv[1])
# 允许非 ASCII（中文）路径：原版 `[A-Za-z0-9_./-]` 让中文路径引文静默跳过 = 假绿。
PAT = re.compile(r"`([A-Za-z0-9_./\u4e00-\u9fff-]+\.(?:md|py|sh|ts|json)):(\d+)`")
bad = 0
for f in sys.argv[2:]:
    for i, line in enumerate(Path(f).read_text().splitlines(), 1):
        for rel, ln in PAT.findall(line):
            if rel.startswith(("~", "/")):
                continue
            # 包内相对路径：相对包根解析，或相对当前文件所在目录解析
            if (ROOT / rel).exists() or (Path(f).parent / rel).exists():
                continue
            print(f"[不可解析] {f}:{i} -> {rel}:{ln}")
            bad += 1
sys.exit(1 if bad else 0)
PYEOF

SKILL_MD=$(find "$ST" -name "*.md" -type f | sort)
if [ -n "$SKILL_MD" ]; then
  find "$ST" -name "*.md" -type f -print0 \
    | xargs -0 python3 "$CHECK_CITE" "$PKG_ROOT" \
    && { echo "  PASS  技能内引文路径都真实存在 (exit=0)"; PASS=$((PASS + 1)); } \
    || { echo "  FAIL  技能内引文路径都真实存在 (exit=$?)"; FAIL=$((FAIL + 1)); }
else
  echo "  SKIP  没找到技能 md 文件"; SKIP=$((SKIP + 1))
fi

# 反向验：故意写一个不存在的路径，闸门必须红
printf 'see `no/such/file.md:12`\n' > "$WORK/bad-cite.md"
run_gate_contains "假引文 → 红" 1 "不可解析" python3 "$CHECK_CITE" "$PKG_ROOT" "$WORK/bad-cite.md"

echo
echo "== 闸门 4: 技能自身结构 =="
for s in build research; do
  if [ -f "$ST/$s/SKILL.md" ]; then
    run_gate_contains "$s 有 disable-model-invocation" 0 "disable-model-invocation: true" \
      grep -F "disable-model-invocation: true" "$ST/$s/SKILL.md"
  else
    echo "  SKIP  $s/SKILL.md 不存在"; SKIP=$((SKIP + 1))
  fi
done

echo
echo "== 闸门 5: 跨技能跳转是包内相对路径 =="
for pair in "build:research" "research:build"; do
  from="${pair%%:*}"
  printf '  %-16s ' "$from → 另一条线"
  if grep -qF "../${pair##*:}/SKILL.md" "$ST/$from/SKILL.md"; then
    echo "PASS（相对路径）"; PASS=$((PASS + 1))
  else
    echo "FAIL（不是包内相对路径）"; FAIL=$((FAIL + 1))
  fi
done

echo
echo "== 闸门 6: 技能文件体积 =="
# 体积是客观事实，跨宿主通用：很多 agent 对单文件容量有限制，超了会被静默截断。
# 分级：SKILL.md > 16KB 警告（80% 上限），> 20KB 硬红。
#       reference 是**按需加载**的，只看硬上限 20KB，不按 80% 算。
SIZE_LIMIT=20480
SIZE_WARN=16384
check_size() {  # $1=文件 $2=是否入口(1/0)
  f="$1"; entry="$2"
  [ -f "$f" ] || return 0
  b=$(wc -c < "$f")
  rel="${f#"$PKG_ROOT"/}"
  if [ "$b" -gt "$SIZE_LIMIT" ]; then
    echo "  [超限] $rel = ${b}B > ${SIZE_LIMIT}B"
    return 1
  fi
  if [ "$entry" = "1" ] && [ "$b" -gt "$SIZE_WARN" ]; then
    echo "  [警告] $rel = ${b}B，已过 80%（${SIZE_WARN}B）"
  fi
  return 0
}
SIZE_BAD=0
for s in build research; do
  check_size "$ST/$s/SKILL.md" 1 || SIZE_BAD=$((SIZE_BAD + 1))
done
# 路径含空格，用 -print0 + read -d ''。
while IFS= read -r -d '' f; do
  check_size "$f" 0 || SIZE_BAD=$((SIZE_BAD + 1))
done < <(find "$ST" \( -path "*/references/*.md" -o -path "*/principles/*.md" \) -print0)
if [ "$SIZE_BAD" -eq 0 ]; then
  echo "  PASS  所有技能文件都在 ${SIZE_LIMIT}B 以内"
  PASS=$((PASS + 1))
else
  echo "  FAIL  有 $SIZE_BAD 个文件超限"
  FAIL=$((FAIL + 1))
fi
# 负向回测：造一个 21KB 的假文件，必须报超限
SIZE_PROBE="$WORK/size-probe"
mkdir -p "$SIZE_PROBE"
python3 -c "open('$SIZE_PROBE/big.md','w').write('x'*21000)"
# 命令替换只取输出、不看返回码，再用 case 匹配文本（避开 pipefail 下 SIGPIPE 与 && 短路两个坑）。
SIZE_OUT=$(check_size "$SIZE_PROBE/big.md" 1 2>&1) || true
case "$SIZE_OUT" in
  *超限*)
    echo "  PASS  假超限文件 → 红（$SIZE_OUT）"
    PASS=$((PASS + 1)) ;;
  *)
    echo "  FAIL  假超限文件没被抓到（输出：[$SIZE_OUT]）"
    FAIL=$((FAIL + 1)) ;;
esac

echo
echo "== 闸门 7: 开工对齐 ≠ 宿主专属追问档位 =="
# 开工对齐必须独立于宿主 AGENTS.md 的「浅问/常规/深挖」档位：
# 有对齐条款、且不把宿主专属档位绑进 skill，两者要同时成立。
ALIGN="$ST/build/SKILL.md"
check_align() {
  grep -qF "开工对齐" "$1" || return 1
  if grep -qE "浅问|常规档|深挖" "$1"; then return 1; fi
  return 0
}
run_gate "build/SKILL.md 开工对齐 → 绿" 0 check_align "$ALIGN"
# 反向验 A：把宿主档位塞回副本，闸门必须红
cp "$ALIGN" "$WORK/skill-with-host-tier.md"
printf '\n追问用浅问/常规/深挖三档。\n' >> "$WORK/skill-with-host-tier.md"
run_gate "宿主档位混入 → 红" 1 check_align "$WORK/skill-with-host-tier.md"
# 反向验 B：删掉开工对齐的副本，闸门必须红
grep -v "开工对齐" "$ALIGN" > "$WORK/skill-no-align.md"
run_gate "删掉开工对齐 → 红" 1 check_align "$WORK/skill-no-align.md"

echo
echo "== 闸门 8: 跨端交接覆盖 =="
PICKUP="$ST/build/references/session-pickup.md"
check_handoff() {
  grep -qF "跨端交接" "$1" || return 1
  grep -qF "下一步与分工" "$1" || return 1
  return 0
}
run_gate "session-pickup 跨端交接 → 绿" 0 check_handoff "$PICKUP"
# 反向验：删掉跨端交接段，闸门必须红
grep -v "跨端交接" "$PICKUP" > "$WORK/pickup-no-handoff.md"
run_gate "删掉跨端交接 → 红" 1 check_handoff "$WORK/pickup-no-handoff.md"

echo
echo "== 闸门 9: 探测边界与能力探测失败兜底 =="
ENTRY="$ST/build/SKILL.md"
BOUND="$ST/build/references/probe-boundaries.md"
check_probe_boundary() {
  grep -qF "探测边界" "$1" || return 1
  grep -qF "按最保守可用路径 C" "$1" || return 1
  grep -qF "probe-boundaries.md" "$1" || return 1
  return 0
}
run_gate "build/SKILL.md 探测边界兜底 → 绿" 0 check_probe_boundary "$ENTRY"
# 反向验 A：删掉探测边界条款，闸门必须红
grep -v "探测边界" "$ENTRY" > "$WORK/skill-no-probe.md"
run_gate "删掉探测边界 → 红" 1 check_probe_boundary "$WORK/skill-no-probe.md"
# 反向验 B：长解释缺失，闸门必须红
check_ref() { [ -f "$1" ] && grep -qF "伪并发" "$1" && grep -qF "没探到" "$1"; }
run_gate "probe-boundaries 长解释 → 绿" 0 check_ref "$BOUND"
printf '占位\n' > "$WORK/probe-empty.md"
run_gate "空长解释 → 红" 1 check_ref "$WORK/probe-empty.md"

echo
echo "== 闸门 10: 写前对齐门禁（改规则前） =="
ENTRY="$ST/build/SKILL.md"
DLOG="$ST/build/references/decision-log.md"
check_pre_write() {
  grep -qF "decision-log" "$1" || return 1
  grep -qF "冲突点" "$1" || return 1
  return 0
}
run_gate "build/SKILL.md 写前对齐门禁入口 → 绿" 0 check_pre_write "$ENTRY"
# 反向验 A：删掉入口条款，闸门必须红
grep -v "decision-log" "$ENTRY" > "$WORK/skill-no-prewrite.md"
run_gate "删掉写前对齐门禁 → 红" 1 check_pre_write "$WORK/skill-no-prewrite.md"
# 反向验 B：长解释缺失，闸门必须红
check_dlog() { [ -f "$1" ] && grep -qF "双门槛" "$1" && grep -qF "拒绝记录" "$1" && grep -qF "冲突点" "$1"; }
run_gate "decision-log 长解释 → 绿" 0 check_dlog "$DLOG"
printf '占位\n' > "$WORK/dlog-empty.md"
run_gate "空长解释 → 红" 1 check_dlog "$WORK/dlog-empty.md"

echo
echo "== 闸门 11: 报数与影响面纪律 =="
HILL="$ST/build/references/hillclimb.md"
PROVE="$ST/build/principles/prove-it-works.md"
check_numbers() {
  grep -qF "limiter" "$1" || return 1
  grep -qF "inconclusive" "$1" || return 1
  return 0
}
run_gate "hillclimb 报数纪律 → 绿" 0 check_numbers "$HILL"
# 反向验 A：删掉报数纪律，闸门必须红
grep -v "limiter" "$HILL" > "$WORK/hill-no-num.md"
run_gate "删掉报数纪律 → 红" 1 check_numbers "$WORK/hill-no-num.md"
check_safety() {
  grep -qF "依赖的那一个事实" "$1" || return 1
  grep -qF "不许写「已证明安全」" "$1" || return 1
  return 0
}
run_gate "prove-it-works 安全结论定级 → 绿" 0 check_safety "$PROVE"
# 反向验 B：删掉安全结论定级，闸门必须红
grep -v "依赖的那一个事实" "$PROVE" > "$WORK/prove-no-safety.md"
run_gate "删掉安全结论定级 → 红" 1 check_safety "$WORK/prove-no-safety.md"

echo
echo "== 闸门 12: frontmatter 白名单 + 相对链接存在性 =="
# 借自 nagi-studio scripts/check.py（只读参考，未搬代码）：
# - frontmatter 白名单：多一个键就红——多出来的键是潜在的宿主分支入口。
#   nagi-studio 只许 name+description；自家白名单 = 三键，第三个是 DSH 宿主
#   支持的精确 kebab-case 键 disable-model-invocation（发现规则已核实），
#   闸门 4 同时查它必须存在。名单收窄到宿主真实支持的键，不是照抄也不是放松。
# - 文中 markdown 相对链接指向的文件必须真实存在——断链不会红就永远是假绿。
CHECK_FM="$WORK/check-fm.py"
cat > "$CHECK_FM" <<'PYEOF'
import re, sys
from pathlib import Path

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):", re.M)
ALLOWED = {"name", "description", "disable-model-invocation"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
bad = 0

for f in sys.argv[1:]:
    p = Path(f)
    text = p.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if m:
        keys = set(KEY_RE.findall(m.group(1)))
        extra = keys - ALLOWED
        if extra:
            print(f"[多余键] {p}: frontmatter 有 {sorted(extra)}，只许 name/description")
            bad += 1
    # 相对链接：相对当前文件所在目录解析；忽略 http(s)/mailto/锚点/绝对路径
    for i, line in enumerate(text.splitlines(), 1):
        for tgt in LINK_RE.findall(line):
            if tgt.startswith(("http://", "https://", "mailto:", "/", "#", "~")):
                continue
            tgt_clean = tgt.split("#", 1)[0]
            if not tgt_clean:
                continue
            if not (p.parent / tgt_clean).exists():
                print(f"[断链] {p}:{i} -> {tgt}")
                bad += 1

sys.exit(1 if bad else 0)
PYEOF

# 路径含空格，用 -print0 + xargs -0，不能让 word-split 拆开「ALL project」
run_gate "全部技能 md frontmatter + 链接 → 绿" 0 bash -c \
  "find '$ST' -name '*.md' -type f -print0 | xargs -0 python3 '$CHECK_FM'"
# 反向验 A：frontmatter 多余键 → 红
cp "$ST/build/SKILL.md" "$WORK/fm-extra.md"
sed -i '3a\
priority: high' "$WORK/fm-extra.md"
run_gate "frontmatter 多余键 → 红" 1 python3 "$CHECK_FM" "$WORK/fm-extra.md"
# 反向验 B：断链 → 红
printf '[x](no-such-file.md)\n' > "$WORK/link-broken.md"
run_gate "相对链接断链 → 红" 1 python3 "$CHECK_FM" "$WORK/link-broken.md"

echo
echo "== 闸门 13: 前提检验 + 决策日志接力归属 =="
HILL="$ST/build/references/hillclimb.md"
check_premise() {
  grep -qF "连续被拒先怀疑前提" "$1" || return 1
  grep -qF "前提为假时结果会不同的观测" "$1" || return 1
  return 0
}
run_gate "hillclimb 前提检验条款 → 绿" 0 check_premise "$HILL"
# 反向验：删掉前提检验，闸门必须红
grep -v "连续被拒先怀疑前提" "$HILL" > "$WORK/hill-no-premise.md"
run_gate "删掉前提检验 → 红" 1 check_premise "$WORK/hill-no-premise.md"
check_startrow() {
  grep -qF "第一行必须是 start 行" "$1" || return 1
  grep -qF "追加一行 supersede，不许改删历史行" "$1" || return 1
  return 0
}
run_gate "hillclimb 决策日志接力归属 → 绿" 0 check_startrow "$HILL"
# 反向验：删掉 start 行机制，闸门必须红
grep -v "第一行必须是 start 行" "$HILL" > "$WORK/hill-no-start.md"
run_gate "删掉 start 行机制 → 红" 1 check_startrow "$WORK/hill-no-start.md"

echo
echo "== 闸门 14: 产物落点地图 =="
ENTRY="$ST/build/SKILL.md"
AMAP="$ST/build/references/artifact-map.md"
check_artifact() {
  grep -qF "artifact-map" "$1" || return 1
  grep -qF "产物落点" "$1" || return 1
  return 0
}
run_gate "build/SKILL.md 产物落点条款 → 绿" 0 check_artifact "$ENTRY"
# 反向验 A：删掉入口条款，闸门必须红
grep -v "产物落点" "$ENTRY" > "$WORK/skill-no-amap.md"
run_gate "删掉产物落点条款 → 红" 1 check_artifact "$WORK/skill-no-amap.md"
# 反向验 B：长解释缺失（lazy 创建 + 三问），闸门必须红
check_amap() { [ -f "$1" ] && grep -qF "Lazy 创建" "$1" && grep -qF "难逆转" "$1" && grep -qF "固定落点表" "$1"; }
run_gate "artifact-map 长解释 → 绿" 0 check_amap "$AMAP"
printf '占位\n' > "$WORK/amap-empty.md"
run_gate "空长解释 → 红" 1 check_amap "$WORK/amap-empty.md"

echo
echo "== 汇总 =="
echo "  通过 $PASS · 失败 $FAIL · 跳过 $SKIP"
if [ "$FAIL" -gt 0 ]; then
  echo "  有闸门没按预期反应。修好之前，它的绿灯不算数。"
  exit 1
fi
if [ "$SKIP" -gt 0 ]; then
  echo "  有闸门没跑。跳过不等于通过。"
  exit 2
fi
echo "  全部符合预期：坏的会红，好的会绿。"
exit 0
