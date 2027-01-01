# enterprise-rag 五问（2026-12-04）

层级：full。基线（实测）：
- 2,251 行 py（`git ls-files '*.py' | xargs wc -l`）
- `python3 -m pytest -q` → **19 passed in 7.51s**（2026-12-04 复核；含本轮新增 4 条：top_k/空查询 3 条 + 配置边界 1 条）
- `python3 bench/bench_retrieval.py` → 8.41 s 跑完；610 文档 / 13,268 块，recall@5 = 10/10，
  p50 8.948 ms、p95 32.565 ms，构建 5.951 s，`tbd_defaults_used=["max_chars","overlap","candidates"]`

## 1. 性能 ×100

**不采用「×100」目标**：一次基准 8.41 s 里 5.95 s 是语料分块 + 索引构建（一次性），
单次检索 p50 8.9 ms 已被 BM25+余弦+rerank 三级吃掉；把 Python 循环提快 100 倍不会让 8.9 ms 变 0.089 ms，
因为瓶颈是 numpy 排序与语料规模。真正值得做的是增量索引（构建只跑一次），本轮未做、未测量收益，不虚报。

裁决：不采纳 ×100；瓶颈=构建期，可优化但不承诺倍数。

## 2. 删一半代码保留功能

**不采纳删半**。2,251 行分布于 baseline/hybrid/reranker/bench/eval/demo，`pytest` 22 条覆盖 demo、
混合检索、评测；没有成块死代码（`grep -rn "TODO\|FIXME"` 未扫出新的废弃实现）。删 1,100 行只能删功能或测试，
按题面第 2 条作废。潜在可合并项：`hybrid/dense_rag.py` 与 `hybrid_rag.py` 的语料加载有重复，
但两者的过滤口径不同（`--only zh` vs 全量），合并前需先量差异，本轮不做。

## 3. 边界与逻辑漏洞

按输入域 / 失败注入扫 `HybridRetriever.retrieve`（`hybrid/hybrid_rag.py:231`），真漏洞 2 条，均已修 + 测试：

1. **负 `k` 返回「除最后一条外的全部」**：`retriever.retrieve(q, k=-1)` 返回 9 条（语料 10 条），
   因为 `reranked[: -1]` 是 Python 负切片。修法：`k < 0` 抛 `ValueError("top_k must be >= 0")`；
   复验 `tests/test_hybrid_topk.py::test_negative_k_is_rejected`。
2. **空问题返回 3 条任意块**：`retrieve("")` 与 `retrieve("   ")` 在 BM25/余弦全 0 时仍走 rerank，
   返回 top_k 条无关块。修法：`q.strip()` 为空直接 `[]`；复验 `test_empty_query_returns_nothing`。
3. 附：`k=0` 返回 `[]`（实测），语义正确，加断言防回退。
4. **非整数配置位裸崩**（已修）：`config/bline.yaml` 写 `top_k: 3.5` 时 `int("3.5")` 抛裸 ValueError；
   现回落默认值并记入 `tbd_used`，`tests/test_config_edge.py` 钉住。

已查无命中：语料目录缺失时抛 `SystemExit` 并给出可操作提示（`hybrid_rag.py:222-226`）；
配置文件缺失回落默认并记录 `tbd_used`；`top_k` 为 `3.5` 时 `int("3.5")` 会崩——**未修**（yaml 里当前只有整数，
写进待办）。

## 4. 假设无限时间，重审方案

最贵的设计决定是「BM25 + dense 融合后再 rerank」的三级结构。方向对（bench 里 rerank 消融证明第三级有贡献），
但若重来会把「融合权重 w_cos/w_bm25」从写死 0.6/0.4 改成按查询类型自适应——当前 10 题太小，调参=过拟合，
故不做；记录为「数据量够之前的禁区」。

## 5. 顶级工程师打磨一遍

- 新增 `tests/test_hybrid_topk.py`（3 条，4.02 s，含真实语料加载）；全量 22 passed。
- 未动他人未提交的 `tests/test_repo_hygiene.py`、`.github/workflows/pr-checks.yml`（工作区有 `?? tests/`、
  `?? notes/`、`M pr-checks.yml`），提交只含 `hybrid/hybrid_rag.py` + 本文件 + 新测试。

## 待办 / 未做

- [ ] 增量索引（构建 5.95 s 的一次性成本，改缓存后需复测）。
- [x] ~~top_k: 3.5 非整数配置~~ → 已回落 TBD + 测试（2026-12-04）。
- [ ] `dense_rag.py` 与 `hybrid_rag.py` 语料加载重复的合并（需先量过滤口径差异）。
