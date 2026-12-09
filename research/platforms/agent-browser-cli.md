# agent-browser CLI（vercel-labs/agent-browser）只读研究 · 2026-12-09

**裁决：`optional`（T3 浏览器回退）。** 它把真实浏览器、文件输入与页面回读做成单命令 CLI，适合官方 API 与 Kimi WebBridge 都不可用的 UI-only 路径；但页面选择器不是契约，不能据此承诺平台上传成功。未用 MCP、未委派、未改配置、未安装、未提交表单或上传。

## 版本与许可

- 本机 `agent-browser 0.38.2`（`environment_observed`）；npm 最新 `0.45.0`（同日 `npm view`）。**文档站按 0.45.0 描述，本机旧版可能缺旗标。**
- Apache-2.0；源码 https://github.com/vercel-labs/agent-browser；npm https://www.npmjs.com/package/agent-browser。仓库 `pushed_at=2026-12-09T17:37:02Z`、`stargazers_count=55964`（GitHub API，`environment_observed`），维护活跃。

## 语义（未注明者 `documented`）

| 命令 | 关键语义 |
|---|---|
| `open [url]` | 无 URL 停 `about:blank`；有 URL 无协议自动补 `https://`；别名 `goto`/`navigate`。`--session` 每会话独立 daemon+浏览器；默认匿名 session 全机共享，必须命名。 |
| `session` | `session id --scope worktree --prefix <p>` 生成稳定 ID；`AGENT_BROWSER_SESSION` 指定；闲置 1h 自动关（`--idle-timeout`/`AGENT_BROWSER_IDLE_TIMEOUT_MS`，0 禁用）；`close`/`close --all` 收尾。 |
| `snapshot` | 可访问性树 + `@eN` refs；`-i` 仅交互元素，`-c` 压缩，`-d N` 限深，`-s <sel>` 限范围，`--delta` 增量。JSON：`{"success":true,"data":{"snapshot":"...","refs":{"e1":{"role":"heading","name":"Title"},...}}}`。 |
| ref 生命周期 | 同 DOM 节点/同 document 可复用；导航或文档替换失效，错误 `Ref @eN is from a document that is no longer loaded`；交互/导航后重快照。 |
| `get` | `text/html/value/attr <name>/title/url/count/box/styles/cdp-url`；`get attr` 缺失纯文本空行、`--json` 为 `null`；`get cdp-url` 不启动浏览器。 |
| `click` | CSS/XPath/`@ref`；被遮挡/隐藏/禁用/视口外**失败而非假成功**，遮挡报 `covered by <div#consent-banner>`；`--new-tab` 仅 href 链接且**绕过上述检查**，普通按钮勿用；`--human` 曲线移动，弹窗打断返回 `dialogOpened:true`。 |
| `upload` | `sel` 必须是 `<input type=file>`；支持多文件、`webkitdirectory` 目录；相对路径按 cwd、`~` 展开。错误：`file_not_found`、`not_file_input`（源码 `... matched <found>, not an <input type=file>`）。远程 provider/`--cdp` 在浏览器主机解析路径，本地缺失只告警。 |
| `wait` | `wait <sel>`、`wait <ms>`、`--url <glob>`、`--load load|domcontentloaded|networkidle`、`--fn <js>`、`--text <子串>`、`--download [path]`；选择器可加 `--state visible|hidden|attached|detached`（仅选择器模式，0.45 文档；本机 help 未列）。默认 25s，到期报错。`networkidle` 遇 SSE/WebSocket 可能一直不静默；固定 `wait 2000` 仅调试。 |
| `screenshot` | 不传 path 存临时目录并生成文件名；`--full` 全页；`--if-changed` 未变则省略 path；`--threshold 0-1` 隐含 `--if-changed`；`--annotate` 的 `[N]` 对应 `@eN`；JSON 含 `changed`、`revision`、`pixelChangeRatio`。 |

## 直接序列（UI 回退，非实测）

```bash
export AGENT_BROWSER_SESSION="$(agent-browser session id --scope worktree --prefix trndsttr)"
export AGENT_BROWSER_DEFAULT_TIMEOUT=25000
agent-browser open "https://studio.youtube.com"
agent-browser snapshot -i --json        # @e12/@e20 仅为占位，必须来自本次快照
agent-browser get url
agent-browser upload @e12 "/path/video.mp4"
agent-browser wait --text "Upload complete" --timeout 20000
agent-browser click @e20
agent-browser wait --url "**/video/**/edit" --timeout 20000
agent-browser screenshot --if-changed ./evidence/yt.png
agent-browser close
```

`upload` 直接对 file input 设文件，绕过原生文件选择器；不要用 `click` 点隐藏的 file input（会因不可见失败）。成功条件必须是页面可回读的 URL/文本/元素，不是退出 0。

## 防无限重试

- 默认 25s：`AGENT_BROWSER_DEFAULT_TIMEOUT=25000`；点击/填写/等待等标准操作默认 25s。
- CLI 至少等 daemon 30s；daemon 先报超时。`wait` 会把 CLI 读超时扩到自己的预算；**其它命令仍守 30s 下限**，故 >30000 对非 wait 可能“动作比 CLI 读超时更久”；配置页写 “Keep below 30000 to avoid IPC timeouts”，调试页却给 `45000` 示例——矛盾点，按“仅 wait 可超 30s”处理。
- 只读命令（`snapshot`、`url`、`get text`）丢响应自动重试；**改页面/启动浏览器的命令不重发**，失败码 `outcome_unknown`，必须先回读判断是否已执行。
- `page_wedged`：脚本卡死；启动的浏览器下次也超时后用空白 tab 替换；`--cdp`/`--auto-connect` 不动用户 tab。`Target closed`/`Target crashed` 立即失败。

```bash
export AGENT_BROWSER_DEFAULT_TIMEOUT=25000
deadline=$((SECONDS+90))
for i in 1 2 3; do
  agent-browser wait --url "**/upload/complete**" --timeout 20000 && break
  agent-browser get url; agent-browser snapshot -i --json
  (( SECONDS >= deadline )) && exit 1
done
```

变更动作若失败：先 `get url` + `snapshot` 回读；`outcome_unknown` 时不要盲目重发 `click`/`upload`。外层可加 `timeout 45s agent-browser ...` 进程护栏，触发即视为结果未知。

## 五目标映射

| 目标 | agent-browser 位置（官方入口，未逐页实测） | 编辑/CLI 不能供给 |
|---|---|---|
| YouTube | Studio UI 回退：https://studio.youtube.com | made-for-kids 受众、可见性、monetization、权利/同意 |
| Vimeo | 上传 UI 回退：https://vimeo.com/upload | 隐私/密码、受众、权利 |
| Pornhub | 仅上传机制文档；不探测、不上传 | 年龄/同意/表演者权利、可见性；未测试 |
| TikTok | Web 上传回退：https://www.tiktok.com/upload | 受众、音乐/内容权利、CAPTCHA/人审 |
| X | Compose 媒体回退：https://x.com/compose/post | 受众/敏感媒体、权利、同意 |

共同不能由编辑或 CLI 生成：**同意、受众声明（含 made-for-kids）、权利/所有权、年龄验证、CAPTCHA/人类登录、账号身份、隐私选择、条款接受**。浏览器只能代点，不能替代声明。Pornhub 依 tower 合同仅文档级，不做页面探测/上传。agent-browser 无本地服务 tier；平台侧配额/ToS 未知。

## 相对 FFmpeg 的能力

FFmpeg 能转码/封装/测量/截图，但不能登录、驱动平台 UI、回读“上传完成”。agent-browser 的独特项：CDP 控制面 + 可访问性树 refs + 原生 file input 上传 + 会话隔离 + 有限超时/失败码；相对 Playwright 的差异是单命令 CLI、无 Playwright 依赖、随 CLI 版本匹配的 skill。它不是平台 API，不能替代官方 API；相对 Kimi WebBridge 的关键限制是默认启 Chrome for Testing，**不自动 attach 用户日常 Chrome**；复用登录态需 `--cdp`/`--auto-connect` 或 restore/auth（文档有，本机未验证）。故为 `optional`，放在官方 API → WebBridge → agent-browser → Andypip 第三层。

## 来源与矛盾（访问 2026-12-09）

主源：

1. https://agent-browser.dev/commands#wait — Wait 段的 `--timeout`/`AGENT_BROWSER_DEFAULT_TIMEOUT` 预算与到期错误；同页 click/get 语义。
2. https://agent-browser.dev/debugging#timeouts — 25s 默认、30s CLI 下限、只读自动重试、`outcome_unknown`、`page_wedged`。

补充锚点：https://agent-browser.dev/snapshots#ref-lifecycle（ref 规则/JSON 示例）、https://agent-browser.dev/files#upload-files（上传错误/远程路径）、https://agent-browser.dev/configuration#environment-variables（25000 默认、“below 30000”）。

矛盾/缺口：

- 本机 0.38.2 vs npm 0.45.0；本地 `wait --help` 未列 `--state`，0.45 源码有；锁版本并重跑 help。
- >30000 超时：配置页与调试页示例冲突，仅 wait 可安全扩展。
- `click --new-tab` 绕过遮挡/可见性检查。
- 默认 session 共享持久；不命名会劫持别的 agent 页面。
- ref 可复用但导航/文档替换即失效；`networkidle` 对 SSE/WebSocket 不可靠。
- 远程浏览器上传路径在远端解析；本地缺失只告警。
- 默认 Chrome for Testing 不自动 attach 用户 Chrome。
- 未测试：真实平台 UI 选择器、CAPTCHA/人审、上传成功页面、平台 ToS/配额、0.38.2 与 0.45.0 差异。`documented` 仅文档；`environment_observed` 仅版本/help/API 元数据；`empirically_tested` 为空；`unavailable` 为真实上传与逐平台 UI 证据。

## 低成本探针（未执行，仅允许时）

```bash
mkdir -p /fast/scratch/trndsttr-media/probe
printf '<input type=file id=f><div id=ready>ready</div>' > /fast/scratch/trndsttr-media/probe/t.html
truncate -s 16 /fast/scratch/trndsttr-media/probe/t.bin
agent-browser --session abprobe open "file:///fast/scratch/trndsttr-media/probe/t.html"
agent-browser --session abprobe snapshot -i --json
agent-browser --session abprobe upload "#f" /fast/scratch/trndsttr-media/probe/t.bin
agent-browser --session abprobe eval "document.querySelector('#f').files.length"
agent-browser --session abprobe wait "#ready" --timeout 5000
agent-browser --session abprobe screenshot --if-changed /fast/scratch/trndsttr-media/probe/s.png
agent-browser --session abprobe close
```

预期：snapshot JSON 的 `data.refs` 含 file input；upload 退出 0；eval 输出 `1`；wait 退出 0；首次 screenshot 输出路径。该探针不联网、不上传平台。
