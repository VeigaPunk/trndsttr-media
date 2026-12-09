# Vimeo 原生上传通道调研：vimeo.js / PyVimeo / REST+tus

访问日期：**2026-12-09**。证据标签：`documented`＝官方文档或官方仓库源码；`environment_observed`＝本机实际读取 npm/PyPI/包状态；`empirically_tested` 仅指真实执行并断言；`unavailable`＝官方能力缺失或本环境不可用。未使用 MCP、未安装 SDK、未读取凭据、未执行上传或表单提交。

## 1. 结论

| 通道 | 判定 | 理由 |
|---|---|---|
| Vimeo REST + tus | **adopt** | 官方原生、字段完整、可持久化 `upload_link`/offset 实现跨进程续传 |
| vimeo.js `3.0.3` | **optional** | 官方 Node 库，封装 tus；无 CLI、无持久化续传、无 chunk 配置 |
| PyVimeo `1.1.2` | **optional** | 官方 Python 库，封装 tus；默认 200 MB 分块；无持久化续传 |
| 官方 CLI | **unavailable** | 官方 Libraries 页只列服务端库；npm 包无 `bin`，PyVimeo 无 console_scripts |
| 社区 `vimeo-cli@0.0.11` | **reject** | 2016 年 zenahirsch 个人包，非官方，不能作为原生通道 |
| Vimeo MCP Server | **reject** | 项目明确禁止 MCP；本次未评估、未使用 |

相对 FFmpeg 的独特能力：Vimeo 提供托管播放、服务端转码、隐私/嵌入控制、CC 许可与 `pull` 拉取；FFmpeg 只能生成本地文件。若只需本地转码，没有采用 Vimeo 的理由；作为五平台之一的上传目标，原生路径是 REST+tus。

## 2. 精确原生调用

以下使用父任务提供的样本 `.../HM5EiroYW1MYwYj9.mp4`（1920×1080、H.264 High、yuv420p、30 fps、AAC-LC 48 kHz、141.568 s、123,967,673 B，`environment_observed`）。

```sh
VIDEO=HM5EiroYW1MYwYj9.mp4
SIZE=$(stat -c%s "$VIDEO")

# 1) 创建视频占位；响应 HTTP 200，含 uri 与 upload.upload_link
jq -n --argjson size "$SIZE" \
  '{upload:{approach:"tus",size:$size},name:"标题",privacy:{view:"unlisted"}}' > meta.json
curl -sS -X POST https://api.vimeo.com/me/videos \
  -H "Authorization: bearer $VIMEO_TOKEN" \
  -H "Content-Type: application/json" \
  -H 'Accept: application/vnd.vimeo.*+json;version=3.4' \
  -d @meta.json -o create.json

LINK=$(jq -r .upload.upload_link create.json)

# 2) 初次 PATCH；从 byte 0 开始
curl -sS -X PATCH "$LINK" \
  -H 'Tus-Resumable: 1.0.0' \
  -H 'Upload-Offset: 0' \
  -H 'Content-Type: application/offset+octet-stream' \
  --data-binary @"$VIDEO" -D patch.headers -o /dev/null

# 3) 续传/校验：HEAD 返回 Upload-Length 与 Upload-Offset
curl -sS -I -X HEAD "$LINK" \
  -H 'Tus-Resumable: 1.0.0' \
  -H 'Accept: application/vnd.vimeo.*+json;version=3.4'

# 4) 处理状态（transcode.status: complete|error|in_progress）
curl -sS "https://api.vimeo.com$(jq -r .uri create.json)?fields=uri,status,transcode.status" \
  -H "Authorization: bearer $VIMEO_TOKEN"

# 5) 删除（需要 delete scope）
curl -sS -X DELETE "https://api.vimeo.com$(jq -r .uri create.json)" \
  -H "Authorization: bearer $VIMEO_TOKEN"
```

续传：若 PATCH 返回的 `Upload-Offset` 小于文件大小，用 HEAD 取 offset，再发送剩余字节：

```sh
tail -c +$((OFFSET+1)) "$VIDEO" | curl -sS -X PATCH "$LINK" \
  -H 'Tus-Resumable: 1.0.0' -H "Upload-Offset: $OFFSET" \
  -H 'Content-Type: application/offset+octet-stream' --data-binary @- -D patch2.headers
```

关键字段：`upload.approach`（`tus|post|pull`）、`upload.size`（tus 必填）、`upload.upload_link`、`uri`、`privacy.view`、`privacy.embed`、`privacy.download`、`password`、`license`、`content_rating`、`transcode.status`。PATCH 用 `Upload-Offset` 错误会返回 HTTP 409；官方建议分块 128–512 MB（`documented`）。

## 3. SDK 实现与配置

| 项目 | vimeo.js `3.0.3` | PyVimeo `1.1.2` |
|---|---|---|
| 构造 | `new Vimeo(clientId, clientSecret, accessToken)` | `vimeo.VimeoClient(token=...)` |
| 上传 | `upload(filePath, params)`；无回调时返回 Promise | `upload(filename, data={...})`；返回 URI |
| 强制 tus | 强制 `upload.approach="tus"`、`upload.size`；`POST /me/videos?fields=uri,name,upload` | 同上；`POST /me/videos?fields=uri,upload` |
| 分块 | 源码未暴露 `chunkSize`；使用 tus-js-client 默认值（1.8.0 为 `Infinity`），无法配置官方建议的 128–512 MB | `data.chunk_size`，默认 200 MB；最多 1024 块 |
| 重试/续传 | `retryDelays: [0,1000,3000,5000]`；同进程内可 HEAD 续传；不返回/持久化 upload URL 或 offset | `tuspy retries=3`；同进程内重试；不返回/持久化续传状态 |
| replace | `replace(file, videoUri, params)` → `/videos/{uri}/versions` | `replace(video_uri, filename, data)` → 同端点 |
| post/pull | 未封装；需直接 REST | 未封装；需直接 REST |
| CLI | `package.json` 无 `bin` | sdist 无 console_scripts |

SDK 调用语法（未执行）：

```sh
node -e 'const {Vimeo}=require("@vimeo/vimeo"); const c=new Vimeo(process.env.VIMEO_CLIENT_ID,process.env.VIMEO_CLIENT_SECRET,process.env.VIMEO_TOKEN); c.upload(process.argv[1],{name:"T",privacy:{view:"unlisted"}}).then(console.log,e=>{console.error(e);process.exit(1)})' "$VIDEO"

VIMEO_TOKEN=... python -c "import os,vimeo; print(vimeo.VimeoClient(token=os.environ['VIMEO_TOKEN']).upload('$VIDEO', data={'name':'T','privacy':{'view':'unlisted'}}))"
```

两者都只支持本地路径（vimeo.js 对非字符串直接报错；PyVimeo 实际 `io.open(filename)`）。SDK 的 tus 在协议层可续传，但**不提供跨进程持久化续传 API**；需要持久化续传时用 REST 保存 `upload_link` 和 `Upload-Offset`，不修改 SDK。

## 4. Vimeo 在五平台交付物中的分片

| 交付组件 | Vimeo 原生方式 | 编辑/编码能否提供 |
|---|---|---|
| 容器/视频 | MP4、H.264 High、yuv420p；官方推荐 H.264 High，接受多数主流编码 | 源文件已满足；无需重编码 |
| 音频 | AAC-LC、48 kHz | 源文件已满足；无需重编码 |
| 时长/大小 | ≤24 h、≤300 GB；套餐配额另限 | 源文件决定；不靠编辑绕过 |
| 分辨率/画幅 | 1080p 原生；无强制裁切要求 | 不需要为 Vimeo 专门裁切 |
| 标题/描述 | `name`、`description` | 可填 |
| 隐私/嵌入 | `privacy.view`、`privacy.embed`、`privacy.download`、`password` | 可填；部分值 Free 套餐不可用 |
| CC 许可/内容分级 | `license`（CC 枚举）、`content_rating`（值来自 `/contentratings`） | 可填声明；不是权利证明 |
| 封面/字幕 | 独立原生工作流，可选，不属于 tus 必需 | 可提供素材，但不能替代平台审核 |
| 同意/账号授权 | OAuth token；应用 Upload Access 审批 | **不能**由编辑提供 |
| 受众声明 | 未在视频创建/编辑 schema 发现 COPPA 式受众字段；`privacy` 只是访问控制，`content_rating` 只是内容描述 | **不能**由编辑提供 |
| 权利/合规 | Vimeo Terms、Content Guidelines；`license` 仅为 CC 声明 | **不能**由编辑提供 |
| 审核/配额 | 应用审批、套餐上传额度、平台内容审核 | **不能**由编辑提供 |

原生 API 已足够，不需要 WebBridge/agent-browser/ADB 兜底。若缺 token、应用 Upload Access 或账号授权，属于 operator 边界；官方 UI 入口 `https://vimeo.com/upload` 只能人工兜底，成功以平台播放/状态为准，不以表单提交为准。

## 5. 矛盾、限制与未测

- **官方 CLI 不存在**：官方 Libraries 页“Official libraries → Server libraries”只有 PHP、Python、Node、Laravel；`@vimeo/vimeo` 无 `bin`，PyVimeo 无 console_scripts（`documented` + `environment_observed`）。
- **文档措辞与清单不一致**：上传指南称官方库覆盖“PHP、Python、Node.js 和十几种语言”，但官方清单只有四个服务端库；其余多为社区库或 OpenAPI 伪生成（`documented`）。
- **版本维护**：vimeo.js npm 最新 `3.0.3` 发布于 2024-05-21；PyVimeo PyPI 最新 `1.1.2` 发布于 2024-05-13；截至访问日均无更新 release（`environment_observed`）。vimeo.js 仓库仍有 2026-06 commit，但未发布新 npm 版本；不要以 commit 代替 release。
- **版本漂移**：PyVimeo GitHub 主分支 `setup.py` 写 `1.1.0`，PyPI sdist 为 `1.1.2`；PyPI `license` 元数据为 `null`，但包内 LICENSE 与 classifier 为 Apache-2.0（`documented` + `environment_observed`）。
- **vimeo.js 源码细节**：`lib/vimeo.js` 的 User-Agent 仍为 `Vimeo.js/2.1.1`；依赖 `tus-js-client ^1.5.1` 未锁定；1.5.1 对非有限 `chunkSize` 的 stream 会抛错，1.8.0 对 `fs.ReadStream` 走 FileSource。实际解析版本需锁定并实测（`documented（源码）`，未运行）。
- **PyVimeo 自定义分块风险**：`data.chunk_size` 被读取但未从 POST body 移除，可能作为未知参数发送并触发 2204；默认 200 MB 路径不发送该键（`documented（源码）`，未实测）。
- **配额/速率**：全局最大 300 GB、24 h；Free 500 MB/周、5 GB 总量、10 上传/日；Starter 5 GB/周、250 GB/年；Standard 20 GB/周、1 TB/年；Advanced 7 TB 总量。`POST /me/videos` 另限 200/小时 + 1,000/天（错误码 10050/10052）。API 速率 Free 25/min、Starter 125、Standard 250、Advanced 750、Studio 1500、Enterprise 2500；字段过滤可翻倍。Free 的部分隐私值不可用（`documented`）。
- **样本质量提醒**：样本约 7.0 Mb/s，低于 Vimeo 对 1080p 推荐的 10–20 Mb/s；这是质量建议，不是上传门槛，不应仅因此重编码。样本 8-bit，而官方“最佳实践”推荐 10-bit；同样非硬性阻断（`documented`）。
- **未测**：未执行任何上传、PATCH、DELETE 或表单提交；未安装 SDK；`empirically_tested` 为空。`upload_link` 的过期时间、跨进程续传的有效窗口未在文档中找到明确值，标为未知。

## 6. 主源

- https://developer.vimeo.com/api/upload/videos —— “Understanding upload approaches”“Using the resumable approach”步骤 1–3（POST/PATCH/HEAD、offset、409、128–512 MB），“Setting video metadata”Table 5，“Handling errors”Table 8（配额）。
- https://developer.vimeo.com/api/authentication —— “Understanding the authentication process”Table 1（`upload`、`edit`、`delete`、`private`；创建视频用 `upload`，`create` 不用于视频）。
- https://developer.vimeo.com/api/libraries —— “Official libraries → Server libraries”（无 CLI）。
- https://developer.vimeo.com/guidelines/rate-limiting —— Table 1 与“Uploads”段（`POST /me/videos` 200/小时 + 1,000/天）。
- https://github.com/vimeo/vimeo.js —— 源码 `lib/vimeo.js`、`package.json`、release `3.0.3`；Apache-2.0。
- https://github.com/vimeo/vimeo.py 与 https://pypi.org/project/PyVimeo/1.1.2/ —— 源码 `vimeo/upload.py`；Apache-2.0。

## 7. 低成本探针（未执行）

```sh
ffmpeg -v error -f lavfi -i testsrc2=size=320x180:rate=30 \
  -f lavfi -i sine=frequency=440:sample_rate=48000 -t 2 \
  -c:v libx264 -profile:v high -pix_fmt yuv420p -c:a aac -b:a 128k \
  /fast/scratch/trndsttr-media/probe.mp4
ffprobe -v error -show_entries stream=codec_name,profile,width,height,pix_fmt,sample_rate \
  -show_entries format=duration,size -of json /fast/scratch/trndsttr-media/probe.mp4
```

断言：输出 `h264/High/yuv420p` 与 `aac/48000`，时长 2 s，size > 0；仅验证本地 fixture 语法，不证明 Vimeo 接收。真实上传探针需 token 并会创建占位，按本次约束未执行；预期断言应为 `POST` 200 且 `upload.approach=tus`、`upload.upload_link` 非空，PATCH 后 `Upload-Offset == size`，最终 `transcode.status=complete` 且平台可播放。
