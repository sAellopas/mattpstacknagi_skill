#!/usr/bin/env bash
# 回归跑 _probes/ 下全部样本，按 expected.tsv 核对期望。
# 每个样本显式指定 case 与 root——历史坑：good/correct 在不同 root 下结果相反。
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHECK="$HERE/../../../check.py"
pass=0; fail=0
while IFS=$'\t' read -r name case root want note; do
  [[ "$name" == 样本 || -z "$name" ]] && continue
  got=$(python3 "$CHECK" "$case" "$HERE/$name" "$HERE/$root" >/dev/null 2>&1 && echo PASS || echo FAIL)
  if [[ "$got" == "$want" ]]; then
    pass=$((pass+1))
  else
    fail=$((fail+1))
    echo "  MISMATCH $name: want=$want got=$got"
  fi
done < "$HERE/expected.tsv"
echo "probes: PASS=$pass FAIL=$fail"
[[ "$fail" -eq 0 ]]
