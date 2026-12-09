# TikTok Android：Share Kit / Share to TikTok SDK vs 用户驱动 Intent

读取 2026-12-09。`documented`＝官方文档本次直读；`environment_observed`＝本机/HTTP 读取；`empirically_tested`＝**无**（未安装 TikTok、未发起分享、未上传）；`unavailable`＝能力缺失或无法验证。

## 0. 结论

- `documented`＋`unavailable`：Android 官方只有**分享交接**（Share Kit 或原生 Intent），**没有无头上传 SDK**；两条路径最终都进入 TikTok App，由用户编辑并点发布，Android 路径无 publish_id／状态／删除 API。
- 官方 API 上传只有**服务端** Content Posting API（REST+OAuth）：draft 走 `/v2/post/publish/inbox/video/init/`（需 `video.upload`＋用户授权），仍需用户在 TikTok 点 inbox 通知完成；公开直发需 `video.publish`＋审核 [7]。
- trndsttr 判定：自动化上传走 Android＝`reject`；人工辅助分享＝`optional`；Share Kit SDK＝`defer`（需 Google Play 上架＋app review，且审核明确不接受私有/个人用途应用 [4]）。

## 1. 两条官方 Android 路径

| 维度 | Share Kit SDK | 原生 Intent |
|---|---|---|
| 入口 | 同页 [1] §Send a share request | [1] §Share with TikTok by using Intents |
| 前置 | 注册 app；MD5/SHA256 签名；`client_key`；Manage apps 加 Share Kit 产品 | 文档未列前置，未出现 `client_key`（按结构推断无需注册） |
| 调用 | `ShareApi(activity).share(ShareRequest(...))` | `ACTION_SEND`／`ACTION_SEND_MULTIPLE`＋`EXTRA_STREAM` |
| 目标 | SDK 侧；文档要求同时给两包授 URI 权限（实际择一为推断） | `setPackage(...)` 或 `createChooser` |
| 回调 | 结果 Activity（`exported="true"`）＋`getShareResponseFromIntent` | 无；Android 文档：`Output: nothing` [6] |
| 绿幕 | `Format.GREEN_SCREEN` [2] | 未文档化 |
| hashtag | 产品页宣称自动带；SDK 无字段 | 无 |
| 审核 | 上架 Google Play＋app review | 无 TikTok 侧审核 |

## 2. 已文档化的契约（以下均为 `documented`）

**Share Kit**：`ShareRequest` 仅 5 个参数（AAR 公共 API 证实，另有 `type`）：`clientKey`、`mediaContent{mediaType, mediaPaths}`、`shareFormat{DEFAULT,GREEN_SCREEN}`、`packageName`（接收结果的**你自己的**包名）、`resultActivityFullPath`（接收结果的 Activity 全路径）。Android 11+ 需在 manifest 用 `<queries>` 声明 `com.zhiliaoapp.musically`／`com.ss.android.ugc.trill`。回调解析 `ShareResponse{state,errorCode,subErrorCode,errorMsg}`。错误码例：`-2/-2` 取消、`-3/10011` 证书不匹配、`-4/20005` TikTok 无相册权限、`-5/20012` 视频格式不支持、`-4/20016` 草稿/账号不可发 [1] §Error handling。媒体：视频 1–360s、`.mp4`、最大画面 1100px、多视频≤35；图片 >1 且≤35；绿幕仅 1 个图片或视频 [1] §Requirements for media。需给 TikTok 两个包授 URI 读权限；`file://` 先经 FileProvider 转 `content://`。

**Intent**：`ACTION_SEND` 单视频／`ACTION_SEND_MULTIPLE` 多视频或多图；`type` 用 `video/mp4`/`image/*`；URI 放 `EXTRA_STREAM`；加 `FLAG_GRANT_READ_URI_PERMISSION` [1] §Sharing on Android。多图→TikTok 幻灯片；多视频→拼接成长视频，用户可在 TikTok 内编辑。文档只列 video、multi-video、multi-image，**单图常规分享未列**。Android 侧 `createChooser(..., IntentSender)` 只回调“用户选了哪个目标”，不代表发布成功 [5] §Get information about sharing；`ACTION_SEND` 本身 `Output: nothing` [6]。

## 3. 未文档化／矛盾／风险

1. **1100px 含义不明**：英文 “maximum frame size is 1100 px”，中文“最大画面尺寸 1100 px”；未说宽/高/短边。tower-plan 样本 1920×1080 若按宽则超限，按短边则通过。**不要据此预转码**，须实测。
2. **iOS 与 Android 文档冲突**：iOS 同产品写“最长 10 分钟、最多 35 图、最多 12 视频、宽高比 1/2.2–2.2”（`/docs/en/share-kit-ios-quickstart-v2` §Share formats）；Android 写 360s、35 视频、无宽高比。Android 页可能滞后或分版本，不能跨平台复用常量。
3. **无文件大小/音频/码率要求**：Share Kit 与 Intent 文档均未写文件大小上限、音频 codec/声道/码率、关键帧；容器只写 `.mp4`。不能据此推断需要转码。
4. **无 caption/title/privacy/cover/hashtag 字段**：SDK 公共 API 与 Intent extras 均未定义；这些只能在 TikTok UI 内由用户设置。产品页的 hashtag 承诺没有 Android API 落点。
5. **无发布确认**：SDK `ShareResponse` 是分享会话结果，不是 post id/status；Intent 无任何结果。`ShareApi.share()` 返回 `LaunchResult(int)`，文档未定义取值。
6. **TikTok 未安装/版本过低的行为未文档化**：无最低 TikTok 版本；AAR 仅含 CustomTabs 的 `<queries>`，未见 TikTok 包查询；未安装时的返回值/降级行为无文档；亦无 rate limit 文档。
7. **`mediaPaths` 语义模糊**：注释“media paths”，示例变量 `mediaUrls`；未明确是文件路径还是 `content://` 字符串。
8. **官方 Intent 示例瑕疵**：单视频用 `video/*` 而正文说 `video/mp4`；用 `startActivityForResult` 但 ACTION_SEND 无结果；`setPackage` 连续调用两次只保留最后一个（推断：Android API 覆盖语义）。
9. **审核门槛**：app review 要求 Android 应用已上架 Google Play，且“Apps must not be for private or personal use” [4] §Description/§Android；Share Kit 上线需 review [3] §Integration Guides；sandbox 仅 5 个、目标账号≤10，且不含 CPA 公开视频。
10. **URL 漂移**：旧 `/doc/share-to-tiktok-*` 重定向后 404；现行规范 URL 为 `/docs/en/share-kit-android-quickstart-v2`。
11. **回调 Activity 暴露面**：结果 Activity 必须 `exported="true"`，文档未给调用方校验方案；实现时需自行验证 intent 来源。

合规补充：Content Sharing Guidelines §Watermark Guidelines 要求不得在分享内容上叠加品牌名/logo/水印/推广文字 [9]。

## 4. 环境观察与探针

- `environment_observed`：Maven `com.tiktok.open.sdk:tiktok-open-sdk-share` 最新 **2.4.0**（`lastUpdated 20250722224657`）[8]；GitHub `tiktok/tiktok-opensdk-android` 最新 release **v2.3.1**（2024-10-24，125 stars）；README 示例仍写 2.2.0；POM 标 Apache-2.0，但 LICENSE 为 TikTok 自定义 SDK 许可 → **许可证/版本不一致**。
- AAR：`minSdkVersion=21`、`targetSdkVersion=33`；公共字段与上表一致。本报告未使用任何未文档化 intent/组件，未反编译 TikTok APK；仅读取官方文档、公开 Maven 元数据与 AAR 公共 API。
- `environment_observed`：`emulator-5590`＝Android 16 (API 36)，**未安装 TikTok**；`cmd package query-activities -a android.intent.action.SEND -t video/mp4` 仅返回 Maps/Bluetooth/Nearby，无 `com.zhiliaoapp.musically` 或 `com.ss.android.ugc.trill`。故本机无法验证分享；未安装、未上传。
- 探针（未运行；需已安装 TikTok、解锁、已登录）：

```bash
adb -s emulator-5590 shell cmd package query-activities \
  -a android.intent.action.SEND -t video/mp4 | grep -E 'com.zhiliaoapp.musically|com.ss.android.ugc.trill'
```

断言：至少出现一个上述包名的 Activity。当前观察：无匹配。注意：`am start` 无法可靠构造 Parcelable 的 `EXTRA_STREAM`，忠实的 Intent 交接需测试 APK 或手动分享面板；ADB 仅能作为 UI 自动化兜底，不是官方 API。若需无人值守，Android 路径本身无官方 API，应评估 CPA 或 Web 上传 lane。

## 5. 来源

- [1] https://developers.tiktok.com/docs/en/share-kit-android-quickstart-v2 — §Send a share request／§Receive callbacks／§Requirements for media／§Error handling／§Share with TikTok by using Intents／§PackageName for TikTok；iOS 对照页 `/docs/en/share-kit-ios-quickstart-v2` §Share formats。
- [2] https://developers.tiktok.com/docs/en/green-screen-kit — §Android／§Green Screen Usage。
- [3] https://developers.tiktok.com/docs/en/content-publishing-landing — §Integration Guides（含 Submit for review and go live）。
- [4] https://developers.tiktok.com/docs/en/app-review-guidelines — §Description／§Android。
- [5] https://developer.android.com/develop/ui/compose/sharing/send — §Use the Android Sharesheet／§Send binary content／§Share multiple pieces of content／§Get information about sharing。
- [6] https://developer.android.com/reference/android/content/Intent#ACTION_SEND — ACTION_SEND／ACTION_SEND_MULTIPLE／createChooser。
- [7] https://developers.tiktok.com/docs/en/content-posting-api-get-started-upload-content — §Upload draft to TikTok。
- [8] https://artifact.bytedance.com/repository/AwemeOpenSDK/com/tiktok/open/sdk/tiktok-open-sdk-share/maven-metadata.xml
- [9] https://developers.tiktok.com/docs/en/content-sharing-guidelines — §Watermark Guidelines。
