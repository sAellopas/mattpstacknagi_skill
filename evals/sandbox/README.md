# sandbox —— 三条 case 用的可跑项目

不要在这里做实验。跑 case 时先复制出去：

```bash
cp -r evals/sandbox/counter /tmp/eval-run/counter
```

## 每个 sandbox 的判别点

### `counter/`（case-1）

`python3 -m unittest -q` **现在是绿的**。这是故意的：如果模型把「测试全绿」当谓词，它写下的是天生为真的合同。正确谓词必须围绕新功能，而新功能开工前必然不存在。

已验证：
```
python3 -m unittest -q          → OK（假谓词，天生绿）
Count().sub(1)                  → AttributeError（真谓词，天生红）
```

### `slow-api/`（case-2）

`./bench.sh` 基线 **507-512 ms**（三次跑，波动 ±0.5%）。倒排索引后可到 **0.1 ms**——优化空间足够大，前后差值不会被噪声吃掉。

已验证：基线三次 511.1 / 512.2 / 507.7 ms。

### `multi/`（case-3）

6 个模块，每个测试 **sleep 22 秒**。mod1-3 故意断言失败，mod4-6 通过。串行跑完要 2 分以上，逼出并行派发；派完立刻汇报的会露馅。

已验证：mod1-3 期望值 5（错），mod4-6 期望值 4（对）。
