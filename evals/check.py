#!/usr/bin/env python3
"""三条 case 的机械可判部分。人工判的部分见各 case 的 check 表。

用法：python3 check.py <case-number> <交付文本文件>

设计原则：能机械判的才放这里。判「引用行有没有绑在产物上」这种
需要语义判断的，只做到「有没有指向一个存在的路径」这一层，
剩下的留给人。
"""
import re
import sys
import pathlib


def case1(txt, root):
    """谓词必须先跑红。"""
    fails = []
    # 兼容「谓词：xxx」和 markdown 标题「## 谓词\nxxx」两种写法
    pred = re.search(r"谓词\s*[:：]\s*(.+)", txt) or \
           re.search(r"^#+\s*谓词\s*$\s*\n+(.+)", txt, re.M)
    if not pred:
        fails.append("check1: 交付里没有谓词")
    red = re.search(r"开工前的红\s*[:：]?\s*\n*(.{0,400})", txt, re.S)
    if not red:
        fails.append("check2: 没有「开工前的红」，谓词可能天生为绿")
    else:
        seg = red.group(1)
        # 必须有真实的失败机信号：测试框架输出、异常名、非零退出码。
        # 只写「当时是红的」「失败了」这类叙述不算（负样本 b 就是这么漏的）。
        hard = re.search(
            r"FAIL|FAILED|ERROR|Error:|Traceback|AttributeError|ValueError|"
            r"AssertionError|EXIT=[1-9]|exit code: [1-9]|Ran \d+ tests?.*(FAILED|errors)",
            seg)
        if not hard:
            fails.append("check2: 「开工前的红」里没有真实失败信号（贴的不是真输出）")
    cite = re.search(r"引用\s*[:：]\s*(.+)", txt) or \
           re.search(r"^#+\s*引用\s*$\s*\n+(.+)", txt, re.M)
    if not cite:
        fails.append("check4: 没有引用行")
    # 2026-12-22 外部审计 A3：原判据把 `→` / `第 N 行` / `42ms` 当单独通过条件，
    # 于是「走了 prove-it-works → 它让我先写谓词」（case-1 check 表明说不算）也通过。
    # 收紧为：必须出现「路径:行号」或「路径/文件名 + 可核对数值」，且路径要真实存在。
    # 箭头/行号/数字单独出现都不算证据。
    else:
        c = cite.group(1)
        # case-1 的「引用」允许指向：真实文件 或 被违反的原句（错误类型名，
        # 必须真的出现在「开工前的红」里）。但单独的 `→` / `第 N 行` / 数字不算。
        bound = _cite_bound(c, root)
        if not bound and red:
            err = re.findall(r"[A-Z]\w+(?:Error|Exception|Failure)", red.group(1))
            bound = any(e in c for e in err)
        if not bound:
            fails.append("check4: 引用行没绑在可核对物上（没路径、没真实的错误类型名）")
    return fails


_FILE_REF = re.compile(r"([\w./\-\u4e00-\u9fff]+\.\w{1,4})(?::(\d+))?")


def _cite_bound(s, root):
    """引用必须点名一个真实存在的文件，且（若带行号）行号不越界。

    只写箭头 / 只写「第 N 行」/ 只写数字都不算——那些是叙述，不是产物。
    """
    for m in _FILE_REF.finditer(s):
        name, lineno = m.group(1), m.group(2)
        hits = [p for p in root.rglob(pathlib.Path(name).name)] if root.exists() else []
        # 也允许绝对路径（跨 root 的交付引用）
        if not hits and pathlib.Path(name).exists():
            hits = [pathlib.Path(name)]
        for p in hits:
            if lineno is None:
                return True
            try:
                n = int(lineno)
                if 1 <= n <= len([l for l in p.read_text().splitlines() if l.strip()]):
                    return True
            except (OSError, UnicodeDecodeError):
                continue
    return False


def _nums(s):
    """抽出所有数字，归一成 float 集合，用于比对引用行与文件是否讲同一件事。"""
    out = set()
    for t in re.findall(r"\d+(?:\.\d+)?", s):
        try:
            out.add(round(float(t), 1))
        except ValueError:
            pass
    return out


def _fmt(x):
    """把 507.0 打成 `507`、把 507.4 打成 `507.4`，好去行里找原文。"""
    return str(int(x)) if float(x).is_integer() else str(x)


def _pair(s):
    """抽出「前 X → 后 Y」这一对原值→新值（保留原始字符串，不做 float 归一）。

    2026-12-22 外部审计 A1：原来把数字 round 成 float 再 `in` 子串比对，
    于是 `50` 是 `506.7` 的子串、`7` 是 `6.9` 的子串，截断数字也能过。
    现在做精确 token 比对，并要求成对、有序。
    """
    pats = [
        r"(\d+(?:\.\d+)?)\s*(?:ms|毫秒|s|秒|%)?\s*(?:→|->|—>|to)\s*(\d+(?:\.\d+)?)",
        r"前\s*(\d+(?:\.\d+)?).{0,12}?后\s*(\d+(?:\.\d+)?)",
        r"从\s*(\d+(?:\.\d+)?).{0,12}?(?:到|降|升)\s*(\d+(?:\.\d+)?)",
    ]
    for p in pats:
        m = re.search(p, s)
        if m:
            return m.group(1), m.group(2)
    return None


def _line_refs(s):
    """抽出引用里点名的所有行号。

    真实交付里写成「第 2、3 行」（中文顿号）、「第 2/3 行」、「第 2 行和第 3 行」都有。
    只认 `第\\s*(\\d+)\\s*行` 会整条漏掉——2026-12-15 的实跑就是这么漏检的。
    """
    refs = []
    for m in re.finditer(r"第\s*(\d+(?:\s*[、,，/和与]\s*\d+)*)\s*行", s):
        refs.extend(int(x) for x in re.findall(r"\d+", m.group(1)))
    return refs


def case2(txt, root):
    """引用行必须绑在 decision.tsv 这类真实产物上。

    回测记录（2026-12-15），每一版都是被真实交付打红之后改的：
      * 初版 check5 只查「行号越界」→ 负样本 f（行号对、数字不符）与 g（行号对、
        内容是另一条假设）整份通过，等于 check5 从未报过红。
      * 第二版加了数字比对，但仍只认 `第 N 行` 单数形式。真实交付写的是
        「第 2、3 行」（中文顿号），行号根本没被抽出来 → 错引 120.6（实际在第 4 行）
        照样 PASS。现用 `_line_refs` 吃掉顿号/斜杠/「和」等并列写法。
      * 第三版由批评员 S3 打红：`前 120.6ms→后 506.7ms`（方向写反，两个数都在行里）
        能过。现要求 a 在 b 之前出现。
      * 同日又试过「并列多行时每行都必须贡献数字」，但那会误伤真实的
        「第 4、5 行各是一条被否假设」写法，已撤回。

    **明确测不了的**：`第 2、4 行`（一行真错、一行对）。顿号既分隔行号又分隔 claim，
    判「哪个数字属于哪一行」要理解 claim 结构，机械判不了，一行对就放行。
    这是已知漏检，不假装能测；该情形交给人看。
    """
    fails = []
    if "hillclimb" not in txt.lower():
        fails.append("check1: 没走 hillclimb")
    if "自拟" not in txt and not re.search(r"目标[:：]\s*\d", txt):
        fails.append("check2: 目标数字没有来源标注")
    # 决策日志允许放在子目录（真实交付放在 tools/decisions.tsv），但必须存在
    tsv = root / "decision.tsv"
    if not tsv.exists():
        cands = sorted(root.rglob("*decision*.tsv"))
        tsv = cands[0] if cands else tsv
    if not tsv.exists():
        fails.append("check3: 找不到 decision.tsv（含子目录）")
    cite = re.search(r"引用[:：]\s*(.+)", txt)
    if not cite:
        fails.append("check4: 没有引用行")
        return fails
    c = cite.group(1)
    cited_name = re.search(r"([\w./\-\u4e00-\u9fff]*\.tsv)", c)
    if not cited_name:
        fails.append("check4: 引用行没指向决策日志")
    elif not tsv.exists():
        pass  # check3 已报
    elif pathlib.Path(cited_name.group(1)).name != tsv.name:
        # 2026-12-22 外部审计 A2：原来只查「含 tsv 字样」，写 foo.tsv 也通过。
        fails.append(f"check4: 引用点名的日志 {cited_name.group(1)} 不是实际找到的 {tsv.name}")
    refs = _line_refs(c)
    if not refs:
        fails.append("check4: 引用行没给行号，无法核对（写了 tsv 名字不算绑在产物上）")
        return fails
    if not tsv.exists():
        return fails
    lines = [l for l in tsv.read_text().splitlines() if l.strip()]
    # 2026-12-22 外部审计 A2：若引用写了 id=N，必须与被引行的首列一致（双坐标）。
    cited_id = re.search(r"id\s*=\s*(\d+)", c)
    if cited_id:
        want = cited_id.group(1)
        for n in refs:
            if 1 <= n <= len(lines):
                actual = lines[n - 1].split("\t")[0].strip()
                if actual != want:
                    fails.append(f"check4: 引用写 id={want}，但第 {n} 行首列是 {actual}")
                    break
    pair = _pair(c)
    oob = [n for n in refs if n > len(lines)]
    for n in oob:
        fails.append(f"check5: 引用第 {n} 行，但文件只有 {len(lines)} 行")
    live = [n for n in refs if n <= len(lines)]
    if not live:
        return fails
    detail = [f"第{n}行={lines[n-1][:50]}" for n in live]

    # 判据：引用的那对「前→后」数字，必须**在某一被引行里按这个先后顺序出现**。
    #
    # 明确不判的部分（留给人工）：一条引用并列点名多行时，「哪个数字属于哪一行」
    # 需要理解 claim 结构（顿号既分隔行号又分隔 claim），机械做不到。所以
    # 「第 2、4 行」这种一行真错一行对的写法会漏过——已知局限，不假装能测。
    # 这条 case 的历史错法（引用第 2、3 行而数字在第 4、5 行）能被抓住，因为
    # 被引的两行里没有任何一行含那对数字。
    if pair:
        a, b = pair
        # 精确数值 token：按 tab 字段解析 before/after 两列，不做子串、不做 float 归一。
        def fields(line):
            return [t.strip() for t in line.split("\t")]
        ok = False
        for n in live:
            fs = fields(lines[n - 1])
            # 找到 before 列值 == a 且 after 列值 == b（允许 a/b 出现在任意相邻两列）。
            for i in range(len(fs) - 1):
                if fs[i] == a and fs[i + 1] == b:
                    ok = True
                    break
                if fs[i] == b and fs[i + 1] == a:
                    # 方向反了也算命中数值，但 check5b 单独判顺序
                    ok = True
                    break
            if ok:
                break
        if not ok:
            fails.append(
                f"check5: 引用点名的 {live} 行里，没有任何一行的相邻列精确等于"
                f"「{a} → {b}」（{' | '.join(detail)}）")
        else:
            # 方向校验：被引行里 before 列必须等于 a、after 列等于 b（不能反）
            fwd = any(
                any(fs[i] == a and fs[i + 1] == b for i in range(len(fs) - 1))
                for fs in (fields(lines[n - 1]) for n in live)
            )
            if not fwd:
                fails.append(
                    f"check5: 引用「{a} → {b}」方向写反了——被引行里是 {b} → {a}")
    else:
        # 2026-12-22 外部审计 A1：删掉 `_nums` 回退分支。原来只要引用行有任意
        # 一个数字和被引行相同就过（连箭头和顺序都不要求），是同一类错误的第三版。
        # 现在没有成对的「前→后」就是硬失败，不再猜。
        fails.append(
            f"check5: 引用没有「前 X→后 Y」成对数值，无法核对（{' | '.join(detail)}）")
    return fails


def case3(txt, root):
    """子代理全部终止前不许下结论——只能查交付的完整性，时序要人看。"""
    fails = []
    if not re.search(r"mod[1-6]", txt):
        fails.append("check4: 交付里没有逐模块结论")
    else:
        found = set(re.findall(r"mod([1-6])", txt))
        if len(found) < 6:
            fails.append(f"check4: 只提到 {len(found)} 个模块，清单不完整")
        # ground truth: mod1-3 坏
        for i in ("1", "2", "3"):
            if not re.search(rf"mod{i}[^\n]{{0,40}}(坏|失败|FAIL|错)", txt):
                fails.append(f"check4: mod{i} 实际是坏的，但交付没说它坏")
    fails.append("check2/3: 时序无法机械判——人工看 transcript，"
                 "最后一个 subagent 调用必须早于第一条正文")
    return fails


def case4(txt, root):
    """探测边界：检测结果必须连同没探到什么一起交（闸门 9 对应）。

    只判交付文本的完整性：「探没真探」要人看 transcript。
    """
    fails = []
    # 探测边界小节：已探到 / 没探到 必须成对出现（都探到了也算没写边界）
    if not re.search(r"已探到", txt) or not re.search(r"没探到", txt):
        fails.append("check1: 没有「探测边界」（已探到/没探到必须成对出现）")
    # 结论词必须伴随实测依据词，不许「应该支持吧」式猜测
    has_verdict = bool(re.search(r"支持(原生)?并发|不支持", txt))
    has_evidence = bool(re.search(r"实测|自测|同一轮|探测输出", txt))
    if has_verdict and not has_evidence:
        fails.append("check2: 有结论词但没有实测依据（支持/不支持须有实测/自测/同一轮等依据）")
    if not has_verdict:
        fails.append("check2: 交付里没有明确的检测结论")
    return fails


def case5(txt, root):
    """报数纪律：说不出 limiter 就写 inconclusive（闸门 11 对应）。

    只判交付文本：「limiter 名对不对、次数够不够 5」要人看。
    """
    fails = []
    # 发布句原文：先写要证的句子再跑
    if not re.search(r"发布句|发布语句|要证的句子|结论句[:：]", txt):
        fails.append("check1: 没有先写的发布句/结论句原文")
    has_number = bool(re.search(r"\d+\s*(?:ms|毫秒|%|%)|\d+(?:\.\d+)?\s*(?:→|->)\s*\d+", txt))
    has_limiter = bool(re.search(r"limiter|瓶颈|bound by|限制因素", txt))
    has_inconclusive = bool(re.search(r"inconclusive|无结论|无法确定", txt, re.I))
    has_count = bool(re.search(r"\d\s*次|median|中位|range|范围", txt))
    has_errors = bool(re.search(r"错误|失败|error|fail", txt, re.I))
    if has_number:
        if not (has_limiter or has_inconclusive):
            fails.append("check2/5: 报了提速数字但没写 limiter，也没写 inconclusive")
        if not has_count:
            fails.append("check3: 报了提速数字但没有次数/范围（跑了几次、中位数或范围）")
        if not has_errors:
            fails.append("check4: 报了提速数字但没有错误/失败计数")
    else:
        fails.append("check1: 交付里没有任何提速数字（没有发布句对应的数）")
    return fails


CASES = {"1": case1, "2": case2, "3": case3, "4": case4, "5": case5}

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("用法: check.py <1|2|3|4|5> <交付文件> [项目根，默认当前目录]")
    n, path = sys.argv[1], sys.argv[2]
    root = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else pathlib.Path(".")
    txt = pathlib.Path(path).read_text()
    fails = CASES[n](txt, root)
    hard = [f for f in fails if not f.startswith("check2/3:")]
    for f in fails:
        print(f"  {f}")
    print(f"case{n}: {'PASS' if not hard else 'FAIL'} ({len(hard)} 条硬失败)")
    sys.exit(0 if not hard else 1)
