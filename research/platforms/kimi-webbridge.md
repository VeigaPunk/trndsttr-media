# Kimi Browser Extension 本地 HTTP CLI 侦察

访问日期：**2026-12-09**。范围：本机 daemon + Chrome/Edge 扩展；只走本地 HTTP，**无 MCP**、无平台私有端点。未安装、未升级、未提交表单、未上传。

## 1. 判定

**Trndsttr verdict：`optional`**。  
适配点：本机回环 HTTP、`curl` 直接调用、复用用户已登录的 Chrome/Edge 会话、无凭据提取、无 MCP。  
不设为 `adopt`：公开帮助页未给 `/command` 稳定协议；官方系统要求只列 macOS/Windows；UI 选择器、登录、CAPTCHA、平台审核都可能变化；本地 HTTP 200 不等于平台上传成功。

## 2. 调用契约

```bash
curl -sS -X POST http://127.0.0.1:10086/command \
  -H 'Content-Type: application/json' \
  -d '{"action":"navigate","args":{"url":"https://example.com","newTab":true,"group_title":"trndsttr 上传"},"session":"trndsttr-upload"}'
```

成功：`{"ok":true,"data":{...}}`；失败：`{"ok":false,"error":{"code","message"}}`。`session` 是顶层字段，不是 `args` 字段；一个任务一个 session、一个标签组。`GET /status` 返回运行状态。

| action | 关键 args | data / 语义 |
|---|---|---|
| `navigate` | `url`, `newTab`(bool), `group_title` | `success,url,tabId`；实测另有 `workId` |
| `snapshot` | 可选 `ref`；`format:"aria"`；`max_chars` 1–60000；`cursor` | 默认 `url,title,tree`；ARIA 为 `tree_text`；可分页 |
| `find` | `query` | `matches,totalMatches`；实测另有 `ref_policy:"stable-node"`、`workId` |
| `click` | `selector`（`@e` ref 或 CSS） | 合成 `el.click()`，返回 `success,tag,text`；需真实指针时用 `mouse_click` |
| `fill` | `selector`, `value` | 支持 `<input>`/`<textarea>`/`[contenteditable]`；`mode` 为 `value` 或 `contenteditable` |
| `upload` | `selector`, `files`(string[]) | 仅给文件输入设文件，返回 `success,fileCount`；**不提交表单** |
| `wait` | `text` / `text_gone` / `selector` / `frame`；`timeout_ms` | 默认 10000ms，范围 500–60000；多条件为 OR；返回 `ok,timedOut,waitedMs,observation,scope,note` |
| `network` | `cmd:start\|stop\|list\|detail`；`filter`；`requestId` | 按标签页抓包；`list` 返回 `count,requests[]`；`detail` 含 `requestHeaders,requestBody,body`；`stop` 后 body 释放 |

会话辅助：`find_tab` 按 host 找本 session 标签；`list_browser_tabs` 列全部窗口；`attach_tab` 借用用户标签（`borrowed:true`，`close_session` 不关）；`close_session` 只关本 session 打开的标签。

`status` 关键字段：`running,port,version,extension_connected,extension_id,extension_version,skills,tab_id_arg`，以及按需出现的 `version_mismatch,skill_mismatch,update_available`。

## 3. 本机观察（`environment_observed`）

二进制：`~/.kimi-webbridge/bin/kimi-webbridge`，不在 PATH；`status`：

```json
{"running":true,"port":10086,"extension_connected":true,"version":"v2.0.36","extension_version":"2.0.40","update_available":{"current":"v2.0.36","latest":"v2.0.41","command":"kimi-webbridge upgrade"},"tab_id_arg":true}
```

只读探测已执行：`navigate https://example.com` → `ok:true, tabId, workId`；`snapshot(format:"aria")` → `tree_text`；`find("Example Domain")` → `totalMatches:0`（当前页面内容已变，无该文本）；`wait(selector:"h1",timeout_ms:5000)` → `timedOut:true`，`observation.visibilityState:"hidden"`；`network start/list/stop` → `count:2`；`close_session` → `closed:1`。**未执行 `click`/`fill`/`upload`**，三者仅为 vendor skill `documented`。

## 4. 官方安装、版本与许可

官方支持：Chrome/Edge；系统要求写 **macOS 或 Windows**。安装方式：

- Chrome Web Store：`https://chromewebstore.google.com/detail/kimi/fldmhceldgbpfpkbgopacenieobmligc`
- Edge Add-ons：`https://microsoftedge.microsoft.com/addons/detail/kimi-webbridge/bnlffdbcfnanfbknnlaflhlhkocccckg`
- 手动：扩展管理页 → Developer mode → Load unpacked。
- 本地 Agent 安装命令（官方页面出现两套，未执行）：
  ```bash
  curl -fsSL https://kimi-web-img.kimi.ai/webbridge/install_skill.sh | bash -s -- -y
  curl -fsSL https://cdn.kimi.com/webbridge/install.sh | bash
  ```
  Windows 对应 `irm https://kimi-web-img.kimi.ai/webbridge/install.ps1 | iex` 等。

矛盾/限制：

1. **Linux 未列入官方系统要求**，但本机 Linux 实际 daemon 连通、扩展在线；这是 `environment_observed`，不是官方支持承诺。
2. 两套安装脚本域名/文件名不同，官方未解释差异，也未给校验和；按本机 RULES 不应直接管道执行未校验脚本。
3. 版本漂移：daemon `v2.0.36`、扩展 `2.0.40`、商店 `2.0.41`（Updated December 9, 2026）；`update_available` 指向 `v2.0.41`。`upgrade` 会重启 daemon，未运行。
4. **公开帮助页未文档化 `/command` 的 JSON schema**；精确字段来自随 daemon 分发的 `~/.agents/skills/kimi-webbridge/SKILL.md`（v2.0.36）与本机观察。升级可能改字段。
5. **开源许可证：`unavailable`**。未找到官方开源仓库或 LICENSE；Chrome 商店条目未给开源许可证。维护信号看商店版本；不能按开源项目审计。

## 5. 五目标交付映射

容器/视频/音频/时长/大小/比例/分辨率/封面/字幕/元数据由 `media render/verify/metadata` 负责；Kimi 只在平台官方 Web UI 已登录会话中补 **UI fallback**，不改变编码，不推断平台 API。

| 目标 | Kimi 可代操作的 UI 组件 | 编辑/渲染无法供给 |
|---|---|---|
| YouTube | 文件选择、标题/描述/标签、缩略图、字幕、播放列表、可见性/儿童受众控件 | 频道 OAuth、版权/许可、made-for-kids 法律判断、同意 |
| Vimeo | 上传、标题/描述、缩略图、文本轨、隐私/内容评级 | 账户/团队权限、版权、同意 |
| Pornhub | 官方上传表单已有字段（标题/标签/分类/缩略图等，以页面为准） | 模特/创作者验证、performer ID、同意证明、权利、审核 |
| TikTok | 上传、caption、封面、隐私、duet/stitch、披露 | 音乐/素材授权、品牌/AI 披露真实性、同意 |
| X | 媒体上传、正文、alt text、敏感媒体标记 | 版权、同意、账号保护/受众设置 |

**同意、受众声明、版权/音乐许可、performer/model 验证、品牌/AI 披露真实性、平台审核结果**均不是编辑能生成的组件；UI 只能代填已有控件，不能替代法律声明或账号授权。

## 6. 唯一能力、探针与风险

相对 FFmpeg/本地 shell 的唯一价值：能在用户真实登录的 Chrome/Edge 中操作 DOM、给 `<input type=file>` 设文件、用 accessibility refs 定位、按标签页抓网络；FFmpeg 只能处理字节流，不能完成认证 UI。

低成本只读探针（不上传）：

```bash
curl -s http://127.0.0.1:10086/status | jq -e '.running and .extension_connected'
curl -sS -X POST http://127.0.0.1:10086/command \
  -H 'Content-Type: application/json' \
  -d '{"action":"navigate","args":{"url":"https://example.com","newTab":true,"group_title":"probe"},"session":"probe"}' \
  | jq -e '.ok and (.data.tabId != null)'
```

预期断言：`ok:true`、`extension_connected:true`、`tabId` 非空；随后 `snapshot` 断言 `tree_text` 非空，再 `close_session`。上传探针禁止在本轮执行。

风险：UI fallback 依赖选择器/登录/CAPTCHA；iframe 内动作不支持（仅可读）；后台标签需 focus emulation；`network` 明细须在 `stop` 前取；无平台上传成功证明；无 Linux 官方支持承诺；无公开许可证与稳定协议。

## 来源

1. `https://www.kimi.com/en/help/kimi-browser-extension/kimi-browser-extension-introduction` — **Download and install**、**Step 1**（Chrome/Edge、手动安装）、**Step 2 → Option 2: Use with a Local Agent**；系统要求表（macOS/Windows）。
2. `https://chromewebstore.google.com/detail/kimi/fldmhceldgbpfpkbgopacenieobmligc` — **Details**：Version `2.0.41`，Updated `December 9, 2026`；官方分发与维护信号。
