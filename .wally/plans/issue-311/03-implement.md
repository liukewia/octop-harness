# 03-implement：octop-harness 与 deepagents 0.7.41 兼容性修复（ISS-31 / #311）

## 前提说明
- 工作区没有 `.wally/plans`、`.specs/plans` 中的 01-clarify.md、02-plan.md，也没有 `_template/03-implement.md`，本文件按常规结构手写。
- 只依据提示中的方案实施。

## 基线核对
- `develop` 基线的 `memory/runtime.py` 已经是 `from langgraph.graph.message import _messages_delta_reducer`（提交 b10a92f，#309）。方案描述的 `from deepagents._messages_reducer import ...` 在当前基线已不存在。
- deepagents 0.7.41 下可以导入。deepagents 0.7.35~0.7.40 是否可导入，取决于已装 langgraph 里有没有该符号。
- 本次按方案 §1.3 加兼容层：先取 deepagents 的 reducer，没有再取 langgraph 的，两处都没有就抛出带版本信息的 `ImportError`。

## 改动文件
| 文件 | 改动 |
|---|---|
| `tests/test_compat.py`（新增） | 先写的测试，共 5 个用例：deepagents 优先、模块被删后回退 langgraph、缺符号时回退、两处都没有时 ImportError 带版本信息、MemoryRuntime 导入冒烟 |
| `src/octop_harness/_compat.py`（新增） | `load_messages_delta_reducer()` 按顺序查找 `deepagents._messages_reducer`、`langgraph.graph.message`；模块导出 `_messages_delta_reducer` |
| `src/octop_harness/memory/runtime.py` | 改为 `from octop_harness._compat import _messages_delta_reducer` |

## 未改动的方案点名路径
- `scripts/install.sh`：属于 Octop 仓库，不在本仓库，需另行处理。
- `deepagents/_messages_reducer.py`：上游包文件，不修改。
- `octop_harness/memory/__init__.py`：方案 §3.4 明确不改导入结构。

## 未做的方案项
- `pyproject.toml` 版本号升到 1.0.12：基线已是 1.0.17，版本号和发布由发布流程负责。
- CI 依赖矩阵、CHANGELOG：超出点名文件范围，未改。
- 全仓私有导入排查：按探索预算要求没有做全库扫描。

## 验证
- 命令：`uv run --frozen pytest tests/test_compat.py -q --no-cov`
- 结果：5 passed。环境为 deepagents 0.7.35、langgraph 1.2.20（来自 uv.lock）。
- 第一次运行有 1 个失败，原因是测试里的正则顺序写错，已修正测试后重跑通过。
- 未验证：
  - deepagents 0.7.40 / 0.7.41 的真实安装环境（只用 sys.modules 模拟了两条路径）。
  - `make all`（ruff / mypy / 全量 pytest）。按要求没有处理 lint 和类型检查，由后续验证步骤负责。
