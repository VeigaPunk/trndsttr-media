# OpenDesign daemon / AMR 媒体 substrate 侦察

- 侦察对象：`/fast/scratch/opendesign/open-design`（只读源码）与当前主机上已运行的 daemon。
- 版本基线：`open-design` / `@open-design/daemon` 均为 `0.27.4`（`package.json:3`、`apps/daemon/package.json:3`）；运行中的 daemon 也报告 `0.27.4`（`GET http://127.0.0.1:7456/api/version`）。
- 侦察方式：源码与文档阅读、`od`/`vela` 的只读 help/version/status、对已运行 daemon 的只读 GET，以及两次不会产生生成任务的最小 POST（非法 `surface`、不存在的 task id）。没有启动新服务，没有停止现有服务，没有调用任何 image/video 生成，没有读取或打印任何密钥，没有提交任何 commit。
- 证据标签：`documented` = 源码/仓库文档证据；`environment_observed` = 本机实际进程或 live daemon 的只读观测；`empirically_tested` = 本次用 Python/HTTP 实际发出的最小请求；`unavailable` = 在允许范围内找不到证据；`operator_required` = 必须由运营/法务或服务方确认。
- 标注约定：正文中显式带标签的句子按标签读取；**未单独带标签、但紧邻源码路径:行号的陈述按 `documented` 读取；紧邻 live 请求/命令输出的陈述按 `environment_observed` 读取；紧邻“本次实测”描述的按 `empirically_tested` 读取。** 这样既保留逐条来源，又避免在每一句重复同一个标签。

> **Lead 补证（2026-12-11）**：worker 的“仓库没有 direct AMR HTTP client”仅描述 open-design daemon 实现，不能推出官方媒体 HTTP 不存在。官方 <https://open-design.ai/help/cloud-api/> 已公开 native API（`documented`）；lead 用契约指定的 AMR key 对 `https://amr-link.open-design.ai/api/v1/media/*` 实测：expand=schema 200（`environment_observed`）、图片生成 202→succeeded→PNG 下载、参考上传 201/200/200（`empirically_tested`）。故本报告最终采用顺序是 **direct native AMR HTTP (adopt) > Vela CLI (optional) > daemon HTTP (optional interop/reject as required substrate)**。daemon/Vela 所见的“0 image/1 video”是另一登录 profile/workspace 的账号范围结果（`environment_observed`），不得覆盖契约 key 的 live 证据。详见 `wire.md` 与 `evidence/`。

## 0. 结论摘要

| 判断 | Verdict | 依据 |
| --- | --- | --- |
| daemon HTTP 作为 AMR 媒体主 substrate | **reject（不建议作为主路径）** | 它把 AMR 媒体生成包装成一个 Node 24 + SQLite + 项目数据目录的本地服务；真正调用 AMR 的仍是外部 `vela` CLI（`apps/daemon/src/media/index.ts:630-646`、`apps/daemon/src/media/vela.ts:405-490,644-790`）。对 Python CLI 而言，引入的运行时依赖远大于它新增的能力。 |
| daemon HTTP 作为已有 OpenDesign 环境下的可选后端 | **optional** | 当机器上已经有 OpenDesign daemon，并且需要它的项目目录、任务持久化、进度/wait、统一错误模型时可用；否则不值得单独部署。 |
| 直接 `vela` CLI 作为 AMR 媒体通道 | **optional** | 命令面完整，但 Vela `UNLICENSED`，且本契约已有官方 native HTTP；仅在环境已安装并登录时作为替代。 |
| 直接调用官方 native AMR media HTTP | **adopt（按 Lead 补证修正）** | 官方 Cloud API 文档与 lead live probe 均确认 `/api/v1/media/*`；它不是“私有假想 endpoint”。open-design 仓库没有 direct client 只是实现选择。 |
| `/api/amr/models` 用于媒体模型选择 | **reject** | 它是 AMR **聊天**模型目录，不是 image/video 媒体目录；媒体目录在 `/api/media/models`、`/api/media/models?cloud=true`、`/api/media/providers/vela/models`（`apps/daemon/src/routes/vela.ts:1218-1252` vs `apps/daemon/src/routes/media.ts:691-750`）。 |
| `/api/artifacts/save` 用于媒体产物 | **reject** | 该接口只接受 HTML，写入 `artifacts/<stamp>-<slug>/index.html`，不是图片/视频存储（`apps/daemon/src/routes/project/index.ts:5906-5932`）。媒体产物走项目文件与 `/raw/` 下载。 |
| plugins 表面用于本阶段 | **optional / reject** | plugins 是 OpenDesign 的技能/模板/工作流包装层；对本流水线的 AMR 媒体传输没有新增能力，且会引入插件信任与安装状态（`apps/daemon/src/routes/plugins/index.ts:502,560,668`）。 |
| 许可证 | **OpenDesign: Apache-2.0；Vela CLI: UNLICENSED** | `package.json:8`、`LICENSE:1`；Vela npm 包元数据为 `"license": "UNLICENSED"`（本机 `node_modules/.pnpm/@powerformer+vela-cli@0.1.13/.../package.json`）。 |

## 1. 可执行的启动信息

### 1.1 本地源码启动（headless）

前置：Node `~24`、pnpm `10.33.2`（`QUICKSTART.md:9,33-34`；`package.json:5,43-44`）。本机实际为 Node `v24.23.0`，来自 fnm 默认别名路径（`environment_observed`）。

```bash
cd /fast/scratch/opendesign/open-design
corepack enable
pnpm install
pnpm --filter @open-design/daemon build   # 生成 apps/daemon/dist/cli.js
export OD_DATA_DIR=/fast/scratch/opendesign/data   # 可写目录；默认是 <repo>/.od
node apps/daemon/dist/cli.js daemon start --headless --port 7456 --host 127.0.0.1
```

- `od daemon start --headless` 的真实实现：`--headless` / `--no-open` / `--serve-web` 都只是“不自动开浏览器”，进程仍在前台运行；`--serve-web` 不是第二个端口，而是让同一个端口提供静态 Web bundle（`apps/daemon/src/cli.ts:9959-9983,10112-10123`）。
- 等价的根命令形式（本机正在运行的就是这个）：
  ```bash
  cd /fast/scratch/opendesign/open-design/apps/daemon
  node dist/cli.js --port 7456 --host 127.0.0.1 --no-open
  ```
  本机 `/proc/278448/cmdline` 实际为上述形式，cd 为 `apps/daemon`，`environment_observed`。
- 健康检查：
  ```bash
  curl -s http://127.0.0.1:7456/api/health   # {"ok":true,...}
  curl -s http://127.0.0.1:7456/api/ready    # 200 / 503
  curl -s http://127.0.0.1:7456/api/version
  ```
  `health` / `ready` / `version` 在启用 `OD_API_TOKEN` 时仍保持开放（`apps/daemon/src/server.ts:3308-3332,8779-8826`）。
- 该进程是普通前台 Node 进程，不是自带 daemonize 的 systemd 服务；需要由外部 supervisor 托管。`od daemon stop` 通过 `POST /api/daemon/shutdown` 触发 SIGTERM（`apps/daemon/src/cli.ts:10125-10160`、`apps/daemon/src/routes/daemon.ts:156-166`）。

### 1.2 Docker 启动

仓库提供单镜像部署，daemon 同时提供 API 和构建好的 Web 静态文件，默认端口 `7456`（`deploy/README.md:1-8,30-42,53`）。

```bash
cd /fast/scratch/opendesign/open-design/deploy
cp .env.example .env
# 在 .env 里设置 OD_API_TOKEN；除非前置反向代理已经认证每个请求
OPEN_DESIGN_IMAGE=ghcr.io/nexu-io/od:latest docker compose up -d --no-build
```

- Compose 默认：`OD_BIND_HOST=0.0.0.0`、`OD_PORT=7456`、`OD_WEB_PORT=7456`、数据卷 `/app/.od`、只读根文件系统、内存上限 `384m`（`deploy/docker-compose.yml:14-27`）。
- 对公网/局域网暴露时必须用 TLS 反向代理；共享的 `OD_API_TOKEN` 是单租户认证，不是用户级权限（`deploy/README.md:60-66`）。

### 1.3 开发生命周期（不是生产入口）

`pnpm tools-dev run web` 会同时起 daemon 和 web，dev 下由 Next.js rewrite `/api/*` 到 daemon（`QUICKSTART.md:173-214`）。仓库明确要求 `pnpm tools-dev` 是唯一的本地开发生命周期入口，旧的 `pnpm dev`/`pnpm start`/`pnpm daemon` 已删除（`QUICKSTART.md:208`）。

### 1.4 关键环境变量

| 变量 | 默认 / 行为 | 证据 |
| --- | --- | --- |
| `OD_PORT` | `7456` | `apps/daemon/src/cli.ts:1290,10114` |
| `OD_BIND_HOST` | `127.0.0.1` | `apps/daemon/src/cli.ts:1291,10115`、`apps/daemon/src/daemon-startup.ts:22,38` |
| `OD_API_TOKEN` | 非 loopback 绑定时的强制 Bearer/Basic token；loopback 默认可绕过 | `apps/daemon/src/server.ts:3236-3258,3308-3381` |
| `OD_DISABLE_API_AUTH` | 仅当可信反向代理已认证所有请求时使用 | `apps/daemon/src/server.ts:3257-3258`、`deploy/README.md:75-84` |
| `OD_ALLOWED_ORIGINS` | 逗号分隔的额外 http(s) origin，用于反向代理/浏览器来源 | `apps/daemon/src/origin-validation.ts:14-29` |
| `OD_DATA_DIR` | daemon 唯一数据根；默认 `<repo>/.od` | `apps/daemon/src/daemon-paths.ts:125-160`、`AGENTS.md:85-100` |
| `OD_MEDIA_CONFIG_DIR` | 覆盖 `media-config.json` 所在目录 | `apps/daemon/src/media/config.ts:10-12,142-155` |
| `VELA_BIN` | 显式指定 Vela 二进制；否则走 AMR runtime 解析 | `apps/daemon/src/integrations/vela-command.ts:241-276` |
| `AMR_HOME` | AMR 配置根；默认 `~/.amr` | `apps/daemon/src/integrations/vela.ts:446-456` |

### 1.5 持久化依赖

- daemon 在启动时把 `OD_DATA_DIR` 解析为 `RUNTIME_DATA_DIR`，所有 daemon 数据都从它派生；默认是 `<repo>/.od`（`apps/daemon/src/daemon-paths.ts:125-160`、`apps/daemon/src/server.ts:1432`、`AGENTS.md:85-100`）。
- SQLite：`<RUNTIME_DATA_DIR>/app.sqlite`（`apps/daemon/src/routes/daemon.ts:63-70`、`apps/daemon/src/server.ts:3587`）。
- 项目文件：`<RUNTIME_DATA_DIR>/projects/<projectId>/`（`apps/daemon/src/server.ts:1472`、`apps/daemon/src/projects.ts:129-147`）。
- HTML artifacts：`<RUNTIME_DATA_DIR>/artifacts/`（`apps/daemon/src/server.ts:1467`、`apps/daemon/src/routes/project/index.ts:5906-5932`）。
- 插件锁与插件状态：`<RUNTIME_DATA_DIR>/od-plugin-lock.json`、插件表（`apps/daemon/src/server.ts:1439`、`apps/daemon/src/routes/daemon.ts:55-60`）。
- AMR/Vela 登录配置不在 daemon 数据目录中，默认位于 `~/.amr/config.json`（可用 `AMR_HOME` 覆盖）；daemon 只读该配置并通过 `vela` 子进程工作（`apps/daemon/src/integrations/vela.ts:446-456`、`apps/daemon/AGENTS.md:28`）。
- 本机已运行 daemon 的观测：`dataDir=/fast/scratch/opendesign/data`，`app.sqlite` 约 8.4 MB，61 张表，`projects` 1 行、`media_tasks` 0 行、`installed_plugins` 478 行（`GET /api/daemon/status`、`GET /api/daemon/db`，`environment_observed`）。
- 媒体 provider 的 BYOK 配置/密钥位于 `media-config.json`（`apps/daemon/src/media/config.ts:1-28,142-155`）；本次没有读取或打印该文件。

## 2. AMR 在 OpenDesign 里的真实位置

- AMR runtime 的 id 是 `amr`，可执行文件是 `vela`，模型发现走 `vela model list --all --format json` / `vela model preset --format json`（`apps/daemon/src/runtimes/defs/amr.ts:577-635,671-676`）。
- 媒体生成不是 daemon 自己实现的 AMR HTTP client：`apps/daemon/src/media/index.ts:630-646` 在 `def.provider === 'vela'` 时调用 `renderVelaImage` / `renderVelaVideo`；这两个函数最终通过 `runVelaCommand` 启动 `vela` 子进程（`apps/daemon/src/media/vela.ts:405-490,644-790`、`apps/daemon/src/integrations/vela-command.ts:257-278`）。
- 媒体模型目录同样来自 CLI：`vela media models --json`（`apps/daemon/src/media/vela.ts:1028-1043`），解析后按 image/video 与 capabilities 归一化。
- 在本 dispatcher 中，`vela` provider 只接 image/video；audio 走 OpenAI/MiniMax/ElevenLabs 等其他 provider（`apps/daemon/src/media/index.ts:630-646` 只有 vela image/video 分支）。因此“AMR 媒体生成”在本仓库实际等于“AMR 图片/视频生成”。
- 仓库没有 AMR 媒体 REST client；`apps/daemon/AGENTS.md:28` 明确要求 Vela-owned 资源（team/resource 等）经 `src/integrations/vela-command.ts` 调 CLI，禁止新增 direct HTTP clients。源码中唯一能看到的 AMR HTTP 路径是错误字符串里的 `/api/v1/media/images/tasks/...`，用于从失败 stderr 恢复已提交的 task id，不是可用的 client（`apps/daemon/src/media/vela.ts:83-90`）。因此“open-design 仓库内的 direct client”是 `unavailable`；**官方 native HTTP 服务能力已由 Lead 补证，不受此仓库内部约束影响。**
- 版本注意：仓库的开发/打包工具把 `@powerformer/vela-cli@0.1.13` 作为可选的 workspace 依赖（`tools/dev/package.json:28`、`tools/pack/package.json:30`），本机 PATH 上的 `vela` 是 `0.1.8`，仓库 node_modules 里也有 `0.1.13` 的原生二进制。daemon 的解析顺序会优先使用 AMR runtime 解析到的路径；如果 PATH 上的旧版被选中，可能出现“登录成功但媒体命令不兼容”的版本漂移（`QUICKSTART.md:212`、`apps/daemon/src/media/vela.ts:63-70`）。这是部署风险，不影响 HTTP 形状。

## 3. 关键 HTTP shapes

下列路径的完整清单可在 `/fast/scratch/opendesign/od-routes.tsv` 中检索；行号指向 `apps/daemon/src/` 下的源码。

### 3.1 模型目录

#### `GET /api/media/models`

- 路由：`apps/daemon/src/routes/media.ts:691-722`。
- 无 `cloud=true` 时返回静态注册表：

```json
{
  "providers": [{"id":"vela","label":"OpenDesign Cloud"}],
  "image": [{"id":"vela/gpt-image-2","label":"gpt-image-2 (Cloud)","provider":"vela","caps":["t2i","i2i"],"default":true}],
  "video": [{"id":"vela/doubao-seedance-2-0-260128","label":"seedance-2.0 (Cloud)","provider":"vela","caps":["t2v","i2v"]}],
  "audio": {"music":[...],"speech":[...],"sfx":[...]},
  "aspects": ["1:1","16:9","9:16","4:3","3:4"],
  "videoLengthsSec": [3,5,8,10,15,30],
  "audioDurationsSec": [...]
}
```

- 本机观测：26 个 provider、54 个 image、34 个 video；其中 `provider=="vela"` 的 image 9 个、video 4 个（`GET http://127.0.0.1:7456/api/media/models`，`environment_observed`）。
- 这是静态目录，不代表当前账号的 entitlement；实际账号目录要用下面的 cloud 形式。

#### `GET /api/media/models?cloud=true&projectId=<id>`

- 路由：`apps/daemon/src/routes/media.ts:691-718`。
- 需要 `projectId`，并做项目 read 授权；返回 `{video,image,source:"account_workspace_catalogue"}`，失败返回 503 `MEDIA_CATALOG_UNAVAILABLE`。
- 本机观测（同一账号）：`imageCount=0`、`videoCount=1`，唯一 video 是 `vela/magi-2`（`environment_observed`）。与静态目录的 9/4 个 `vela/*` 条目差距很大，说明静态目录不能当作账号可用性。

#### `GET /api/media/providers/vela/models?workspaceId=<id>&refresh=1`

- 路由：`apps/daemon/src/routes/media.ts:724-750`。
- 仅 loopback same-origin；返回 `{ok,image,video,source}`；失败 `{ok:false,error:"MEDIA_CATALOG_UNAVAILABLE",detail:...}`。
- 底层就是 `vela media models --json`（`apps/daemon/src/media/vela.ts:1028-1043`）。本机直接跑该 CLI 得到 `{"models":[{"model":"magi-2","kind":"video","capabilities":{...}}]}`，与 daemon 返回的 0 image/1 video 一致（`environment_observed`）。

#### `GET /api/amr/models`

- 路由：`apps/daemon/src/routes/vela.ts:1218-1252`；响应契约：`packages/contracts/src/api/registry.ts:192-200`。
- Shape：

```json
{
  "source": "preset | remote",
  "models": [{"id":"deepseek-v4.1-flash","label":"deepseek-v4.1-flash","enabled":true,"default":true}],
  "refreshing": false,
  "stale": true,
  "remoteError": "optional"
}
```

- 这是 **聊天模型** 目录，字段是 `id/label/enabled/default/价格/metadata`，没有 surface/aspect/duration 等媒体字段。本机第一次请求 `source=preset`、11 个模型、`refreshing=true`；几秒后变为 `source=remote`、54 个模型、`refreshing=false`（`environment_observed`）。缓存刷新间隔是 10 分钟（`apps/daemon/src/runtimes/amr-model-cache.ts:27-29`）。
- 结论：不能用于选择 AMR 图片/视频模型；媒体模型用 `media models` 系列。

#### `POST /api/amr/web-intent` / `GET /api/integrations/vela/status`

- `web-intent` 生成 AMR 控制台的浏览器跳转 intent，需要已登录的 AMR 上下文；不是生成接口（`apps/daemon/src/routes/vela.ts:1106-1130`）。
- `status` 返回 `{loggedIn,sessionState,profile,configPath,user,account,credentialRevision,...}`，其中 `account` 可能含 plan/balance；本机只读取了 `loggedIn/sessionState/plan` 三个字段（`environment_observed`）。该接口适合做 preflight，不适合嵌入生成流程。

### 3.2 创建媒体任务

#### `POST /api/projects/:id/media/generate`

- 路由：`apps/daemon/src/routes/media.ts:1317-1360`。
- 前置条件：
  - 项目必须已存在于 daemon SQLite（`getProject(db, req.params.id)`）；否则 404 `project not found`（`apps/daemon/src/routes/media.ts:1326-1329`）。
  - `isLocalSameOrigin` 必须通过；没有 `Origin` 时，Host 必须匹配 loopback/允许的 browser host（`apps/daemon/src/origin-validation.ts:212-255`）。
  - 项目授权：本地未绑定 Workspace 的普通项目直接放行（`apps/daemon/src/collab/project-request-authority.ts:216-217`）；绑定 Workspace 的项目需要 workspace/member 头或 tool token。
- 请求体（`handleGenerate` 读取的字段，`apps/daemon/src/routes/media.ts:319-333,451-478`；CLI 组装见 `apps/daemon/src/cli.ts:2331-2364`）：

```json
{
  "surface": "image | video | audio",
  "model": "vela/magi-2",
  "prompt": "text",
  "output": "optional/project-relative-name.mp4",
  "aspect": "16:9",
  "quality": "low | medium | high（仅部分 Cloud image）",
  "resolution": "1080p",
  "length": 4,
  "duration": 8,
  "voice": "voice-id",
  "audioKind": "music | speech | sfx",
  "language": "Chinese,Yue",
  "loop": true,
  "promptInfluence": 0.7,
  "compositionDir": ".hyperframes-cache/<id>",
  "image": "refs/first-frame.png",
  "images": ["refs/first-frame.png", "refs/ref.png"]
}
```

- 必填：`surface`、`model`；`surface` 只能是 image/video/audio，否则 400 `BAD_REQUEST`（`apps/daemon/src/routes/media.ts:320-333`）。
- Vela 输入图上限：默认最多 5 张（视频可由目录里的 `max_input_images` 覆盖）；CLI 和 renderer 都会校验（`apps/daemon/src/media/vela.ts:70,146-149,671`）。
- 响应：`202 Accepted`（`apps/daemon/src/routes/media.ts:580-585`）：

```json
{"taskId":"<uuid>","status":"running","startedAt":1797027391933}
```

- 语义：请求返回时只是 **已受理**；字节在后台由 `generateMedia` 写入项目目录，完成后 task 变 `done` 并带 `file` 元数据（`apps/daemon/src/routes/media.ts:374-390,490-585`）。
- 没有幂等键：每次 POST 都 `randomUUID()` 新建 task 并启动一次生成（`apps/daemon/src/routes/media.ts:376`）；调用方重试前必须先按 task 状态判断，不能盲目重发，否则可能重复计费。
- 错误形状：`sendApiError` 返回 `{"error":{"code","message",...}}`（`apps/daemon/src/http/api-errors.ts:14-40`）；但部分旧路径仍返回 `{"error":"..."}` 字符串（例如 wait 的 404），客户端要兼容两种。
- 本机实测（`empirically_tested`）：Python 3.14.8 `urllib` 从 loopback 向 `/api/projects/<id>/media/generate` POST `{"surface":"bogus","model":"vela/magi-2","prompt":"x"}`，无 `Origin`、无 token，得到 `400 {"error":{"code":"BAD_REQUEST","message":"surface must be image, video, or audio"}}`。说明 Python 到该路由的 same-origin/授权链在本地可用，且未创建 task。

#### `POST /api/tools/media/generate`

- 路由：`apps/daemon/src/routes/media.ts:1362-1378`。
- 这是 daemon 给 **它自己 spawn 的 agent** 用的 tool-token lane：必须带 `Authorization: Bearer <OD_TOOL_TOKEN>`，token 是 run-scoped、按 operation/endpoint 校验的（`apps/daemon/src/tool-tokens.ts:18,40`）。
- 没有独立的 token 签发 HTTP 接口；外部 Python CLI 不应假设自己能拿到这种 token。结论：**reject**，外部调用走 `/api/projects/:id/media/generate`。

### 3.3 查询任务

#### `GET /api/projects/:id/media/tasks?includeDone=1`

- 路由：`apps/daemon/src/routes/media.ts:1517-1620`。
- 响应：

```json
{
  "tasks": [
    {
      "taskId": "...",
      "sequence": 42,
      "batchId": "...",
      "batchIndex": 1,
      "batchSize": 1,
      "runId": "optional",
      "status": "queued | running | done | failed | interrupted",
      "startedAt": 1797027391933,
      "endedAt": 1797027410000,
      "elapsed": 18,
      "surface": "video",
      "model": "vela/magi-2",
      "progress": ["last 3 progress lines"],
      "progressCount": 7,
      "file": {"name":"out.mp4","size":123,"mtime":1797027410000,"kind":"video","mime":"video/mp4"},
      "error": {"message":"...","status":400,"code":"...","retryable":false,"nextStep":"..."}
    }
  ]
}
```

- `progress` 只保留最后 3 行，`progressCount` 是全量计数；`file` 只在 done 且文件能在项目目录中确认时出现；`error` 只在 failed/interrupted 时出现（`apps/daemon/src/routes/media.ts:1575-1610`）。
- 没有“按 taskId GET 单个任务”的独立路由；单任务查询用 wait。

### 3.4 等待任务

#### `POST /api/media/tasks/:id/wait`

- 路由：`apps/daemon/src/routes/media.ts:1424-1515`。
- 请求：

```json
{"since": 0, "timeoutMs": 25000}
```

- `timeoutMs` 会被 clamp 到 `[0, 25000]`；默认 25000（`apps/daemon/src/routes/media.ts:1484-1488`）。所以单次 HTTP 最多等 25 秒，不是长连接 SSE。
- 行为：如果 task 已经 terminal，或者 `progress.length > since`，立即返回；否则在 task 的 waiter 集合里等，直到进度、terminal 或超时。响应：

```json
{
  "taskId": "...",
  "status": "queued | running | done | failed | interrupted",
  "startedAt": 1797027391933,
  "endedAt": null,
  "progress": ["new progress lines since `since`"],
  "nextSince": 12,
  "file": {"name":"out.mp4","size":123,"mtime":1797027410000,"kind":"video","mime":"video/mp4","model":"vela/magi-2","surface":"video","providerNote":"...","providerId":"vela","providerError":null,"usedStubFallback":false,"intentionalStub":false,"warnings":[]},
  "error": {"message":"...","status":400,"code":"...","subject":"prompt","retryable":false,"nextStep":"..."}
}
```

- Shape 定义：`apps/daemon/src/media/task-store.ts:36-46,180-196`；`file` / `error` 的条件见 `task-store.ts:189-192`。
- 轮询约定：把 `nextSince` 作为下一次的 `since`；不要用 0 重放，否则会重复打印已经消费的进度（`apps/daemon/src/cli.ts:2539-2541`）。
- 终态：`done` 带 `file`；`failed`/`interrupted` 带 `error`（`apps/daemon/src/media/tasks.ts:4-9,14-34`）。错误对象可能包含 `subject`（prompt/input_image/output_image）、`retryable`、`nextStep`（`apps/daemon/src/media/task-error.ts:27-55`）。
- 生命周期：terminal task 在 **1 小时** 后被计划 GC，从内存 map 和 SQLite 中删除；如果仍有 waiter 或所属 run 仍活跃，GC 会顺延（`TASK_TTL_AFTER_DONE_MS`，`apps/daemon/src/media/task-store.ts:47-50,166-178`）。所以下载和归档应在 1 小时内完成，或者由调用方自己持久化。
- 本机实测（`empirically_tested`）：POST 不存在的 task id，`timeoutMs=0`，返回 `404 {"error":"task not found"}`。

### 3.5 下载/读取产物

媒体 task 的 `file` 只是元数据，不含字节。下载走项目文件路由：

#### `GET /api/projects/:id/raw/<project-relative-path>`

- 路由：`apps/daemon/src/routes/project/index.ts:7147-7280`。
- 返回原始字节，`Content-Type` 由扩展名推导（`res.type(file.mime).send(file.buffer)`），支持 ETag/Last-Modified 条件请求；项目 read 授权（`apps/daemon/src/routes/project/index.ts:7147-7232`）。
- Web 端就是这么拼 URL 的：`projectFileUrl()` → `projectRawUrl()` → `/api/projects/<id>/raw/<每段 URI 编码的路径>`（`apps/web/src/providers/registry.ts:2664-2670,3407-3424`）。
- 例：
  ```bash
  curl -sS -o out.mp4 \
    "http://127.0.0.1:7456/api/projects/<id>/raw/out.mp4"
  ```

#### `GET /api/projects/:id/files/<project-relative-path>`

- 路由：`apps/daemon/src/routes/project/index.ts:7751-7778`。
- 同样返回 bytes + MIME；它和 `/raw/` 的区别主要是前者是更通用的文件读取入口，`/raw/` 是 Web 预览/下载使用的稳定 URL。两者都受项目 read 授权约束。
- 注意：`/api/projects/:id/files`（无路径）是 **列表**，返回 `{files:[{name,size,mtime,mime,kind}]}`（`apps/daemon/src/routes/project/index.ts:6677-6700`），不要和单文件读取混淆。

#### 产物元数据

`generateMedia` 返回并写入 task 的 `file` 字段（`apps/daemon/src/media/index.ts:907-923`）：

```json
{
  "name": "out.mp4",
  "size": 123456,
  "mtime": 1797027410000,
  "kind": "video",
  "mime": "video/mp4",
  "model": "vela/magi-2",
  "surface": "video",
  "providerNote": "vela/magi-2 · ... · 123456 bytes",
  "providerId": "vela",
  "providerError": null,
  "usedStubFallback": false,
  "intentionalStub": false,
  "warnings": []
}
```

`providerError` / `usedStubFallback` 是判断“真实生成”还是“占位/降级”的关键；release 构建默认禁用 stub，除非显式 `OD_MEDIA_ALLOW_STUBS=1`（`apps/daemon/src/media/index.ts:9-35,611-616,857-864`）。

### 3.6 artifacts 与 plugins 表面

- `POST /api/artifacts/save`：请求 `{identifier?,title?,html}`，把 HTML 写到 `<dataDir>/artifacts/<timestamp>-<slug>/index.html`，返回 `{path,url,lint}`；`url` 形如 `/artifacts/<dir>/index.html`。只服务 HTML artifact，不处理图片/视频（`apps/daemon/src/routes/project/index.ts:5906-5932`）。
- `POST /api/artifacts/lint`：请求 `{html}`，返回 `{findings,agentMessage}`，是 HTML anti-slop linter；无模型调用（`apps/daemon/src/routes/project/index.ts:5934-5952`）。
- `POST /api/upload`：头像/附件类的通用 multipart 上传，返回 `{files:[{name,path,size}]}`（`apps/daemon/src/routes/project/index.ts:5892-5904`）；如果要把参考图放进项目供 media generate 使用，应使用 `POST /api/projects/:id/files`（multipart 字段 `file`）或 `POST /api/projects/:id/upload`，而不是 `/api/upload` 的临时路径。
- `POST /api/projects/:id/files`：multipart `file` 或 JSON `{name,content,encoding}`，返回 `{file: meta, version?, versionWarning?}`（`apps/daemon/src/routes/project/index.ts:7792-8035`）。
- `GET /api/plugins`：返回 `{plugins:[...]}`，本机 478 个；字段包括 `id,title,version,sourceKind,source,manifest,trust,capabilitiesGranted,...`（`apps/daemon/src/routes/plugins/index.ts:502`，`environment_observed`）。
- `POST /api/plugins/install`、`POST /api/plugins/:id/apply`：安装/应用插件，受 trust 与项目授权约束（`apps/daemon/src/routes/plugins/index.ts:560,668`）。
- `POST /api/projects/:id/plugins/share-tasks` + `POST /api/plugins/share-tasks/:id/wait`：插件分享任务的长轮询，形状与 media wait 类似，同样 25 秒上限（`apps/daemon/src/routes/plugins/index.ts:1019-1040`）。
- 结论：plugins 是 OpenDesign 的技能/模板/工作流层，不是 AMR 媒体传输层；如果 trndsttr 只需要“提交生成、拿文件”，不需要引入插件安装/信任模型。artifacts 的 HTML 保存/lint 也只适合 OpenDesign 的预览产物，不适合二进制媒体归档。

## 4. 认证、安全与对外暴露

- 启用 `OD_API_TOKEN` 后，`/api/*` 中间件对 **loopback peer** 直接放行；非 loopback 请求必须带匹配的 Bearer token 或浏览器 Basic credentials（`apps/daemon/src/server.ts:3308-3381`）。`health/ready/version` 即使带 token 也保持开放（`server.ts:3310-3320`）。
- 如果 `OD_BIND_HOST` 不是 loopback 且没有 `OD_API_TOKEN`，daemon 直接拒绝启动（`apps/daemon/src/server.ts:3236-3258`）。
- media generate 还有独立的 same-origin 检查：跨 origin 返回 403 `cross-origin request rejected`（`apps/daemon/src/routes/media.ts:1318-1323`）。因此它不是“拿到 token 就能从任意机器调用”的公开 API；远程部署必须同时处理 `OD_ALLOWED_ORIGINS`、Host 头和反向代理。
- tool token lane 是给 daemon 自己 spawn 的 agent 用的，按 endpoint/operation 校验（`apps/daemon/src/tool-tokens.ts:18,40`；`apps/daemon/src/routes/media.ts:1424-1460`）。外部 Python 不应依赖它。
- 共享 token 是单租户认证，不是用户级权限；公网必须 TLS，推荐只绑 loopback 或放在认证反向代理后（`deploy/README.md:60-66`）。
- 本机进程绑定 `127.0.0.1:7456`，因此本次所有观测都不需要 token（`environment_observed`）。

## 5. 是否适合 Python CLI

### 5.1 可行流程（如果选择 daemon）

1. 确认 daemon：`GET /api/health`、`GET /api/daemon/status`。
2. 创建/取得项目：`POST /api/projects`，body `{id,name}`，id 必须匹配 `[A-Za-z0-9._-]{1,128}`（`apps/daemon/src/routes/project/index.ts:3936-3950`、`apps/daemon/src/projects.ts:1600-1604`）；响应 `{project,conversationId}`（`apps/daemon/src/routes/project/index.ts:4596-4600`）。
3. 取账号媒体目录：`GET /api/media/models?cloud=true&projectId=<id>`，或直接读 `vela media models --json`。
4. 提交：`POST /api/projects/<id>/media/generate`，拿 `taskId`。
5. 轮询：`POST /api/media/tasks/<taskId>/wait`，body `{since,timeoutMs:25000}`，循环直到 `done/failed/interrupted`，每次用 `nextSince` 更新 `since`。
6. 下载：`GET /api/projects/<id>/raw/<file.name>`；保存后用 `file.size`/`mtime` 校验。
7. 失败：读 `error.code/message/retryable/nextStep`；不要自动重发，除非 `retryable === true` 且没有“重复计费”风险（daemon 没有幂等键）。

最小 Python 伪代码（未执行；只示意 shape 与轮询顺序）：

```python
# pseudo-code; no live generation was run
base = "http://127.0.0.1:7456"
pid = "my-project"
# 1) create project if absent: POST /api/projects {"id": pid, "name": "trndsttr"}
# 2) submit
accepted = post(f"{base}/api/projects/{pid}/media/generate", {
    "surface": "video", "model": "vela/magi-2",
    "prompt": "...", "output": "out.mp4", "aspect": "16:9", "length": 4,
})
task_id, since = accepted["taskId"], 0
# 3) wait loop; the daemon caps each call at 25s
while True:
    snap = post(f"{base}/api/media/tasks/{task_id}/wait",
                {"since": since, "timeoutMs": 25000})
    since = snap["nextSince"]
    if snap["status"] == "done":
        break
    if snap["status"] in ("failed", "interrupted"):
        raise RuntimeError(snap["error"])
# 4) download
name = snap["file"]["name"]  # percent-encode each path segment
get(f"{base}/api/projects/{pid}/raw/{name}", out_path="out.mp4")
```

### 5.2 优点

- 纯 JSON/HTTP，Python 标准库或 `requests` 即可，不需要 Node SDK。
- 本地 loopback 不需要 token；错误模型统一，wait 有进度增量，task 有持久化（虽然只保留 1 小时）。
- daemon 已经处理了模型别名、capability 校验、输入图数量限制、Vela 视频提交/轮询、错误映射、项目文件写入和 chat artifact 关联（`apps/daemon/src/media/index.ts:560-660`、`apps/daemon/src/media/vela.ts:405-790`）。
- 如果 trndsttr 已经在同一台机器上运行 OpenDesign，复用它的项目目录和 `/raw/` 下载可以省掉一套文件布局。

### 5.3 缺点/耦合

- 必须先有完整的 OpenDesign daemon：Node `~24`、pnpm 安装、`dist/cli.js` 构建、Express、better-sqlite3 原生模块、可写 `OD_DATA_DIR`、`app.sqlite`、项目记录；这不是一个轻量 HTTP shim。
- media generate 只允许 local same-origin；远程 Python 需要额外的 `OD_ALLOWED_ORIGINS`/反向代理配置，而且 token 是单租户共享的，不适合多用户服务。
- 单次 wait 最多 25 秒；对 5–15 分钟的视频任务，Python 必须自己写循环、超时和退避。task 终态 1 小时后被 GC，长队列要自己落盘。
- 没有 idempotency key；网络重试可能重复提交/重复计费。
- 模型目录有两层：静态 `/api/media/models` 可能列出账号实际不可用的 `vela/*` 模型；必须用 `cloud=true` 或 `/api/media/providers/vela/models`，否则会在提交后才失败。
- daemon 并不消除 AMR 依赖：它仍然需要外部 `vela` 二进制和 `~/.amr/config.json` 登录态；Vela 版本漂移会直接影响 daemon（本机 PATH 是 0.1.8，OpenDesign 开发/打包环境固定 0.1.13）。
- 任务执行器没有在这条路径上看到显式并发上限；并发提交多个生成会同时打 provider，调用方应自行限流（源码中未发现 media 路由级的并发闸门，`documented` 为“未发现”，不是“确定没有”）。

### 5.4 本次 Python 实测

- Python `3.14.8`，`urllib.request`：
  - `GET /api/media/models` → `200`，约 5 ms，返回 7 个顶层 key、26 个 provider（`empirically_tested`）。
  - `POST /api/media/tasks/does-not-exist/wait` `{"since":0,"timeoutMs":0}` → `404 {"error":"task not found"}`（`empirically_tested`）。
  - `POST /api/projects/<id>/media/generate` 非法 `surface` → `400` 结构化 `BAD_REQUEST`，未创建 task（`empirically_tested`）。
- 结论：Python 接入在协议层没有障碍；障碍在运行时依赖、授权模型、任务生命周期和部署形态。

## 6. direct AMR（`vela` CLI）对照

### 6.1 可直接执行的命令面

本机 `vela 0.1.8` 与仓库内 `0.1.13` 的 help 均支持以下命令（`environment_observed`）：

```bash
vela media models --json
vela image gen --model <id> --prompt <text> --output <path> --json
vela image edit --model <id> --prompt <text> --image <path> --output <path> --json
vela image get <task_id> --wait --output <path> --json
vela video gen --model <id> --prompt <text> --ratio 16:9 --duration 5 \
  --first-frame <path> --ref <path> --output <path> --json
vela video gen ... --no-wait --json
vela video get <task_id> --wait --output <path> --json
vela media asset get <asset_id> --output <path>   # 具体 flag 以 `vela media asset get --help` 为准
```

- `vela media models --json` 本机输出（账号范围）：
  ```json
  {"models":[{"model":"magi-2","kind":"video","capabilities":{"durations":{"default":4,"values":[4,5]},"max_input_images":5,"ratios":{"default":"16:9","values":["16:9","4:3","1:1","3:4","9:16","21:9"]},"resolutions":{"default":"1080p","values":["1080p"]}}}]}
  ```
  只有 1 个 video、0 个 image；与 daemon 的 cloud catalogue 完全一致（`environment_observed`）。
- 模型 id 前缀：daemon 的 catalogue 用 `vela/magi-2` 这类命名空间 id，真正传给 CLI 前会去掉 `vela/`（`wireModelForVela`，`apps/daemon/src/media/vela.ts:118-123`）。直接调 `vela` 时通常用 `magi-2`，不要照抄 `vela/` 前缀；以 `vela media models --json` 返回的 `model` 字段为准。
- 图片路径：`vela image gen/edit --json` 返回 asset 对象；daemon 解析 `asset_id`、`status`（必须 `ready`）、`kind`（必须 `image`）、`mime_type`（必须 `image/*`），并把 `--output` 的字节读回（`apps/daemon/src/media/vela.ts:484-520`）。
- 视频路径：`vela video gen --no-wait --json` 返回 `{task_id,status}`；随后 `vela video get <task_id> --output <path> --json` 返回 `{task_id,status}`，状态为 `succeeded/failed/cancelled/queued/running`，成功时输出文件已写入 `--output`（`apps/daemon/src/media/vela.ts:740-790`）。daemon 的轮询间隔默认 5 秒，总超时默认 15 分钟，可用 `OD_VELA_VIDEO_POLL_INTERVAL_MS`、`OD_VELA_VIDEO_TIMEOUT_MS` 覆盖（`apps/daemon/src/media/vela.ts:61-68,724-760`）。
- 登录/配置：`~/.amr/config.json`（可用 `AMR_HOME` 覆盖）；`vela whoami`/`vela auth` 可检查状态（`vela --help` 观测）。不要把配置文件内容写进日志。

### 6.2 daemon vs direct AMR

| 维度 | daemon HTTP | direct `vela` CLI |
| --- | --- | --- |
| 运行时 | Node 24 + Express + SQLite + 可写数据根 + 项目记录 | 单个原生 `vela` 二进制（仍需登录配置） |
| AMR 依赖 | 仍然通过 `vela` 子进程，版本由 daemon 解析 | 调用方自行固定版本（建议 0.1.13） |
| 任务模型 | `taskId` + wait（25s 上限）+ 1h TTL + SQLite | `video gen --no-wait` → `video get`；自己轮询，无 TTL |
| 文件落点 | daemon 项目目录，随后 `/raw/` 下载 | 直接 `--output` 到调用方指定路径 |
| 模型目录 | 静态 `/api/media/models` 与账号 cloud catalogue 两套 | `vela media models --json` 单一账号目录 |
| 错误语义 | `code/message/retryable/nextStep/subject` 归一化 | CLI 的 JSON/exit code + stderr，调用方自己分类 |
| 鉴权 | loopback 免 token；远程需共享 token + origin/Host 配置 | Vela 登录态；无 OpenDesign token |
| 额外能力 | 项目/会话/artifact 关联、进度增量、统一 wait | 最少依赖，最容易嵌入 Python |
| 许可证 | OpenDesign Apache-2.0 | Vela CLI `UNLICENSED` |
| 适用场景 | 已有 OpenDesign 环境、需要其项目工作区 | trndsttr 自己的媒体流水线 |

### 6.3 direct AMR 的代价

- 需要自己实现：模型能力校验（duration/ratio/resolution/max input images）、轮询/超时/取消、错误分类（content-safety、quota、network）、输出命名/扩展名修正、下载校验。daemon 的 `renderVelaImage/Video` 已经做了这些（`apps/daemon/src/media/vela.ts:405-790`）。
- 直接 CLI 仍然是 Vela 的私有二进制（`UNLICENSED`），不能随项目一起再分发；部署时必须由用户/运行环境自行安装并登录。若产品要求“开箱即用、可再分发”，direct AMR 也不满足，需要与服务方签许可或使用其正式 API（仓库未提供）。
- 直接 AMR HTTP client 在仓库中不存在，但官方服务方文档已提供正式 native media HTTP；lead 已按契约 key 实测成功。trndsttr 应使用该公开 API，而不是逆向 Vela 或引入其 UNLICENSED 二进制。

## 7. 许可证与再分发

### 7.1 OpenDesign 本身

- 根仓库 `package.json:8`：`"license": "Apache-2.0"`；`LICENSE:1` 是 Apache License 2.0，`LICENSE:189` 为 `Copyright 2026 Open Design contributors`（`documented`）。
- 根 `package.json:4` 与 `apps/daemon/package.json:4` 都是 `"private": true`，表示不作为 npm 包发布；这不妨碍 Apache-2.0 下的源码/二进制再分发，但分发者仍需满足 Apache-2.0 的 notice/修改声明等义务。
- 仓库没有独立的 `NOTICE` 文件（本次 `ls NOTICE*` 未发现）；Apache-2.0 第 4(d) 条只在存在 NOTICE 时要求保留。
- Docker 镜像 `ghcr.io/nexu-io/od` 在文档中是公开拉取入口（`deploy/README.md:30-49`）；OpenDesign 代码本身是 Apache-2.0，但镜像内第三方组件（尤其 Vela CLI）需另行复核。本次未验证镜像是否包含 Vela（`unavailable`）；即使包含，Vela 的许可证仍是 `UNLICENSED`。

### 7.2 Vela / AMR

- `@powerformer/vela-cli@0.1.13` 的包元数据：`"license": "UNLICENSED"`；`@powerformer/vela-cli-linux-x64@0.1.13` 同样为 `"license": "UNLICENSED"`（本机 `node_modules/.pnpm/.../package.json`，`environment_observed`）。
- 它不是 OpenDesign 的 Apache-2.0 代码；不能把 Vela 二进制打包进 trndsttr 的分发物，除非获得 Powerformer/AMR 的单独许可。`tools/dev/package.json:28` / `tools/pack/package.json:30` 只是开发和打包工具的可选依赖，不构成再分发授权。
- AMR/OpenDesign Cloud 服务的账号条款、生成内容的商用/再分发权利不在本仓库中（`unavailable`）；需要运营/法务向服务方确认（`operator_required`）。
- 间接依赖注意：daemon 依赖 `@ffmpeg-installer/ffmpeg@1.1.0`（元数据 `LGPL-2.1`）及其平台二进制包；如果分发包含该二进制的镜像，需按 FFmpeg 的实际构建许可证复核（`operator_required`）。本次没有把它当作已确认的再分发结论。

## 8. Verdict 明细

| 表面/方案 | Verdict | 说明 |
| --- | --- | --- |
| `POST /api/projects/:id/media/generate` | **optional** | 本地可用、shape 清晰；但需要项目记录、loopback same-origin、无幂等键。 |
| `POST /api/media/tasks/:id/wait` | **optional** | 适合作为长轮询；25 秒上限和 1 小时 TTL 要写进客户端。 |
| `GET /api/projects/:id/media/tasks` | **optional** | 适合恢复/列表；没有单 task GET。 |
| `GET /api/projects/:id/raw/<path>` | **adopt（若用 daemon）** | 稳定的字节下载入口；Web 端也用它。 |
| `GET /api/media/models`（静态） | **optional** | 可做 UI 目录；不能代表账号 entitlement。 |
| `GET /api/media/models?cloud=true` / `providers/vela/models` | **optional** | 账号目录的权威来源；比静态目录更该用于提交前校验。 |
| `GET /api/amr/models` | **reject（媒体用途）** | 聊天模型目录，不含媒体 surface/capability。 |
| `POST /api/amr/web-intent` / `GET /api/integrations/vela/status` | **optional** | 只做登录/控制台 preflight；不参与生成。 |
| `/api/artifacts/save` / `lint` | **reject（媒体用途）** | 只处理 HTML；媒体走项目文件。 |
| plugins 系列 | **optional / reject** | 不是 AMR 媒体层；除非 trndsttr 要复用 OpenDesign 的 skill/template 生态。 |
| daemon 作为主 substrate | **reject** | 运行时/授权/生命周期耦合过大；不提供 direct AMR 之外的独有能力。 |
| daemon 作为已有环境下的可选后端 | **optional** | 适合“机器上本来就有 OpenDesign”的场景。 |
| direct `vela` CLI | **optional** | 已安装/登录的环境可用；不是必选，不能再分发 UNLICENSED 二进制。 |
| direct native AMR HTTP | **adopt（按 Lead 补证修正）** | 官方文档 + live image/upload 证据；Python stdlib 即可，无需 daemon 或 Vela。 |
| OpenDesign 许可证 | **Apache-2.0** | 可再分发，需遵守 Apache-2.0 义务。 |
| Vela CLI 许可证 | **UNLICENSED** | 不可随产品再分发；必须用户自装/单独授权。 |

## 9. 待确认（operator_required）

1. AMR/OpenDesign Cloud 的正式服务条款是否允许 trndsttr 将生成结果用于目标平台发布/商用；仓库内没有该条款文本。
2. 当前 AMR 账号的媒体 entitlement：本机观测是 0 个 image、1 个 video（`magi-2`）；如果 trndsttr 需要 image 模型，需要确认账号/工作区是否被限制，而不是代码缺陷。
3. `vela` 版本策略：OpenDesign 开发/打包环境固定 0.1.13，本机 PATH 是 0.1.8；生产应显式 `VELA_BIN` 指向经过验证的版本，并锁定升级。
4. Vela CLI 的再分发许可仍未解决；但服务方已经提供正式 native media HTTP，因此 trndsttr 不需要“自带 Vela”，应避免该许可证风险。
5. Docker 镜像是否包含 Vela 二进制：本次未验证；如果计划分发镜像，需要单独审查镜像内容与许可证。

## 10. 复现命令（只读/最小）

```bash
# 版本与 daemon 状态（不启动服务）
node apps/daemon/dist/cli.js daemon status --json
curl -s http://127.0.0.1:7456/api/health
curl -s http://127.0.0.1:7456/api/version
curl -s http://127.0.0.1:7456/api/daemon/status | jq

# 模型目录（只读）
curl -s http://127.0.0.1:7456/api/media/models | jq '{providers:(.providers|length),image:(.image|length),video:(.video|length)}'
curl -s 'http://127.0.0.1:7456/api/media/models?cloud=true&projectId=<id>' | jq
curl -s http://127.0.0.1:7456/api/amr/models | jq '{source,refreshing,count:(.models|length)}'
vela media models --json | jq

# 最小错误路径（不会生成）
curl -sS -X POST -H 'content-type: application/json' \
  -d '{"since":0,"timeoutMs":0}' \
  http://127.0.0.1:7456/api/media/tasks/does-not-exist/wait
```

（`/api/projects/<id>/media/generate` 的非法 `surface` 测试见 §3.2；未发送任何合法生成请求。）

## 11. 一句话建议

如果 trndsttr 的 AMR 媒体阶段只需要“提交、轮询、拿文件”，**直接用 Python stdlib 调官方 native AMR media HTTP**（Lead 已实测）；把 Vela CLI 与 OpenDesign daemon 都当作 **optional interop**，仅在现有环境已安装、登录且确有项目工作区需求时启用。不要把任何一个作为必选依赖，也不要再分发 `UNLICENSED` 的 Vela 二进制。
