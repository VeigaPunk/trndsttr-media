LosslessCut — TOOL 评估（trndsttr / 只读 leaf scout，2026-12-09）

结论：reject。理由：LosslessCut 的全部自动化面都是"驱动一个正在运行的 Electron GUI"，没有 headless 直切路径；官方文档自己写明它不是批处理工具。对我们的 CLI-first、无显示、可枚举失败模式的契约，采用它等于把本地 ffmpeg 调用替换成"起 GUI + 轮询键盘动作"，这是被迫适配，不是收益。若将来单独需要桌面交互式粗剪台，可降级为 optional；对当前 wave 为 reject。

一、精确调用、版本与产物（documented；本机 unavailable）
- 本机状态：`command -v losslesscut` 无输出 → 未安装（unavailable 指本机无二进制，不是"不能工作"）。
- 当前版 3.70.3：`https://github.com/mifi/lossless-cut/releases.atom` 首条 `<title>3.70.3</title>`，feed `<updated>2026-12-07T05:37:31Z`；浅克隆 HEAD `717376cfb3ba172e87a687ee8a29b2f3bd5cca4c`（2026-12-10），`package.json` `"version": "3.70.3"`。
- 唯一的"命令行"形态（无 `-i/-ss/-to/-o` 这类直切参数）：
  `LosslessCut --http-api 8080 --settings-json '{exportConfirmEnabled:false}'`
  `curl -X POST http://localhost:8080/api/action/openFiles --json '["/abs/in.mp4"]'`
  `curl -X POST http://localhost:8080/api/action/export`
  `curl -s -X POST http://localhost:8080/api/await-event/export-complete | jq -r '.paths[0]'`
  产物路径只能从 `export-complete` 的 `{"paths":[...]}` 读回；切点来自旁挂项目文件 `video-proj.llc`（同名媒体旁，`{version:2, mediaFileName, cutSegments:[{start,end,name}]}`），不是命令行参数。
- 另两个入口：`LosslessCut file1.mp4 file2.mkv`（把文件丢给已运行实例）与 `--keyboard-action export`（文档明说立即返回、需自行 sleep）。

二、相对 FFmpeg 的独有生态位：无
1. Smart cut（唯一有价值的算法）官方定位为实验特性：`docs/features` "Smart cut (experimental), to allow cutting between keyframes. It doesn’t work for all files."。实现全在渲染进程 `src/renderer/src/hooks/useFfmpegOperations.ts:620-735`：ffprobe 取源 codec/bitrate/timebase/has_b_frames → 对关键帧前半段按源参数编码 → 与无损后半段 concat → transferTimestamps。这只是 ffprobe+ffmpeg 参数编排，用 shell 约 30 行可复现，不构成 FFmpeg 缺口。
2. HTTP API 只是把 renderer 的 keyboard action 暴露成 `POST /api/action/:action`（`src/main/httpServer.ts`，express 5，仅 `/`、`/action/:action`、`/await-event/:eventName` 三条），不新增媒体能力。
3. `.llc`/EDL/CSV 交换是纯文本，bash 可直接读写；不是不可替代格式。
4. 反向官方证据（决定性）：`docs/batch`「Batch processing」首段原文 "LosslessCut was not designed to be a fully auomated batch processing toolkit and generally cannot not do these things"（原文拼写如此）。

三、许可与维护（documented）
- `package.json` `"license": "GPL-2.0-only"`，LICENSE 为 GPLv2 全文；`devDependencies.electron: ^45.0.0`。作为独立进程调用不传染，但任何嵌入/打包我们的仓库会把许可拉到 GPLv2。
- 自带 FFmpeg：`script/downloadFfmpeg.ts` `windowsLinuxRelease = '9.0-2'`（`mifi/ffmpeg-builds`，镜像 BtbN）→ Linux 包内为 `ffmpeg-n9.0-latest-linux64-gpl-shared-9.0`，与宿主 n9.0.2 同代，无编解码优势。
- 维护活跃：3.70.3 / 3.70.2 / 3.70.1 连续发布，仓库 12 月仍有 dependabot 合并。

四、trndsttr 硬测：强制我们适配
- 显示依赖：`src/main/index.ts` 里 HTTP server 起来后仍走 `createWindow()`；全仓库 `headless` 0 命中；cut 逻辑在 renderer，无法脱离 Electron 单独执行。
- 实验接口：docs/api 明写 "the HTTP API is experimental and may change at any time"；无认证、仅 127.0.0.1、带 `Origin` 头一律 403（防 DNS rebinding），命令行必须绕过浏览器语义。
- 时序靠猜：`--keyboard-action` "will return immediately"，官方 batch 示例直接 `sleep 5`；`export` 默认弹导出选项对话框，必须 `--settings-json '{exportConfirmEnabled:false}'` 才直接导出；"Actions that open a dialog cannot be scripted"。
- 对应姿态红旗 #1（客户端绕行缺失能力式集成）与 #4（本地读写路径被 GUI/网络栈包裹）→ reject。

五、低成本探针（本 lane 仅允许 `command -v`，以下未运行，仅 grammar）
```
cd /fast/scratch/trndsttr-media/probes
ffmpeg -f lavfi -i testsrc2=s=320x240:r=25:d=6 -f lavfi -i sine=f=440:d=6 \
  -c:v libx264 -g 25 -c:a aac -shortest tiny.mp4
xvfb-run -a ./LosslessCut-linux-x86_64.AppImage --http-api 8080 \
  --settings-json '{exportConfirmEnabled:false}' &
curl -sS -X POST http://127.0.0.1:8080/api/action/openFiles --json '["/fast/scratch/trndsttr-media/probes/tiny.mp4"]'
curl -sS -X POST http://127.0.0.1:8080/api/await-event/export-complete
```
期望断言：① 返回 `{"paths":["..."]}` 且输出时长 ≤6s；② 去掉 `xvfb-run` 后 Electron 无法建窗、API 端口不监听 → 证明 GUI 绑定；③ 省略 `exportConfirmEnabled:false` 时只弹对话框、无文件产出（可作可控负断言）。探针自行下载 AppImage 属安装行为，本 lane 不执行。

六、主源（本 session 实抓，200 OK）
1. https://losslesscut.app/docs/cli — 段 "Command line interface (CLI)" / "Controlling a running instance (experimental)" / "Actions that open a dialog cannot be scripted"；给出 `.llc` 结构与 `--settings-json` 语义。
2. https://losslesscut.app/docs/batch — 段 "Batch processing" 首段，明确拒绝批处理用途。
（补充：https://losslesscut.app/docs/api 段 "Security" 与 "Action endpoint: POST /api/action/:action"。）

七、缺口与矛盾
- 源码接受 `--lossy-mode`（`src/main/index.ts:275,282`，zod 仅允许 libx264/libx265/libsvtav1），但 `docs/cli` 全文 "lossy" 0 次 → 未文档化的接口，且它只设编码器、本身不触发导出。
- `--keyboard-action` 文档说用于控制运行实例；源码 `index.ts:402` 在主实例启动路径上对它打印警告并忽略，两处语义不一致。
- 无 `--start/--end/--out`；无 headless；无 systemd/服务化路径。AppImage 是否需 FUSE、Wayland 下的窗口行为未测。
- 结论边界：以上均为文档+源码证据；未在宿主执行任何 LosslessCut 命令，故不声称经验验证。
