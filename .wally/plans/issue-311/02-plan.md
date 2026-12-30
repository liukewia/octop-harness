# octop-harness 与 deepagents 0.7.41 兼容性修复技术方案

> 需求单号：ISS-31（GitHub issue #311）
> 组件/仓库：`github.com/octop-harness`，基线分支 `develop`（从该基线拉分支，不直接修改基线）

---

## 0. 前置说明：验收标准待确认

需求澄清中有一项未关闭（CP-001-1：缺少验收标准）。本方案先按 issue 的 "Expected behavior" 推导出下面的验收口径，请需求方确认或修订：

| 编号 | 验收项 |
|---|---|
| AC-1 | 干净环境（Python 3.12）`pip/uv pip install octop-harness==<修复版本>` 后，`from octop_harness.memory import MemoryRuntime` 成功 |
| AC-2 | 上述结论在 `deepagents==0.7.35 / 0.7.40 / 0.7.41`（以及依赖解析器选出的最新 0.7.x）下均成立 |
| AC-3 | `MemoryRuntime` 中 reducer 的行为在各 deepagents 版本下保持一致，无功能回归 |
| AC-4 | 发布修复版本（暂定 1.0.12），依赖约束不再解析到已知不兼容组合 |
| AC-5 | （关联仓库）Octop 的 `scripts/install.sh` 末尾校验 `from octop.infra.agents.manager import AgentManager` 通过 |

---

## 1. 方案概述

### 1.1 问题根因

- `src/octop_harness/memory/runtime.py:17` 导入了 deepagents 的私有模块：
  `from deepagents._messages_reducer import _messages_delta_reducer`
- deepagents 0.7.41 删除了 `deepagents/_messages_reducer.py`，reducer 迁到 `langgraph.graph.message._messages_delta_reducer`。
- `pyproject.toml:36` 的约束是 `deepagents>=0.7.35,<0.8`，0.7.41 落在区间内，所以全新安装必然命中，`octop_harness.memory` 导入链整体失败。

### 1.2 修复思路

issue 给了两条路径，本方案**以"根治"为主、以"收紧依赖"为辅**：

1. **根治（主方案）**：在 harness 内新增一层兼容导入，不再硬依赖 deepagents 的私有模块路径，按顺序尝试多个来源。
2. **依赖约束（辅助）**：不在 harness 里直接排除 `0.7.41`，因为代码修复后该版本是可用的，排除反而会让用户被锁在旧版本。止血措施只放在尚未修复的下游（Octop 仓库和安装脚本）。

### 1.3 兼容导入策略

导入顺序为：

```
1. deepagents._messages_reducer._messages_delta_reducer   # deepagents <= 0.7.40，与其内置行为保持一致
2. langgraph.graph.message._messages_delta_reducer        # deepagents >= 0.7.41（langgraph 1.2.24 已确认存在）
3. 都失败 -> 抛出带版本信息的 ImportError，说明已安装的 deepagents/langgraph 版本及预期来源
```

**为什么 deepagents 优先、langgraph 兜底：**

- 旧版本 deepagents 自带的 reducer 可能与 langgraph 中的实现存在细微差异。先取与已安装 deepagents 配套的实现，可以保证旧版本用户的行为零变化。
- 新版本 deepagents 本身就从 langgraph 导入，行为天然一致。

两条路径都是私有符号，因此需要**集中在一处**，后续上游再变动时只改一个文件。

---

## 2. 改动点

> 以下文件路径来自 issue 描述，具体行号和模块布局以 `develop` 基线实际代码为准，编码阶段先核对。

### 2.1 harness 仓库（本次主要改动）

| # | 文件 | 改动 |
|---|---|---|
| 1 | `src/octop_harness/_compat.py`（新增，名称可按仓库惯例调整） | 实现 `_messages_delta_reducer` 的兼容导入：先 deepagents，后 langgraph，最后抛出信息明确的 `ImportError`；注释写明各版本边界和原因 |
| 2 | `src/octop_harness/memory/runtime.py:17` | 将 `from deepagents._messages_reducer import _messages_delta_reducer` 改为从 `_compat` 导入 |
| 3 | 全仓库其他位置 | 全局检索 `deepagents\._`、`langgraph\..*\._` 等私有导入，一并纳入兼容层或确认无风险，避免同类问题在下个 deepagents 版本再次出现 |
| 4 | `pyproject.toml` | 保留 `deepagents>=0.7.35,<0.8`；核对 `langgraph>=1.0,<2.0` 下限是否需要上调（见 3.2）；版本号升至 1.0.12 |
| 5 | `tests/`（新增） | 增加导入冒烟测试和兼容层单元测试（见第 4 节） |
| 6 | CI 配置 | 增加依赖矩阵：deepagents 最低版本（0.7.35）、0.7.40、0.7.41 及最新 0.7.x，各跑一次导入冒烟测试 |
| 7 | CHANGELOG / 发布说明 | 记录 1.0.11 与 deepagents 0.7.41 不兼容，修复见 1.0.12，并附临时规避方法 |

### 2.2 关联仓库（Octop，不在本次已选定的组件内，需另行确认）

| # | 文件 | 改动 |
|---|---|---|
| 1 | Octop `pyproject.toml` | `octop-harness[all]>=1.0.11` 上调为 `>=1.0.12`，使源码安装也能拿到修复 |
| 2 | Octop `scripts/install.sh` | 修复版本发布前，可临时加一条 `deepagents!=0.7.41`（或 `==0.7.40`）的 pin，参照现有 `mcp<2` 的做法；harness 1.0.12 发布且 Octop 依赖上调后移除 |

### 2.3 已发布的 1.0.11

PyPI 上的 1.0.11 无法修改。建议：

- 发布 1.0.12 作为修复版本；
- 视团队策略决定是否 yank 1.0.11（yank 后，显式 `==1.0.11` 仍可安装，但解析器不会主动选它）；
- 在 issue 和发布说明里保留 `deepagents==0.7.40` 的临时规避命令。

---

## 3. 风险与应对

### 3.1 私有符号再次变动
- **风险**：deepagents 和 langgraph 的这个符号都是私有 API，将来可能再次改名或移动。
- **应对**：集中在 `_compat.py`；失败时抛出带版本信息的明确错误；CI 增加"最新 0.7.x"的定期或每次构建验证，尽早发现。
- **备选**：若团队希望彻底摆脱私有依赖，可在 harness 内自行实现等价 reducer。但这会带来语义漂移和维护成本，不作为本次默认方案。

### 3.2 langgraph 版本下限
- **风险**：harness 声明 `langgraph>=1.0,<2.0`，但仅验证了 1.2.24 含该符号。若 langgraph 较早版本没有该符号，而用户装的是"新 deepagents + 旧 langgraph"，会导入失败。
- **应对**：deepagents 0.7.41 自己从 langgraph 导入该符号，它的依赖声明必然保证了可用的 langgraph 下限，实际上不会出现这种组合。仍需在 CI 用最低 langgraph 版本做一次验证。如发现最低版本不满足，再上调 harness 的 langgraph 下限。

### 3.3 行为差异
- **风险**：deepagents 旧版内置 reducer 与 langgraph 中的实现可能不完全等价。
- **应对**：导入顺序保证了各版本使用与其 deepagents 配套的实现；增加针对 `MemoryRuntime` 的行为测试（消息追加、按 id 更新、删除等 reducer 语义），在两条导入路径下跑同一组用例。

### 3.4 `__init__` 级联导入
- **风险**：`octop_harness/memory/__init__.py` 在导入时即加载 `runtime`，任何导入错误都会让整个 memory 包不可用。
- **应对**：本次不改导入结构，只修复来源；但错误信息要足够明确，便于用户自查。

### 3.5 下游发布时序
- **风险**：Octop 的依赖上调必须在 harness 1.0.12 发布到 PyPI 之后，否则 Octop 的安装依旧失败。
- **应对**：先发 harness，再改 Octop；中间用 install.sh 的临时 pin 兜底，并在 Octop 依赖更新后移除。

---

## 4. 验证思路

### 4.1 自动化测试（harness 仓库）

1. **导入冒烟测试**：`from octop_harness.memory import MemoryRuntime` 能成功导入。
2. **兼容层单元测试**：用 monkeypatch 或 `sys.modules` 模拟三种情形，断言选取结果正确：
   - 仅 deepagents 路径可用；
   - 仅 langgraph 路径可用；
   - 两者都不可用，抛出的 `ImportError` 含版本信息。
3. **reducer 行为测试**：两条路径下对同一组消息输入，断言输出一致。
4. **CI 依赖矩阵**：Python 3.12（以及项目支持的其他版本）× deepagents（0.7.35 / 0.7.40 / 0.7.41 / 最新 0.7.x）。

### 4.2 复现与回归（手工，对应 issue 复现步骤）

```bash
# 修复前：确认复现
uv venv /tmp/repro --python 3.12
uv pip install --python /tmp/repro/bin/python "octop-harness==1.0.11"
/tmp/repro/bin/python -c "from octop_harness.memory import MemoryRuntime"   # 预期失败

# 修复后：用本地构建的 wheel 验证
uv venv /tmp/verify --python 3.12
uv pip install --python /tmp/verify/bin/python ./dist/octop_harness-1.0.12-*.whl
/tmp/verify/bin/python -c "from octop_harness.memory import MemoryRuntime; print('ok')"

# 对其他 deepagents 版本逐一验证
for v in 0.7.35 0.7.40 0.7.41; do
  uv pip install --python /tmp/verify/bin/python "deepagents==$v"
  /tmp/verify/bin/python -c "from octop_harness.memory import MemoryRuntime; print('$v ok')"
done
```

### 4.3 下游验证（关联仓库）

- 在干净环境执行 Octop 的 `scripts/install.sh`，确认最后一步 `from octop.infra.agents.manager import AgentManager` 通过，不再出现 `Verification failed: core modules cannot be imported`。
- 从源码安装 Octop（`octop-harness[all]>=1.0.12`），验证同样通过。

### 4.4 发布后检查

- 用全新环境执行 `pip install octop-harness`（不 pin 版本），确认解析到 1.0.12 且可导入。
- 确认发布说明和 issue 已关联修复版本。

---

## 5. 待确认事项

1. 验收标准（第 0 节）是否认可，尤其是 deepagents 的验证版本范围。
2. 修复版本号是否定为 1.0.12，是否 yank 1.0.11。
3. Octop 仓库及其 `install.sh` 的改动是否纳入本次范围，因为它不在已选定的 `github.com/octop-harness` 组件内。
4. 是否接受兼容层依赖两个私有符号，还是倾向于在 harness 内自实现 reducer。