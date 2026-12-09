# Andypip 直连 CLI/ADB UI 表面（只读勘察，2026-12-09）

## READY 与版本
- 仓库 `29b709c`（2026-12-08），无 semver；`bin/andypip status`：`device`、RSS 3203 MB、PSS 3140 MB、540x960/240。
- 宿主：adb `1.0.41 / 37.0.0p1`、emulator `37.3.10.0`、scrcpy `5.0.1`、官方 `android` CLI `1.1.16919734`；Node `v24.23.0`；`appium` 未安装。
- Guest `emulator-5590`：Android 16/API 36，`BE2A.250530.026.F3`，`userdebug/dev-keys`，`x86_64,arm64-v8a`，`sys.boot_completed=1`，安全补丁 `2025-07-05`（`environment_observed`）。
- **READY 判定**：ADB 层 READY；UI 层 **NOT READY**。当前 `mWakefulness=Asleep`、`mState=OFF`、`isKeyguardShowing=true`、焦点 `NotificationShade`，且无 scrcpy 进程。唤醒顺序：`adb -s emulator-5590 shell input keyevent KEYCODE_WAKEUP` → `wm dismiss-keyguard` → `bin/andypip surface`（设 PIN 则需人工）。
- app 面：启用 Chrome、Vending、GMS、Maps、Bluetooth、Nearby Sharing；第三方 Audible、Minerva、`dev.andypip.fold`、Searchapk、bluffharbour。YouTube/YT Music/Photos 已安装但禁用（YouTube `enabled=3`、`stopped=true`），故 share sheet 无 YouTube；无 TikTok/X/Vimeo/Pornhub。
- 矛盾：tower-plan 称 YouTube 已安装——真但被禁用；PLAN 称 Maps 禁用，当前 Maps 可解析且启用；PLAN 早先测得 `google_apis_playstore`，当前指纹是 `google_apis` userdebug/dev-keys。均为 observed drift。

## SHARE intent 证据
样本已在 MediaStore（`environment_observed`）：`_id=18`、`video.mp4`、`123967673 B`、`141568 ms`、`Movies/`、`video/mp4`，与 tower-plan 样本的 123967673 B/141.568 s 一致。URI：`content://media/external/video/media/18`。

只读解析（未启动 chooser）：
```sh
adb -s emulator-5590 shell cmd package resolve-activity --brief \
 -a android.intent.action.SEND -d content://media/external/video/media/18 -t video/mp4
# → android/com.android.internal.app.ResolverActivity
adb -s emulator-5590 shell cmd package query-activities --brief \
 -a android.intent.action.SEND -t video/mp4
# → 3 个：Maps、Bluetooth OPP、GMS Nearby Sharing
```
`SEND_MULTIPLE` 同样 3 个目标。实际分享（**未执行；无 `empirically_tested`**）：
```sh
adb -s emulator-5590 shell am start -W \
 -a android.intent.action.SEND \
 -d content://media/external/video/media/18 \
 -t video/mp4 \
 --eu android.intent.extra.STREAM content://media/external/video/media/18 \
 --grant-read-uri-permission
# 预期：Status: ok; Activity: com.android.internal.app.ResolverActivity
```
关键点：`am` 无 ClipData 选项；AOSP `main` 的 `UriGrantsManagerService.checkGrantUriPermissionFromIntentUnlocked()` 在 `data==null && clip==null` 时直接返回，`--eu EXTRA_STREAM` 本身不产生 grant。故必须把同一 content URI 同时放进 `-d` 与 `EXTRA_STREAM`，长选项才有授予对象（代码级核对，未在 guest 复现 SecurityException）。`file://` 不参与 URI grant，API 24+ 目标常拒绝；不要用。`ACTION_SEND_MULTIPLE` 需要 URI 数组，`am` 无 `--eua`，纯 CLI **unavailable**（需自建 ClipData helper，未建）。成功标志只是 chooser/目标 Activity 启动，**不是上传成功**。新 push 文件需 MediaStore 索引；本机样本已索引，扫描命令在 Android 16 未验证，勿依赖已废弃的 `MEDIA_SCANNER_SCAN_FILE`。

仓库设计里“主机注册为分享目标”（`docs/recon/bridge.md`）只是设计；`dev.andypip.fold` 只有 `BOOT_COMPLETED`/`MY_PACKAGE_REPLACED`，不是 share target。因此 guest→host 的 `ACTION_SEND` 接收端 **unavailable**；host→guest 仍可用 `adb push` + 上述 intent。

## 官方 intents、`android` CLI 与 Appium
- 单文件 `ACTION_SEND`+`EXTRA_STREAM`；多文件 `ACTION_SEND_MULTIPLE`（CLI 不可构造）；预览 `ACTION_VIEW`：`am start -W -a android.intent.action.VIEW -d <content-uri> -t video/mp4 --grant-read-uri-permission`；SAF `ACTION_OPEN_DOCUMENT`/`CREATE_DOCUMENT` 只把结果返回调用者，不能注入平台 app，不可作为上传通道（`documented`）。
- 首选元素层是官方 CLI（已装，未执行）：`android layout -p --device emulator-5590`、`android input --device emulator-5590 tap 'text=Upload'`、`android screen capture --annotate --output ui.png --device emulator-5590`、`android screen resolve --screenshot ui.png --string 'input tap #3'`。无需 guest APK，但 `1.1.x` 很新，语义可能变。
- Appium 备选：npm `appium@4.1.0`、`appium-uiautomator2-driver@10.7.1`（peer `appium ^4.0.0-beta.8`，依赖 `appium-uiautomator2-server@11.7.6`、`io.appium.settings@9.2.17`）；Node 要求 `^22.22.2 || ^24.15.0 || >=26`，本机 24.23.0 满足。`npm install -g appium` → `appium driver install uiautomator2` → `appium`；server `http://127.0.0.1:4723/`。capabilities：`platformName=Android`、`appium:automationName=UiAutomator2`、`appium:udid=emulator-5590`、`appium:appPackage`/`appActivity`（从 `cmd package resolve-activity` 读取，勿猜）。它多一层 Node + driver + server/helper APK，无独有媒体能力：**optional**（既有 WebDriver 回归）/ **reject** 作为主上传路径。本地 `appium` 缺失，未执行；官方文档示例仍写 `9.9.0`，与 npm `10.7.1` 有版本漂移。
- **无私有端点**：只使用本地 adb 与 Appium `4723`；未抓取/依赖平台 app 内部 HTTP。`andypip-net` 虽有自签 CA/MITM 代理，本次明确未用它做端点发现；项目禁止依赖私有端点。

## 五目标映射与编辑边界
`CONTRACT.md` 五目标：`youtube|vimeo|pornhub|tiktok|x`。

| 目标 | 本 guest | 可用路径 | 编辑不能提供 |
|---|---|---|---|
| youtube | 已装/禁用，无 SEND 目标 | 启用+登录后重查 SEND；或 Chrome `https://studio.youtube.com` | 受众/可见性、COPPA、权利、变现、审核 |
| tiktok | 未装 | 安装+登录，app UI；无 SEND 证据 | 受众、duet/stitch、商业披露、音乐权利 |
| x | 未装 | 安装+登录，app UI | 受众、权利、审核 |
| vimeo | 未装 | 安装+登录，app UI | 隐私/密码、受众、权利 |
| pornhub | 未装 | 仅成人机制文档，不做 UI 实测 | 年龄验证、同意、权利、受众 |

编辑只能决定容器/流/时长/尺寸/宽高比/分辨率，或生成封面图、字幕轨、元数据 JSON；**不能提供**同意/权利/年龄验证、受众与隐私声明、账号登录/2FA/CAPTCHA、平台审核/转码结果、标题/封面的编辑选择、字幕撰写/翻译、音乐授权、定时发布与分析。ADB 只能 push、拿 MediaStore URI、开 chooser、点按/截图/logcat，不能断言平台发布成功。

## 结论与缺口
Andypip 直连 ADB/CLI：**adopt** 作为最后一级 Android UI 传输（本地、无厂商补丁、无私有端点）；官方 `android` CLI：**adopt** 作为首选元素层（待执行验证）；Appium：**optional**；平台私有 API：**reject**。缺口：屏幕休眠、YouTube 禁用、无平台 app/登录态、`am` 单 URI grant 与多 URI 限制、Appium 未装、官方 CLI 未验证、仓库无 semver、Appium 文档版本漂移。未启动 chooser、未上传、未执行 `android layout`。

## 来源（访问 2026-12-09）
1. https://developer.android.com/training/sharing/send — §Send binary content（`ACTION_SEND`+`EXTRA_STREAM`，content URI 权限，FileProvider/MediaStore）；§Share multiple pieces of content。
2. https://developer.android.com/tools/adb — §Issue shell commands；§Specification for intent arguments（`-d`/`-t`/`--eu`/`--grant-read-uri-permission`）。
3. https://appium.io/docs/en/latest/quickstart/install/ — §Install Appium、§Starting Appium（`npm install -g appium`、`appium`、`http://127.0.0.1:4723/`）；https://appium.io/docs/en/latest/quickstart/uiauto2-driver/ — §Install the UiAutomator2 Driver（`appium driver install uiautomator2`、`automationName: UiAutomator2`）。
