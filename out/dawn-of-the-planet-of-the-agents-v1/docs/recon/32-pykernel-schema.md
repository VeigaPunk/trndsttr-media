# 32 pykernel-schema — pykernel 波次编排 + 递归自改进 schema

范围：本 lane 只做只读侦察 + 在 `/fast/scratch/dawn/tmp/` 做无 spawn 的 2-lane 仿真试跑；未改仓库文件，未调用任何付费生成。报告路径：`/fast/scratch/dawn/recon/wave1/32-pykernel-schema.md`。

## 0. 结论摘要

- **pykernel = omp `eval` 工具的持久 Python 内核**。它原生暴露 `agent()`、`wait()`、`AgentHandle`（以及 `completion()`、`judge()`、`tool.*`、`read/write/output/sh`）。不需要 `tool.task`，也不靠 CLI 子进程。
- 实测主会话已在**一个 pykernel cell 内**用 `agent(prompt, agent="sol-quick", label=...)` 一次性 spawn 了 32 个 `@m_flash` leaf（`SPAWNED 32`），并把 handle 快照落盘到 `/fast/scratch/dawn/state/wave1_handles.json`。本设计直接推广该已验证模式。
- **MEASURED**：`read help://eval/agents` 被拒绝：`Unknown topic 'agents' for eval. Available: judge, helpers, browser, archive, commit, dsm.`（本会话 eval 存在，但没有 `agents` help topic）。完整契约在 omp 源码树 `docs/tools/eval.md`（§`agent()`/`wait()`/`workpool()`/Auto-backgrounding/Limits）。
- 上限：`agent()` **不占** `task.maxConcurrency` 槽；每个 handle 计入会话级 `async.maxJobs`（默认/上限 100）。32 leaves 安全，留 ~68 给同会话其它后台任务（**SOURCE** `docs/tools/eval.md:282`）。
- 模型路由：用 `agent="sol-quick"`（`~/.omp/agent/agents/sol-quick.md:4` `model: "@m_flash"`，`thinking-level: high`，`spawns: ""`）。不要传 `model=`：本机 `task.perCallModel: "off"`（`~/.omp/agent/config.yml:136`），docs 要求 `perCallModel` 为 `eval`/`on` 才接受 per-call model。
- 持久化的可靠单元是**磁盘上的报告/JSON 文件 + sha256**，不是内核里的 handle：handle 是 process-local，settled 后 30 分钟或 owner 结束即驱逐（**SOURCE** `docs/tools/eval.md:228`；`handle-bridge.ts:79` 报错 `unknown agent handle <id>; result expired — read agent://<id>`）。
- 本报告给出三套 schema（wave manifest / iteration loop / production manifest）、`/fast/scratch/dawn/state/` 目录布局、≤120 行参考 Python（实测 114 行）及无 spawn 的 2-lane gate 试跑结果。

## 1. pykernel 实测事实（MEASURED / SOURCE）

### 1.1 内核内省（MEASURED，eval py cell 直接执行）

命令（通过 eval `py`）：
```python
import inspect
print([k for k in globals() if ... ])
inspect.signature(agent), inspect.signature(wait), inspect.signature(tool)
```
关键输出（exit 0）：
```text
globals: ..., '_Handle', 'AgentHandle', 'CompletionHandle', 'read', 'write', 'sh', 'output', 'tool', 'functions',
         'agent', 'wait', 'completion', 'judge', 'judge_batch'
agent function (prompt, *, agent=None, label=None, schema=None, schema_mode=None, isolated=None, apply=None, merge=None, tools=None, model=None) 'Start a background subagent and return its handle.'
wait function (handles, timeout=None, *, raise_errors=True) 'Wait for agent/completion handles in input order.'
tool _ToolProxy ... 'Define kernel tools or invoke host-side tools by attribute.'
AgentHandle attrs: ['_result','_schema','agent','cancel','done','handle','id','kind','output','send','status','wait']
CompletionHandle attrs: ['_result','_schema','attempts','cancel','done','id','kind','status','wait']
```
- `tool` 是动态 Proxy（`Object.keys(tool)` 为空，但 `typeof tool.task === "function"`；未调用 `tool.task`，避免 spawn）。
- `agent()` 源码（eval py cell 内 `inspect.getsource(agent)`）：组装 `{"prompt", "agent"?, "label"?, "schema"?, "schemaMode"?, "isolated"?, "apply"?, "merge"?, "tools"?, "model"?}` 后 `_bridge_call("__agent__", args)`，返回 `AgentHandle(id, agent, schema)`。
- `AgentHandle` 方法（**SOURCE** `packages/coding-agent/src/eval/py/prelude.py:721-786`，本地 checkout `/home/vgpnk/checkouts/omp-1951-build`）：
  - `.id`, `.agent`, `.handle == f"agent://{id}"`, `.kind == "agent"`
  - `.status` 属性：`__status__` bridge 返回 `"running" | "completed" | "failed" | "cancelled"`（**SOURCE** `handle-bridge.ts:19`）
  - `.wait(timeout=None)` 返回结果或抛错；`.send(message)` 等价于 `write({"path": "agent://<id>", "content": ...})`；`.output(**kwargs)` 等价于 `output(id)`；`.cancel()`；`.done()`；`__await__`
  - `.wait()` 消费交付；`_handle_value` 规则：若 snapshot 有 `data` 返回 `data`；否则有 `schema` 时 `json.loads(text)`，无 schema 返回 `text`；`running` 抛 `TimeoutError`；`failed/cancelled` 抛 `RuntimeError`
- `wait(handles, timeout=None, raise_errors=True)`（**SOURCE** `prelude.py:824-870`，docs `docs/tools/eval.md:242-244`）：
  - 接受 handle 列表或单个 handle；字符串 `"agent://<id>"` 会被重建为 `AgentHandle(id, "task", schema=None)`（`_schema=None` ⇒ 返回 raw text）；按输入顺序返回结果
  - 超时：整次调用抛 `TimeoutError`（`_handle_value` 的 TimeoutError 不被 `except RuntimeError` 捕获，直接冒出）；`raise_errors=False` 时 failed/cancelled 以 `RuntimeError` 对象放在对应槽位
  - **等待期间暂停 eval cell watchdog**（docs `eval.md:117` execution flow 第 5 步、`eval.md:244`）；恢复后重新计时。cell 超过 60s 默认自动转后台 job，之后用外层 `wait` 工具或保活 cell。

### 1.2 主会话 32-lane 实测（MEASURED）

- 主会话 transcript：`/home/vgpnk/.omp/agent/sessions/-Projects-ytchan/2026-12-18T00-16-57-860Z_01a28682-5404-774f-a1eb-9fd7e9eda1aa.jsonl`
  - line 111：eval py cell 定义 `LANES`（32 项），循环 `h = agent(prompt, agent="sol-quick", label=f"w1-{num}-{slug}")`，把 `{num, slug, agent_id: h.id, handle: h.handle, report, status: "spawned"}` 追加后写 `/fast/scratch/dawn/state/wave1_handles.json`。
  - line 115：该 eval 的 job_result 输出，末尾 `SPAWNED 32`；每行形如 `01 image-catalog w1-01-image-catalog agent://w1-01-image-catalog`。
  - line 124-126：另一个 eval cell 直接对已 spawn 的 handle 调 `h.send(msg)` 做中途 steering，结果 `sent update to 17 ['01', '02', '03', '04', ...]`，无需重启 leaf。
  - line 134-136：主会话调 `wait(handles, raise_errors=False)`，该 cell 立即返回 `[backgrounded as waiting-32, no deadline; result arrives as follow-up; never poll]`——长等待自动转后台 job，结果以 follow-up 交付；不应轮询。
- 现有状态文件：`/fast/scratch/dawn/state/wave1_handles.json`（8328 B，`wave="recon-wave1"`, `started_at="2026-12-18T00:27:02Z"`, 32 lanes；字段 `num, slug, agent_id, handle, report, status`）。这是**旧快照格式**，缺 `gate` / `report_sha256` / 时间与失败信息；本报告 schema 向下兼容它。
- 报告落盘事实：`ls /fast/scratch/dawn/recon/wave1/` 在本 lane 写报告前已出现 `01-image-catalog.md`（28137 B）、`05-audio-speech.md`（20629 B）、`09-3d-catalog.md`（24113 B）、`10-world-catalog.md`（27983 B）等，说明 leaf 以 `write` 报告文件为交付契约。

### 1.3 并发/深度限制（SOURCE）

本机 `~/.omp/agent/config.yml`：
- `modelRoles.m_flash: amr-max/deepseek-v4.1-flash-1214:max`（line 107）；fallback chain `m_flash` → amr-pro → commandcode → mistral → opencode-go（lines 197-201）。
- `task.maxConcurrency: 800`（line 129，`task` 工具与 `workpool` 的 worker 上限；`agent()` 不受此槽限制）
- `task.maxRecursionDepth: 3`（line 130）；omp 默认 `1`（**SOURCE** `docs/tools/eval.md:282`）。depth 由子代理嵌套递增，`canSpawnAtDepth` 判断 `taskDepth < maxRecursionDepth`（**SOURCE** `packages/coding-agent/src/task/types.ts:283-284`、`task/executor.ts:5554-5566`）。本机允许 Main(0)→lead(1)→worker(2)→worker(3) 三层嵌套；若生产波次让 lane 再嵌套 worker，需规划 depth（`sol-quick.md:6 spawns: ""` 表示 sol-quick 不主动派生子代理）。
- `task.agentModelOverrides: task: anthropic/claude-opus-5-5:medium`（lines 133-135）；`task.perCallModel: "off"`（line 136）。
- `agent()` 计数在会话级 `async.maxJobs`（默认/上限 100）；满时报 `Background job limit reached`（**SOURCE** `docs/tools/eval.md:282`）。
- `workpool(agent=..., name=..., context=..., fresh_agents=...)` 是另一种选择：keep-alive 池，容量受 `task.maxConcurrency` 限制，适合大批量同形小任务批处理；本生产 32 个异构 lane 用 `agent()` 更直接（每个 lane 独立上下文、独立报告，且与已实测的 wave1 一致）。**INFERENCE**

### 1.4 handle 生命周期与恢复（SOURCE + MEASURED）

- **SOURCE** `docs/tools/eval.md:228`：completion handles process-local，settled 后 30 分钟或 owner session 结束时驱逐；`agent()` 的 job 是会话 asyncJobManager 的正常 async job，owner teardown 时取消。`handle-bridge.ts:79`：job 不存在/过期时 `resolveHandle` 抛 `unknown agent handle <id>; result expired — read agent://<id>`。
- **SOURCE** `docs/tools/eval.md:238`：eval 子代理是 keep-alive agents；可用 `write agent://<id>` 发消息，`history://<id>` 读 transcript；agent 输出可用 `output(id)` / `read("agent://<id>")` 读最新结果。
- **INFERENCE（编排结论）**：
  1. 内核重启（OOM/崩溃/`reset:true`）会丢 `handles` 变量；持久事实必须落盘到 `/fast/scratch/dawn/state/waves/<wave>/wave.json` + 各 lane 的 `report_path` 文件。
  2. 只要 job 仍在 asyncJobManager 中，`wait(["agent://<id>", ...])` 可重连；若已过期，则改用 `read("agent://<id>")`/`output(id)` 或（推荐）只依赖磁盘报告与 sha256。
  3. 不要把 `schema` 结构化返回作为唯一交付：`agent(..., schema=...)` 时 `.wait()` 返回解析后的 `data`；但重连 handle 的 `_schema=None`，只返回文本。磁盘 JSON 报告才是门禁输入。

## 2. 波次编排协议（spawn ≤32 → wait → 落盘 → gate 下一波）

1. **单 cell spawn**：准备 `SHARED` prompt + lanes 列表（`lane, slug, task, report_path`），循环 `h = agent(prompt, agent="sol-quick", label=f"{wave_id}-{lane}-{slug}")`。`label` 会成为 agent id 前缀（实测 `w1-01-image-catalog`）。每 spawn 一个就把 `{lane, agent_id, handle, status:"spawned", report_path, gate:{state:"pending"}}` 追加进内存，全部 spawn 完立刻 `atomic_json` 写 `waves/<wave_id>/wave.json`（原 wave1 cell 即如此，line 111）。
   - `assert len(lanes) <= 32`；若同会话还需并发 async bash/其它 agent，留出 `async.maxJobs=100` 余量（32 leaves + 32 nested 仍 < 100；但每个 subagent 自己的会话也有独立 100 上限，**INFERENCE**）。
   - 每个 lane 的 prompt 必须写明：只允许写指定 `report_path`（+ `/fast/scratch/dawn/tmp/` 小临时文件）、只读规则、证据等级要求（MEASURED/SOURCE/INFERENCE）、最终回复 3-6 行。
2. **wait**：独立 cell 调 `wait(handles, timeout=1800, raise_errors=False)`（等待暂停 watchdog；实测主会话 `wait(handles)` cell 返回 `[backgrounded as waiting-32, no deadline; result arrives as follow-up; never poll]`，结果以 follow-up 交付，用外层 `wait` 工具而非轮询）。捕获 `TimeoutError` 表示仍有 lane running；此时保留 handles（或 `agent://` 列表），下个 cell 继续 `wait` 或 `h.status` 查询，不要重 spawn。
3. **轮询状态 + 收尾**：对每个 handle 读 `.status`（`completed|failed|cancelled|running`）；错误信息从 `wait(..., raise_errors=False)` 返回的 `RuntimeError` 槽位取。更新 `wave.json`：`status`、`finished_at`、`error`、`report_sha256`、`report_bytes`、lane `gate`。
4. **lane gate**：检查 `status=="completed"`、`report_path` 存在、非空（如 ≥200 字符）、含证据等级标记（至少 `MEASURED` 或 `SOURCE`）、无 `TODO` 占位。写 `gate: {state: "pass"|"fail", checks: {...}}`。
5. **wave gate**：所有 lane 的 `status=="completed"` 且 lane gate `pass` ⇒ `wave.gate.state="passed"`，写 `checked_at`、`failed_lanes: []`；否则 `"failed"` + `failed_lanes`，下一波禁止 spawn（参考 Python 的 `spawn_wave(..., prior_wave=...)` 直接 `RuntimeError` 阻断）。
6. **下一波**：只有上一波 `gate.state=="passed"` 才允许新 wave（或 gate 条件可按生产需要设为 `required_lanes` 子集；但默认全 lane 必须通过）。失败 lane 的修复策略：不改原 `wave.json` 历史，新建 `wave1-r1`（或同 wave 下追加 `retry_of` 字段并保留旧 attempts），仅对 failed lanes 重新 spawn，报告路径带 `-r1` 后缀避免覆盖证据。
7. **递归自改进 loop**（非波次，跨 attempt）：每个 attempt 由一个 leaf（或小批 leaf）产出候选 artifact + 度量；`record_attempt` 对比 current best 与 guards：
   - `verdict = "keep"` iff `guards_ok` 且 metric 改善（`direction=lower` 时 `value < best_base`，`higher` 时 `>`）；否则 `"revert"`。
   - keep：更新 `metric.best` 与 `current_best_attempt`，artifact 进入 kept 集（记录 sha256）；revert：保留尝试记录与 hash，但 artifact 不进入最终清单（或标记 `reverted:true`）。
   - 记录 `baseline_metric`、`metric_value`、`metric_delta`、`attempt`、`verdict`、`guards_ok`、artifact hashes、时间；对齐 `out/lunar-spellcast/reports/recursive-si.json` 的 `baseline_metric/best_metric/runs[{id,status,metric,commit,guardFailed,auditFailed}]/guard_failed_ever/changed_paths/diff_stat` 语义（**SOURCE** `out/lunar-spellcast/reports/recursive-si.json:22-68` 与 `/fast/scratch/lunar/autoresearch/out-decode/summary.json`）。
   - 与 omp 内置 autoresearch 的差异：内置 `log_experiment` 的 `status` 是 `keep|discard|crash|checks_failed` 且 scope/off-limits 只是记录、不是硬 gate（**SOURCE** `docs/autoresearch.md` §Tools/§Scope）。本 schema 的 `verdict` 用 `keep|revert` 并在编排层强制 gate（更严格）。

## 3. 目录布局（`/fast/scratch/dawn/state/`）

```text
/fast/scratch/dawn/state/
├── production-manifest.json              # 最终生产清单（单一入口；包含 waves/loops/assets/deliverables/gates）
├── waves/
│   └── <wave_id>/                        # 例：wave1-recon, wave2-assets, wave3-production
│       ├── wave.json                     # wave manifest（唯一真相，原子替换；见 §4.1）
│       ├── events.jsonl                  # 追加式事件：spawned/wait_timeout/collected/gate_evaluated/steered
│       └── lanes/
│           └── <lane>.json               # 可选：agent schema 结构化结果（非唯一真相）
├── iterations/
│   └── <loop_id>/                        # 例：loop-cover-v1
│       ├── loop.json                     # iteration loop 文档（baseline/attempts/verdict/best）
│       └── attempts/
│           └── <NNN>-<slug>.json         # 可选：单 attempt 快照（loop.json 已内嵌也可）
├── hashes/
│   ├── <wave_id>.sha256                  # sha256sum -c 兼容（相对 state/ 或绝对路径）
│   └── production.sha256                 # kept artifacts + repo deliverables（相对 out 根）
└── legacy/
    └── wave1_handles.json                # 现存快照归档（导入 waves/wave1-recon/wave.json 后移动）
```

- 所有状态写入用 `atomic_json`：写同目录 `<name>.tmp` 后 `os.replace`。注意 `/fast` 与 `/home` 不同文件系统：`state/` 内原子替换没问题；若写仓库 `out/`（`/home`）下的 manifest，临时文件必须建在目标目录同盘再 `os.replace`，跨盘 `os.replace` 会 `EXDEV`（**INFERENCE**）。
- 大媒体资产不进 `/fast/scratch`（**MEASURED** `df -h /fast /home`：`/dev/nvme0n1p2 804G 799G 5.1G 100% /fast`；`/dev/mapper/root 930G 491G 436G 53% /home`）：资产放仓库 `out/dawn-.../`，`state/` 只放 manifest、报告、sha256 与小型 JSON/日志。
- 现有 `/fast/scratch/dawn/state/wave1_handles.json` 建议由 Main 导入为 `waves/wave1-recon/wave.json`（映射 `num→lane`，`report→report_path`，`status:"spawned"→"running"`，补齐 `gate`），原文件移入 `legacy/` 保留。

## 4. JSON schemas

### 4.1 Wave manifest — `state/waves/<wave_id>/wave.json`

```json
{
  "kind": "dawn-wave-manifest",
  "schema_version": 1,
  "id": "wave1-recon",
  "title": "production recon wave 1",
  "started_at": "2026-12-18T00:27:02Z",
  "finished_at": null,
  "pykernel": {
    "owner": "Main",
    "agent_role": "sol-quick",
    "model_role": "@m_flash",
    "max_leaves": 32,
    "spawned_count": 32
  },
  "rule": {
    "read_only": true,
    "paid_calls_allowed": false,
    "writes_allowed": ["/fast/scratch/dawn/recon/wave1/", "/fast/scratch/dawn/tmp/"]
  },
  "gate": {
    "state": "pending",
    "checked_at": null,
    "rule": "all lanes completed + lane gate pass; otherwise next wave blocked",
    "failed_lanes": [],
    "criteria": [
      "lane.status == completed",
      "report exists, bytes >= 200",
      "report contains EVIDENCE grade (MEASURED or SOURCE)",
      "no TODO placeholder"
    ]
  },
  "lanes": [
    {
      "lane": "01",
      "slug": "image-catalog",
      "agent_id": "w1-01-image-catalog",
      "handle": "agent://w1-01-image-catalog",
      "status": "completed",
      "started_at": "2026-12-18T00:27:02Z",
      "finished_at": "2026-12-18T00:29:10Z",
      "report_path": "/fast/scratch/dawn/recon/wave1/01-image-catalog.md",
      "report_sha256": "…64 hex…",
      "report_bytes": 28137,
      "gate": {
        "state": "pass",
        "checks": {
          "report_exists": true,
          "report_nonempty": true,
          "has_evidence_grade": true,
          "no_placeholder": true
        }
      },
      "model_observed": "amr-max/deepseek-v4.1-flash-1214:max",
      "error": null
    }
  ]
}
```

- `status` 枚举：`pending | spawned | running | completed | failed | cancelled | timed_out | gate_failed`（建议在 `collect_wave` 里把 `h.status=="running"` 超时映射为 `timed_out`，其余按 `running|completed|failed|cancelled`）。
- 兼容既有 `wave1_handles.json` 的 `num/slug/agent_id/handle/report/status` 字段：本 schema 用 `lane` 替代 `num`、`report_path` 替代 `report`，导入时转换即可。

### 4.2 Iteration loop — `state/iterations/<loop_id>/loop.json`

```json
{
  "kind": "dawn-iteration-loop",
  "schema_version": 1,
  "loop_id": "loop-cover-v1",
  "wave_id": "wave3-production",
  "lane": "cover-art",
  "objective": "maximize cover visual score while keeping target_checks + disclosure",
  "metric": {
    "name": "cover_quality_score",
    "direction": "higher",
    "unit": "score",
    "baseline": 0.60,
    "best": 0.72,
    "target": 0.85,
    "max_iterations": 4
  },
  "guards": {
    "frozen_files": ["docs/VERIFICATION.md"],
    "scope_paths": ["out/dawn-*/assets/images/"],
    "paid_calls_max": 2,
    "paid_calls_used": 1,
    "disclosure_required": true,
    "require_generation_sidecar": true
  },
  "attempts": [
    {
      "attempt": 0,
      "label": "baseline",
      "started_at": "2026-12-18T01:00:00Z",
      "finished_at": "2026-12-18T01:02:00Z",
      "agent_id": "w3-cover-baseline",
      "verdict": "keep",
      "verdict_reason": "baseline reference",
      "baseline_metric": 0.60,
      "metric_value": 0.60,
      "metric_delta": 0.0,
      "guards_ok": true,
      "artifacts": [
        {
          "role": "cover",
          "path": "out/dawn-.../assets/images/cover-a.jpg",
          "sha256": "…64 hex…",
          "bytes": 384007,
          "width": 3840,
          "height": 2160,
          "generation_sidecar": "out/dawn-.../assets/images/cover-a.jpg.generation.json",
          "sidecar_sha256": "…64 hex…",
          "provider_task_id": "mit_…",
          "model": "gpt-image-2.6-sunburst",
          "synthetic": true
        }
      ],
      "input_hashes": {"prompt_sha256": "…", "reference_sha256": []},
      "diff_stat": {"files_changed": 0, "insertions": 0, "deletions": 0},
      "evidence": "MEASURED"
    }
  ],
  "current_best_attempt": 1,
  "outcome": "improved",
  "gate": {"state": "pass", "checked_at": "2026-12-18T01:20:00Z", "checks": ["metric improved", "guards ok"]}
}
```

- `verdict` 枚举：`keep | revert`（可扩展 `crash | checks_failed` 对应 `recursive-si.json` 的 status 语义；本生产门禁统一写 `revert`，并用 `guards_ok:false`/`error` 说明原因）。
- 每次 attempt 必须记录 `artifact.sha256`；keep 的 artifact 进入 `hashes/production.sha256` 与最终 production manifest；revert 的保留记录但标 `"kept": false`，防止回收站资产混入交付。
- `metric.baseline` 创建后不可变；`metric.best` 仅在 keep 时更新；最多 `max_iterations`（attempt 0 baseline 不计或计按需）。预算字段对应**MEASURED**事实：`recursive-si.json` 的 `colour_loop` 只有 2 iterations（baseline + 1 improvement），且 limitations 明确"2 iterations … 不建立一般递归自改进"（`out/lunar-spellcast/reports/recursive-si.json:329`）。

### 4.3 Final production manifest — `state/production-manifest.json`

对齐仓库已有 `out/lunar-spellcast/manifest.json`（`kind: "lunar-production-manifest"`, `schema_version: 1`, `root`, `paths_relative_to`, `source_clip`, `timeline`, `platforms.<p>.{video,cover,metadata}`, `assets`, `reports`, `summary`, `evidence`）与 `out/lunar-spellcast/reports/verification.json`（`kind`, `schema_version`, `generated_at`, `environment`, `checks[]`, `counts`, `overall_ok`, `warnings`, `limitations`, `not_claimed`）的惯例（**SOURCE** 实测 `jq 'keys'`）。

```json
{
  "kind": "dawn-production-manifest",
  "schema_version": 1,
  "production_id": "dawn-of-the-planet-of-the-agents",
  "title": "DAWN OF THE PLANET OF THE AGENTS",
  "generated_at": "2026-12-18T…Z",
  "paths_relative_to": "out/dawn-…",
  "state_dir": "/fast/scratch/dawn/state",
  "creative_dna": {
    "fusion": "2001: A Space Odyssey × Dawn of the Planet of the Apes",
    "monolith": "DualSense-like obsidian controller monolith (original design; no Sony/PlayStation marks)"
  },
  "environment": {"ffmpeg": "…", "python": "…", "omp": "omp/19.7.1", "bun": "…"},
  "waves": [
    {
      "wave_id": "wave1-recon",
      "manifest_path": "/fast/scratch/dawn/state/waves/wave1-recon/wave.json",
      "manifest_sha256": "…64 hex…",
      "gate": "passed",
      "lanes_passed": 32,
      "lanes_total": 32,
      "report_paths": ["/fast/scratch/dawn/recon/wave1/01-image-catalog.md", "…"]
    }
  ],
  "loops": [
    {
      "loop_id": "loop-cover-v1",
      "path": "/fast/scratch/dawn/state/iterations/loop-cover-v1/loop.json",
      "sha256": "…64 hex…",
      "outcome": "improved",
      "baseline_metric": 0.60,
      "best_metric": 0.72,
      "kept_attempt": 1
    }
  ],
  "assets": {
    "images": [
      {
        "id": "poster-hero",
        "role": "poster",
        "path": "assets/images/poster-hero.jpg",
        "sha256": "…64 hex…",
        "bytes": 1234567,
        "width": 8192,
        "height": 5461,
        "model": "nano-banana-3",
        "provider_task_id": "…",
        "generation_sidecar": "assets/images/poster-hero.jpg.generation.json",
        "sidecar_sha256": "…64 hex…",
        "synthetic": true,
        "disclosure_required": true
      }
    ],
    "video": [],
    "audio": [],
    "three_d": []
  },
  "platform_deliverables": [
    {
      "platform": "youtube",
      "kind": "video",
      "path": "deliverables/youtube/dawn-youtube.mp4",
      "sha256": "…64 hex…",
      "bytes": 0,
      "probe_report": "reports/youtube/ffprobe.json",
      "verify_report": "reports/youtube/verify.json",
      "edit_manifest": "deliverables/youtube/dawn-youtube.mp4.manifest.json",
      "metadata": "deliverables/youtube/metadata/youtube.metadata.json",
      "synthetic_media": {"declared": true, "field": "status.containsSyntheticMedia", "value": true, "operator_required": true}
    }
  ],
  "gates": {
    "wave1_recon": "passed",
    "media_verify": "pending",
    "synthetic_disclosure_ack": "operator_required",
    "live_upload": "not_executed"
  },
  "checks": [
    {"id": "sha256_files", "ok": true, "evidence": "MEASURED", "command": "sha256sum -c ...", "exit_code": 0}
  ],
  "evidence": {"grade_legend": {"MEASURED": "command + exit code", "SOURCE": "file:line or URL", "INFERENCE": "unverified reasoning"}},
  "limitations": [],
  "not_claimed": []
}
```

- 生成资产必须带 `.generation.json`（`schema_version:1`，字段 `kind, role, platform, provider, model, request{...}, provider_task_id, output{name,sha256,bytes,width,height,duration_seconds,postprocess[]}, synthetic, started_at, finished_at, evidence`；**SOURCE** `docs/GENERATION.md:100-119`）。`production-manifest` 里只保留摘要 + `sidecar_sha256`，真相仍是 sidecar。
- 合成媒体披露：任何 `synthetic: true` 资产进入交付时 `platform_deliverables[].synthetic_media.declared=true` 且 `media metadata --generated` 必须产出 `synthetic_media` 段；live upload 必须 `--ack-disclosure --execute --yes`（**SOURCE** `docs/GENERATION.md:125,133-141`）。本清单把 `gates.live_upload` 保持 `not_executed`/`operator_required`，不得默认通过。

## 5. 参考 Python（114 行，≤120；已做无 spawn 2-lane 试跑）

文件：`/fast/scratch/dawn/tmp/dawn_wave_ref.py`（仅 stdlib；`agent`/`wait` 由 eval pykernel 提供，dry-run 时可注入 fake）。在生产 pykernel 中 `%load /fast/scratch/dawn/tmp/dawn_wave_ref.py` 一次即可。

```python
# dawn_wave.py — pykernel wave orchestration + SI gate (stdlib; agent()/wait() from eval prelude)
import hashlib, json, os, pathlib, time

ROOT = pathlib.Path("/fast/scratch/dawn")
STATE = ROOT / "state"
MAX_LEAVES = 32

def utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def atomic_json(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, path)

def gate_lane(lane, require_grade=True):
    rp = pathlib.Path(lane["report_path"])
    text = rp.read_text(errors="replace") if rp.is_file() else ""
    checks = {
        "report_exists": rp.is_file(),
        "report_nonempty": len(text.strip()) >= 200,
        "has_evidence_grade": (not require_grade) or ("MEASURED" in text or "SOURCE" in text),
        "no_placeholder": "TODO" not in text[:4000],
    }
    ok = all(checks.values())
    lane["report_sha256"] = sha256_file(rp) if checks["report_exists"] else None
    lane["report_bytes"] = rp.stat().st_size if checks["report_exists"] else None
    lane["gate"] = {"state": "pass" if ok else "fail", "checks": checks}
    return lane["gate"]["state"]

def evaluate_wave_gate(wave, require_grade=True):
    failed = []
    for lane in wave["lanes"]:
        gate_lane(lane, require_grade)
        if lane["status"] != "completed" or lane["gate"]["state"] != "pass":
            failed.append(lane["lane"])
    wave["gate"] = {"state": "passed" if not failed else "failed", "checked_at": utcnow(),
                    "failed_lanes": failed,
                    "rule": "all lanes completed + report gate pass; otherwise next wave blocked"}
    return wave["gate"]["state"]

def spawn_wave(wave_id, lanes, shared_prompt, agent_fn=None, prior_wave=None):
    """Spawn <=32 m_flash leaves (agent='sol-quick' -> @m_flash) in this pykernel process."""
    agent_fn = agent_fn or globals()["agent"]
    if len(lanes) > MAX_LEAVES:
        raise ValueError(f"wave has {len(lanes)} lanes; max {MAX_LEAVES}")
    if prior_wave:
        prior = json.loads((STATE / f"waves/{prior_wave}/wave.json").read_text())
        if prior["gate"]["state"] != "passed":
            raise RuntimeError(f"prior wave {prior_wave} gate is {prior['gate']['state']}")
    wave = {"kind": "dawn-wave-manifest", "schema_version": 1, "id": wave_id,
            "started_at": utcnow(), "finished_at": None,
            "gate": {"state": "pending", "failed_lanes": []}, "lanes": []}
    handles = []
    for ln in lanes:
        prompt = (f"{shared_prompt}\nYOUR LANE ({ln['lane']} {ln['slug']}): {ln['task']}\n"
                  f"Write your full report to {ln['report_path']}. Final reply: 3-6 lines max.\n")
        h = agent_fn(prompt, agent="sol-quick", label=f"{wave_id}-{ln['lane']}-{ln['slug']}")
        handles.append(h)
        wave["lanes"].append({
            "lane": ln["lane"], "slug": ln["slug"], "agent_id": h.id, "handle": h.handle,
            "status": "spawned", "started_at": utcnow(), "finished_at": None,
            "report_path": str(ln["report_path"]), "report_sha256": None, "report_bytes": None,
            "gate": {"state": "pending", "checks": {}}, "error": None})
    atomic_json(STATE / f"waves/{wave_id}/wave.json", wave)
    return wave, handles

def collect_wave(wave_id, handles, timeout=1800, wait_fn=None, raise_errors=False):
    wait_fn = wait_fn or globals()["wait"]
    timed_out = False
    try:
        results = wait_fn(handles, timeout=timeout, raise_errors=raise_errors)
    except TimeoutError:
        timed_out, results = True, [None] * len(handles)
    path = STATE / f"waves/{wave_id}/wave.json"
    wave = json.loads(path.read_text())
    for lane, h, res in zip(wave["lanes"], handles, results):
        st = h.status
        lane["status"] = {"completed": "completed", "failed": "failed", "cancelled": "cancelled"}.get(st, st)
        if isinstance(res, BaseException):
            lane["error"] = str(res)
        if lane["status"] != "running":
            lane["finished_at"] = utcnow()
    if not timed_out:
        wave["finished_at"] = utcnow()
    state = evaluate_wave_gate(wave)
    atomic_json(path, wave)
    return wave, state

def record_attempt(loop_path, attempt_no, value, guards_ok, artifacts):
    loop_path = pathlib.Path(loop_path)
    loop = json.loads(loop_path.read_text())
    m = loop["metric"]
    base = m["best"] if m["best"] is not None else m["baseline"]
    improved = value < base if m["direction"] == "lower" else value > base
    verdict = "keep" if guards_ok and improved else "revert"
    attempt = {"attempt": attempt_no, "verdict": verdict, "metric_value": value,
               "baseline_metric": base, "metric_delta": round(value - base, 6),
               "guards_ok": bool(guards_ok), "recorded_at": utcnow(),
               "artifacts": [{"path": str(p), "sha256": sha256_file(p)} for p in artifacts]}
    loop["attempts"].append(attempt)
    if verdict == "keep":
        m["best"], loop["current_best_attempt"] = value, attempt_no
    atomic_json(loop_path, loop)
    return verdict
```

使用顺序（在同一 pykernel 会话中）：
```python
%load /fast/scratch/dawn/tmp/dawn_wave_ref.py
wave, handles = spawn_wave("wave2-...", LANES, SHARED, prior_wave="wave1-recon")
# 下一 cell（允许 60s 自动后台，之后用外层 wait 工具取回；wait 本身暂停 watchdog）
wave, state = collect_wave("wave2-...", handles, timeout=1800)
if state == "passed": ...  # 才允许 spawn wave3
```
注意：`spawn_wave` 若 `prior_wave` 指向的 `wave.json` 不存在会 `FileNotFoundError`——首波不传 `prior_wave`；本 lane 未在真实 `/fast/scratch/dawn/state/` 写入任何文件（试跑把 `STATE` 指向 `/fast/scratch/dawn/tmp/dryrun/state`）。

### 5.1 无 spawn 的 2-lane 仿真试跑（MEASURED）

在 eval pykernel 中执行（fake handle：`FakeAgent` 返回 `id=fake-1..2`、`status` 可控；`fake_wait` 模拟 lane2 失败；**未调用真实 `agent()`**；全部写入 `/fast/scratch/dawn/tmp/dryrun/`）：exit 0，关键输出：
```text
spawned: [('01', 'fake-1', 'spawned'), ('02', 'fake-2', 'spawned')] | calls: 2 | agent arg: sol-quick
wave1 gate: passed | lane gates: [('01', 'completed', 'pass', '2ed916ed9498', 265), ('02', 'completed', 'pass', '46859c9967d5', 251)]
wave2 gate: failed | failed lanes: ['02'] | lane2 err: simulated lane failure
wave3 blocked: prior wave wave-dry-2 gate is failed
verdicts: keep revert revert
loop best: {'name': 'judge_score', 'direction': 'higher', 'baseline': 0.6, 'best': 0.72}
files: ['reports/01-alpha.md', 'reports/02-beta.md', 'state/iterations/dry-loop/loop.json',
        'state/waves/wave-dry-1/wave.json', 'state/waves/wave-dry-2/wave.json']
```
验证了：① wave manifest 原子落盘（含 lane gate + sha256/bytes）；② 全通过 gate → passed；③ 缺报告 + failed lane → gate failed 且 `prior_wave` 阻断下一波；④ 迭代 verdict：metric 提高且 guards ok→keep，guards 失败即使 metric 更高也→revert，metric 低于 best→revert；best 仅 keep 更新。

## 6. 待解未知 / 限制

- **MEASURED**：`help://eval/agents` 在本会话不存在（返回 `Unknown topic 'agents' for eval`）；`docs/tools/eval.md` 是当前 omp 19.7.1 checkout 的文档，运行中的 omp 版本为 `omp/19.7.1`（`omp --version`），但文档与二进制的细微差异未逐行比对（**INFERENCE** 低风险）。
- **未实测**：真实 `agent(..., schema=...)` 的结构化返回（本 lane 未 spawn；基于 `prelude.py` `_handle_value` 与 `handle-bridge.ts` `snapshot.data` 源码推断），生产波次若用 schema 需先在一个小 lane 上验证。
- **未实测**：内核重启后的 `wait(["agent://<id>", ...])` 重连（需 asyncJobManager 仍持 job；源码报错提示过期后读 `agent://<id>`）；不要把它当持久化机制。
- **未实测**：32 并发真实 wave 的端到端完成时间/失败率（主会话已实测 32 spawn 成功，但完整 wait 结果尚未在本报告写作时落盘到 wave.json）。
- **主会话正在运行中**：写作时主会话已发起 32 spawn（MEASURED line 111/115）、对 17 个 lane 做了 steering（MEASURED line 126），并在等待 `waiting-32` 后台 job（MEASURED line 136 返回 `backgrounded as waiting-32, no deadline`）；本报告不假设所有 lane 已完成。现有 `wave1_handles.json` 是我只读读取的既有文件，未修改。
- `task.maxRecursionDepth:3` 只确保 depth 上限判断来自源码；主会话实际 depth 计数方式（Main=0 还是 -1）按 `canSpawnAtDepth(maxRecursionDepth, taskDepth)` 的 `taskDepth < maxRecursionDepth`（SOURCE `task/types.ts:283-284`）解读。
- 生产资产的真实尺寸/模型能力/披露字段以 wave1 其他 lane（01–31）的实测报告为准；本报告只定义编排与 schema。
