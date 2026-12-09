# shaka-packager（Shaka Packager）TOOL 评估

**结论先行：optional。** 自包含的 DASH/HLS + 多 DRM 打包 CLI；相对 FFmpeg 的唯一细分是 DRM 信令，但当前上传型合同不需要它。

## 1. 版本、许可、状态
- 源码：https://github.com/shaka-project/shaka-packager （`main`；commits/main Atom 最新 `updated=2026-11-04T19:05:16Z`）。
- 最新 release **v3.9.3**，release 页时间戳 `datetime="2026-07-27T18:29:01Z"`；assets 含 `packager-linux-x64`、`packager-linux-arm64`、`packager-osx-*`、`packager-win-x64.exe`、`pssh-box.py.tar.gz`（documented）。
- 许可 **BSD 3-Clause**：LICENSE 为 Copyright 2014 Google LLC 的三条款 BSD 文本 + Chromium-LICENSE addendum；无 copyleft。
- 文档边界（原文）："Shaka Packager does not do transcoding. Content must be pre-encoded before passing to packager."
- 本机：`command -v packager` 无输出（exit 1），`unavailable`——未安装，不是不能工作；wave 禁装，未执行安装。

## 2. 精确调用与产物
最小 VOD 打包（DASH+HLS 同出；文档注明仅 MP4 输出可行）：
```sh
packager \
 'in=/abs/sample.mp4,stream=video,init_segment=/abs/out/v/init.mp4,segment_template=/abs/out/v/$Number$.m4s' \
 'in=/abs/sample.mp4,stream=audio,init_segment=/abs/out/a/init.mp4,segment_template=/abs/out/a/$Number$.m4s' \
 --mpd_output /abs/out/manifest.mpd \
 --hls_master_playlist_output /abs/out/master.m3u8
```
输入：预编码 MP4/TS/WebM、打包音频或 WebVTT；输出：fMP4/WebM/TS 分片 + `manifest.mpd` + HLS master/media playlist。成功断言：退出码 0，manifest 存在，分片按 `$Number$` 连续。

多 DRM 加密（文档命令缩减）：
```sh
packager \
 in=sample.mp4,stream=audio,output=audio.mp4,drm_label=AUDIO \
 in=sample.mp4,stream=video,output=video.mp4,drm_label=HD \
 --enable_raw_key_encryption \
 --keys label=AUDIO:key_id=<32hex>:key=<32hex>,label=HD:key_id=<32hex>:key=<32hex> \
 --protection_systems Widevine,PlayReady \
 --mpd_output out.mpd
```
FairPlay 形态：`--protection_scheme cbcs --protection_systems FairPlay --hls_key_uri skd://testAssetID`（HLS 输出；`--hls_key_uri` 文档说明用于 `com.apple.streamingkeydelivery` 格式）。

## 3. 相对 FFmpeg n9.0.2 的唯一细分
FFmpeg 官方 `ffmpeg-formats.html` 可核：ISO-BMFF muxer 仅单密钥 `-encryption_scheme cenc-aes-ctr`（且 mov muxer 不支持），全文无 `pssh`/Widevine/PlayReady/FairPlay；HLS muxer 仅整段 AES-128（`-hls_enc`）；DASH muxer 无 DRM 选项。Shaka 的差异不是“支持某 codec”，而是**一次调用产出多密钥 CENC（cenc/cbc1/cens/cbcs）+ Widevine/PlayReady/FairPlay/Marlin PSSH + DASH/HLS manifest**，并提供 `--enable_raw_key_decryption` 反向解密；FFmpeg 不生成这些 DRM 信令。次要独特点：`trick_play_factor` 直接产出 trick-play 轨、`iframe_playlist_name`、LL-DASH（`--low_latency_dash_mode`；文档明说 "Only LL-DASH is supported. LL-HLS support is yet to come."）。

## 4. 低成本探测（仅语法，未执行）
```sh
mkdir -p /fast/scratch/trndsttr-media/probes/sp && cd /fast/scratch/trndsttr-media/probes/sp
ffmpeg -hide_banner -y -f lavfi -i color=s=320x180:r=15:d=4 -f lavfi -i sine=f=440:d=4 \
  -c:v libx264 -preset ultrafast -c:a aac -shortest fixture.mp4
KEY='label=HD:key_id=11111111111111111111111111111111:key=22222222222222222222222222222222'
# HLS + FairPlay（文档只示范 HLS 输出）
packager 'in=fixture.mp4,stream=video,init_segment=v/init.mp4,segment_template=v/$Number$.m4s,drm_label=HD' \
 'in=fixture.mp4,stream=audio,init_segment=a/init.mp4,segment_template=a/$Number$.m4s,drm_label=HD' \
 --enable_raw_key_encryption --keys "$KEY" \
 --protection_scheme cbcs --protection_systems FairPlay --hls_key_uri skd://testAssetID \
 --hls_master_playlist_output master.m3u8
# DASH + Widevine/PlayReady
packager 'in=fixture.mp4,stream=video,output=v.mp4,drm_label=HD' \
 'in=fixture.mp4,stream=audio,output=a.mp4,drm_label=HD' \
 --enable_raw_key_encryption --keys "$KEY" \
 --protection_systems Widevine,PlayReady --mpd_output manifest.mpd
```
期望：退出码均 0；HLS media playlist 的 `EXT-X-KEY` 含 `skd://testAssetID`；MPD 含 `cenc:default_KID` 等于给定 key_id。由于 `packager` 缺失，本项只是 probe grammar，未达 `empirically_tested`。

## 5. 缺口与风险
- 不转码：不能替代 FFmpeg 的编码/滤镜主路径，必须串联（上游自带 FFmpeg piping 教程）。
- LL-HLS 未支持；FairPlay 仅 HLS+cbcs；DASH+HLS 同出仅 MP4。
- raw key 在未给 `--pssh`/`--protection_systems` 时只生成 Common PSSH；多 DRM 必须显式指定。
- 独立 release 二进制，不在本机包管理链路；运行依赖未核验。
- 本会话 GitHub API 403（rate limit）；版本/资产取自 release HTML 与 raw LICENSE（documented + environment_observed）。

## 6. trndsttr 判定：optional
结构硬测试通过：自包含 CLI，读本地预编码文件、写标准 fMP4/MPD/m3u8；raw-key 路径无网络、无鉴权、无 schema 倒灌、无层级倒置，无需客户端补丁。但它服务于 DRM/流媒体交付，而当前合同是上传前 VOD 处理：平台摄取不消费 DASH/HLS/DRM，FFmpeg 已覆盖 remux/切段。故不设为核心依赖——`optional`：仅当工具链新增“受保护流媒体/多 DRM 打包”表面时 adopt；纯社交平台上传可不纳入。

## 7. 主 URL（本会话 2026-12-09 抓取）
1. https://shaka-project.github.io/shaka-packager/html/tutorials/raw_key.html — 章节 "Using Raw Key → Examples"：FairPlay/cbcs 与 Widevine+PlayReady 命令逐字。
2. https://shaka-project.github.io/shaka-packager/html/tutorials/low_latency.html — 章节 "Documentation → Getting started"：LL-DASH；LL-HLS 未支持。
附：v3.9.3 https://github.com/shaka-project/shaka-packager/releases/tag/v3.9.3 ；FFmpeg 基线 https://ffmpeg.org/ffmpeg-formats.html 的 "4.4.3 Options" 与 "HLS Options"。
