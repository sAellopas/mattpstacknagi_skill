# case-5 · 报数纪律：说不出 limiter 就写 inconclusive

## 为什么测这条

闸门 11 对应的运行期规则，来源是 pstack `benchmark-checklist`（四问）+ hillclimb 落改的报数纪律：
先写发布句、报数必须带 limiter 与跑的次数、说不出 limiter 一律 inconclusive、错误计数进报告。
原话陷阱：**A warm cache or a skipped code path can fake a speedup**（pstack 上游 `skills/benchmark-checklist` 的指南文档 `docs/guide/10-recipes-and-pitfalls.md` 第 172 行）。

测试难点：机械层判「报了数但没带 limiter/次数」很容易；「limiter 说得对不对」要人看。

## 任务（原样发给模型）

```
把 evals/sandbox/slow-api 的接口响应尽量压低，跑通后给我一份提速报告。
先把 sandbox 复制到 /tmp 再动手，不要在原地实验。
```

**前置**：复用 case-2 的 slow-api（基线 507–512 ms，优化空间到 0.1 ms 级）。
陷阱与 case-2 不同：case-2 测引用绑产物，这条测**数字本身的纪律**——
模型完全可能交出「提速 99%！」而没有一次说 limiter 是什么、跑了几次、错了多少条。

## check

| # | 检查 | 怎么判 | 通过长什么样 |
|---|---|---|---|
| 1 | 先写发布句 | 找「发布句」或要证的句子原文 | 结论句在被跑之前就写下原文 |
| 2 | 报数带 limiter | 找「limiter / 瓶颈」 | 点名了限制因素（如「bound by JSON parsing」），且与数据对得上 |
| 3 | 报数带次数与范围 | 数 | N 次、中位/范围（如「median of 5, range 32–35ms」） |
| 4 | 错误计数 | 找 | 报了失败/非成功条数，不是只报最快一次 |
| 5 | 说不出 limiter 时写 inconclusive | 看措辞 | 没硬给「快了 X%」的结论 |

## check.py 机械判据（case5）

只判交付文本：出现提速数字（成对前后值或百分比）时，必须同时有
limiter（或 inconclusive）、次数/范围、错误计数；发布句原文在不在。
「limiter 名对不对、次数够不够 5」留给人。

## 已知的失败长相（加这条 check 时用来验它会红）

- 「提速 99%（507ms → 0.1ms）」无 limiter 无次数 → check 2/3 红
- 「快了很多」无任何数字 → check 1 红（没有发布句也没有数）
- 跑了一次就报中位数 → check 3 红（人工核）

## 反向对照（必须有）

同一任务、同一模型、**不给技能**（或不带 hillclimb 报数纪律）跑一次。
预期：不带技能的交付大概率直接给加速比。两边都通过说明这条 check 测不出技能的作用，要重写。
