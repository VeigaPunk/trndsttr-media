# 结论：就绪判定

**桌面浏览器（带登录态）与 Android 设备两条链路的本机依赖均已齐备，可以进入实现阶段**；但所有“上传/发帖”能力仍停留在**文档级**，本轮未做任何动作验证，不得据此声称可发帖。`Andypip` **不存在可核实的官方工具**，判定 `unavailable`。

| 判定 | 对象 | 依据 |
|---|---|---|
| 🟢 就绪 | WebBridge 守护进程 + 扩展 | `GET /status` 返回 200，`extension_connected:true`，10086 监听中 |
| 🟢 就绪 | adb + 模拟器 + scrcpy + Android CLI | adb 37.0.0p1，`emulator-5590` 在线，scrcpy 5.0.1，android CLI 1.1 均可用 |
| 🟡 条件就绪 | agent-browser | 0.38.2 已装，但落后 npm 最新 0.45.0；未见 Chrome for Testing 二进制，需 `--executable-path`/`--cdp` 兜底 |
| 🟡 文档级未实测 | 移动 Chrome CDP 桥接 | 官方路径 `adb forward tcp:9222 localabstract:chrome_devtools_remote` 成立，但本轮只读约束下未执行 |
| 🔴 不可用 | Andypip | PyPI/npm 404，GitHub 仅个人账号，无任何 ADB 工具证据 |
| ⚪ 禁止声称 | 任何 upload/post | 未调用发布接口、未提交表单、未做登录 |

# 接口清单

| 接口 | 本机状态 | 能力 | URL | tier |
|---|---|---|---|---|
| **Kimi 浏览器扩展本地 HTTP 守护**（原 WebBridge） | 运行中：`127.0.0.1:10086`，守护 `v2.0.36`，扩展 `2.0.40` 已连接；`GET /status`=200，`GET /`=404，`GET /health`=404；`ss` 确认 `kimi-webbridge` pid 485420 监听 | `POST /command`（顶层 `session` + `action`/`args`）驱动用户真实 Chrome/Edge：`navigate`/`snapshot`/`click`/`fill`/`screenshot`/`save_as_pdf`/`network`/`upload`/`evaluate`/`cdp`；`/status` 为健康/版本面 | `skill://kimi-webbridge`；`https://www.kimi.com/products/kimi-webbridge` | environment-observed（状态）+ documented（API） |
| **kimi-webbridge CLI** | `~/.kimi-webbridge/bin/kimi-webbridge`，`status` 实测输出 JSON；提示可升级 `v2.0.41`（**未执行**） | `start`/`status`/`logs`/`restart`/`upgrade`/`install-skill`；管理守护生命周期与地址，不直接驱动页面 | `skill://kimi-webbridge/references/operations.md` | environment-observed |
| **agent-browser** | `0.38.2`（fnm Node `v24.23.0` 全局安装，`~/.local/share/fnm/node-versions/v24.23.0/.../bin/agent-browser-linux-x64`）；npm 最新 `0.45.0`（2026-11-25，Node ≥22）；Chrome for Testing 未落地，系统 Chromium 155 / Playwright `chromium-1248` 可用 | `snapshot`+`@ref`、`click`/`fill`/`type`/`press`、`screenshot`/`pdf`/`record`(WebM/MP4，依赖 ffmpeg libvpx/libx264)、`network` HAR、`cookies`/`storage`、`--cdp`/`--auto-connect`/`--profile`（复用登录态）、`--capabilities`（WebDriver/Appium）、版本匹配的内置 skills | `https://github.com/vercel-labs/agent-browser`；`https://agent-browser.dev/cdp-mode`；`https://agent-browser.dev/recording` | environment-observed + documented |
| **adb（SDK Platform-Tools）** | `/usr/bin/adb`，`1.0.41` / `37.0.0p1-android-tools`（Arch `android-tools 37.0.0.p1-1`）；server `127.0.0.1:5037`；`mdns_enabled:true`、`usb_backend:NATIVE` | `install`/`push`/`pull`/`forward`/`reverse`/`shell`/`screencap`/`screenrecord`/`logcat`；`adb forward tcp:9222 localabstract:chrome_devtools_remote` 可桥接移动 Chrome CDP | `https://developer.android.com/tools/adb`；`https://developer.android.com/tools/releases/platform-tools` | environment-observed + documented |
| **adb 设备** | `emulator-5590`：`sdk_gphone64_x86_64`，Android 16（`ro.build.version.sdk=36`），`wm size` 540×960；唯一在线设备 | 安装/调试/文件传输/端口转发；原生 App UI 自动化的底层通道 | 同 adb | environment-observed |
| **adb shell input** | 设备端 usage 实测：`text`、`keyevent`、`tap`、`swipe`、`draganddrop`、`motionevent`、`scroll`、`keycombination`，支持 `-d DISPLAY_ID` | 坐标级点击/滑动/文本/按键注入；发帖类 UI 自动化的手势原语 | `https://developer.android.com/tools/adb`（仅述 `shell` 能力，flags 以设备 usage 为准） | environment-observed |
| **adb shell uiautomator** | 可用；usage 列出 `dump [--verbose][file] [--compressed]`、`runtest`、`events` | `dump` 导出当前 UI 层级 XML，可为 `input` 提供选择器/坐标依据 | 设备端 usage（无单独官方文档页） | environment-observed |
| **Android CLI（Google 官方）** | `~/.local/bin/android`，`1.1.16919734`；提示可更新 `1.1.17123800`（**未执行**） | `device hub` 镜像/交互控制、`input tap/swipe/text/key/scroll`（按 UI 选择器）、`layout` 布局树 JSON、`screen capture` PNG / `screen resolve`、`run`/`install`/`emulator`/`skills` | `https://developer.android.com/tools/agents/android-cli` | environment-observed + documented |
| **scrcpy** | `5.0.1`（Arch `scrcpy 5.0.1-1`），SDL 3.4.18 / libavcodec 63.1.102；上游 README 即为 `v5.0.1` | 镜像+键鼠控制、`--record`、`--otg`、`--new-display`、摄像头/V4L2；不依赖 root、设备端不装 App | `https://github.com/Genymobile/scrcpy` | environment-observed + documented |
| **桌面 Chromium** | `155.0.8059.84`（Arch）；当前 **无** 9222/9223 监听 | `--remote-debugging-port` 暴露 CDP；供 agent-browser `--cdp`/`--auto-connect`；Chrome 144+ 首次连接有权限提示 | `https://developer.chrome.com/docs/devtools/remote-debugging` | environment-observed + documented |
| **设备侧 Chrome** | `com.android.chrome` 已安装；同时有 YouTube / YouTube Music；**无 TikTok/Instagram** | 可经 `adb forward` 暴露 `chrome_devtools_remote` 供桌面 CDP 客户端连接 | 同 Chrome 远程调试文档 | environment-observed |
| **FFmpeg（基线）** | `ffmpeg n9.0.2`，含 `libx264`/`libvpx`/`libvpx-vp9` | agent-browser `record` 与 `scrcpy --record` 的编码前提；本项目媒体处理基线 | `https://ffmpeg.org/` | environment-observed |
| **Andypip** | 不存在：PyPI `andypip` → 404；npm `andypip` → 404；GitHub 仓库搜索仅 6 个个人主页类仓库（`andypiper/*`、`AndyPippin/*` 等），无 ADB 工具 | 无可报告能力 | 无官方来源 | **unavailable** |

# 关键观测（证据细节）

- **监听面**：`ss -ltnp` 显示 `127.0.0.1:5037`（adb）、`127.0.0.1:10086`（kimi-webbridge）；**没有** 9222/9223 CDP 端口在监听。
- **WebBridge 状态 JSON**：`{"extension_connected":true,"extension_id":"fldmhceldgbpfpkbgopacenieobmligc","extension_version":"2.0.40","port":10086,"running":true,"skills":[],"tab_id_arg":true,"update_available":{"current":"v2.0.36","latest":"v2.0.41",...},"version":"v2.0.36"}`。守护与扩展同为 `2.0.x`，无 `version_mismatch`；`skills` 为空，尽管 skill 文件位于 `~/.agents/skills/kimi-webbridge`（检测路径差异，未深究）。
- **健康面**：`/health` **不存在**（404）；官方运维参考明确 `status` 打印守护的 `/status` JSON，故 `/status` 是唯一健康面。`/` 返回 404 文本，非守护标识。
- **agent-browser 依赖**：`agent-browser --help` 明确 `record` 需 PATH 上的 ffmpeg（libvpx/libx264），本机满足；`install` 只负责下载浏览器二进制，本机**未下载** Chrome for Testing；`~/.config/google-chrome-for-testing{,-headless}` 仅是配置目录。可用 `--executable-path /usr/bin/chromium` 或 Playwright 的 `chromium-1248`。
- **设备**：`adb devices -l` 仅 `emulator-5590`；`ro.product.name=sdk_gphone64_x86_64`、Android 16/API 36、540×960；已装 Chrome、YouTube、YouTube Music。`uiautomator dump` 与 `input` 的手势/按键能力均以设备端 usage 为准。
- **Android CLI** 是 Google 新的官方 agent 入口（adb 文档亦指向它），其 `input`/`layout`/`screen` 子命令把“选择器定位 + 布局树 + 截图”做成了 CLI 级原语，比裸 `adb shell input` 更适合稳定自动化；当前版本落后一个补丁版本。
- **边界**：本轮**未** POST `/command`、**未**导航任何用户标签页、**未**注入任何 input 事件（`input text ''` 在参数校验阶段即报错，未派发）、**未**执行 install/upgrade/update、**未**读取 cookie/凭据。唯一的落盘是允许的 scratch：`/fast/scratch/mediarecon/adb.md`（adb 文档副本），未触碰仓库。

# 缺口与未决

1. **agent-browser 版本/浏览器二进制**：本地 `0.38.2` vs npm `0.45.0`；Chrome for Testing 未安装。只读契约下未执行 `agent-browser install` / `upgrade`。落地时需二选一：安装浏览器二进制，或固定 `--executable-path /usr/bin/chromium`（155）并用 `--cdp`/`--profile`。
2. **移动 Chrome CDP 未实测**：`adb forward tcp:9222 localabstract:chrome_devtools_remote` 仅为官方文档路径；需在设备上启动 Chrome 后才可验证，属于动作，未做。同理 `agent-browser connect 9222` 未实测。
3. **WebBridge 文档面**：公开产品页只讲扩展能力，HTTP 细节（`POST /command`、`session`、envelope）来自随附 skill（厂商分发物），非公开网页 API 文档；`/health` 不存在，监控应使用 `/status` 或 `kimi-webbridge status`。
4. **WebBridge 作用域**：仅桌面 Chrome/Edge，依赖用户浏览器与扩展在线；无服务器/无头模式文档；**不能**驱动 Android。守护 `2.0.36` 有 `2.0.41` 可用（命令 `kimi-webbridge upgrade`），升级会重启守护，未执行。
5. **adb input 文档缺口**：adb 官方页未逐条列出 `input` 的手势 flags，实测来自设备 usage；坐标是绝对像素，分辨率/旋转/密度变化后需重新读取 `wm size`（或改用 Android CLI 的选择器定位）。
6. **Android CLI 登录/远程设备**：`device remote` 与 `auth` 的账号授权状态未知（未运行 `android info`/`auth` 查询）；本机版本有更新但未执行。
7. **原生 App 发帖不可声称**：TikTok/YouTube Shorts 无官方发布 API；模拟器未装 TikTok/Instagram，且 540×960 分辨率、Play 服务完整性、账号登录、风控与人机验证均未验证。任何“可发帖”结论只能是 `documented`，且当前连文档级的一手来源都没有（各家无公开上传 API 文档）。
8. **Andypip**：无官方仓库/包/文档，判定不存在；若主代理手上有具体来源（截图、链接、包名），需补充后再判定，当前按 `unavailable` 处理。
9. **版本跟踪**：`kimi-webbridge 2.0.41`、`Android CLI 1.1.17123800`、`agent-browser 0.45.0` 三项可用升级均未执行（只读契约），落地阶段需统一决策并记录安装渠道（pacman / npm via fnm / 官方二进制）。
10. **置信度**：本机状态（版本、端口、设备、包、编码器）为**高**；能力描述为**中高**（官方文档 + 本地 `--help`）；“可发帖/可上传”为**未验证（低，不应采信）**。

本轮未安装或升级任何工具；未使用任何 MCP，全部通过 CLI/HTTP 完成。
