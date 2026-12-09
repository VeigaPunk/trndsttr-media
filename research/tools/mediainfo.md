# mediainfo — TOOL 侦察（2026-12-09）

## 结论
`optional`。原生 CLI + JSON/XML 输出、BSD-2、无账号无网络依赖，作为被消费的原生字段入口结构上是干净的；但 FFmpeg/ffprobe n9.0.2 已覆盖本仓库上传合规所需字段，MediaInfo 的独有出口（EBUCore/PBCore/MPEG-7/NISO/FIMS、MediaTrace、AS-11/MXF 元数据）属于归档/广播取证，不在上传契约内 → 不作为基础依赖，仅在需要归档标准记录或取证时接入。

## 1 版本与许可
- 上游 26.10：官网首页 `version 26.10`；MediaInfoLib tag `v26.10`（2026-10-06）。
- Arch extra `mediainfo 26.10-1`（2026-10-07）：License `BSD-2-Clause`，Installed Size 59.6 KB，依赖 `libmediainfo=26.10`、`libzen` [documented，打包页]。
- 本机唯一允许探针 `command -v mediainfo || true` 无输出 → 未安装 [environment_observed]。
- 安装命令（未执行）：`sudo pacman -S --needed --noconfirm mediainfo`。
- 维护：MediaArea SARL；源码 `https://github.com/MediaArea/MediaInfo`（CLI/GUI）与 `https://github.com/MediaArea/MediaInfoLib`（解析库），提交与 tag 活跃。无安装、无配置改动。

## 2 精确调用与工件
```
mediainfo --Language=raw --Output=JSON input.mp4 > input.mediainfo.json
mediainfo "--Inform=Video;%Format% %Width%x%Height% %FrameRate% %BitRate%" input.mp4
mediainfo --Output=EBUCore input.mp4 > input.ebucore.xml          # EBUCore 1.8 XML
mediainfo --Output=EBUCore_JSON input.mp4 > input.ebucore.json    # EBUCore 1.8 JSON
mediainfo --Output=PBCore2 input.mp4 > input.pbcore2.xml
mediainfo --Details=1 --Output=XML input.mp4 > input.mediatrace.xml
```
- JSON：`media.track[]`；`--Language=raw` 取未翻译内部字段名（MediaInfo_Inform.cpp:648/680/794-804）。
- EBUCore：根 `ebucore:ebuCoreMain`，默认命名空间 `urn:ebu:metadata-schema:ebucore`、`version="1.8"`（Export_EbuCore.cpp:1454、1474-1481）；JSON 为同一节点树序列化（1865-1866）。
- PBCore2：根 `pbcoreInstantiationDocument`，命名空间 `http://www.pbcore.org/PBCore/PBCoreNamespace.html`，schemaLocation 指向 `pbcore-2.1.xsd`（Export_PBCore2.cpp:366-372）。

## 3 相对 FFmpeg 的独特生态位（可观测）
1. 归档标准原生导出：EBUCore 1.8（XML+JSON）、PBCore 2.0/2.1、MPEG-7、NISO Z39.87、FIMS、reVTMD —— `Source/MediaInfo/Export/` 目录与 CLI 帮助同时可见。ffprobe 输出器只有自有 JSON/XML，无这些字段映射 [documented；ffprobe 对比为 INFERENCE，未运行 ffprobe]。
2. MediaTrace 位流轨迹：`--Details=1`，可配合 `--Output=XML`（Help.cpp:106-108）；FFmpeg 只有 `-loglevel trace` 的 stderr 文本，无 schema。
3. MXF/AS-11：解析 `AS-11 Core`/`AS-11 Segmentation`/`AS-11 UKDPP` 并映射进 EBUCore（Export_EbuCore.cpp:1440-1451、1524-1554）；ffprobe 不把 AS-11 Core 暴露为可查询流格式 [源代码 documented；对比 INFERENCE]。
4. 上传合规字段（容器、编码、profile/level、分辨率、fps、码率、声道、HDR/Dolby Vision）无独有增量；差异只是字段归一化与 `Format_Commercial_IfAny` 命名。

## 4 trndsttr 判定
`optional`。硬测试（服务我们，还是我们改自己）：直接消费原生 `--Output` JSON/XML，不下沉改本仓库 schema，无客户端补丁、无网络/凭证进入关键路径 → 通过。但独有能力全部落在归档/取证层，上传管线用不到，引入即多一套解析器与版本面。采用条件：仓库确需 EBUCore/PBCore 目录记录或 MediaTrace 取证时，直接接线原生输出，不写适配垫片。

## 5 探针（fixture，未执行）
```
cd /fast/scratch/trndsttr-media/probes
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=30 -t 2 \
  -c:v libx264 -pix_fmt yuv420p fixture.mp4
mediainfo --Output=JSON fixture.mp4 > fixture.json
jq -e '.media.track[] | select(."@type"=="Video")
       | .Format=="AVC" and .Width=="320" and .Height=="240"' fixture.json
mediainfo "--Inform=Video;%Format% %Width%x%Height%" fixture.mp4
mediainfo --Output=EBUCore fixture.mp4 | grep -m1 'ebucore:ebuCoreMain'
mediainfo --Output=PBCore2 fixture.mp4 | grep -m1 'pbcoreInstantiationDocument'
```
预期：`jq` 退出 0；Inform 输出 `AVC 320x240`；两条 XML 命中对应根元素。状态：**unavailable / 未执行**——mediainfo 未安装，且本卡仅允许 `command -v mediainfo || true`；未安装不等于不能工作。

## 6 主 URL（本次会话读取）
1. https://github.com/MediaArea/MediaInfo/blob/master/Source/CLI/Help.cpp — `Options:` 段定义 `--Output=JSON/EBUCore/EBUCore_JSON/PBCore/PBCore2/Graph_Svg/Graph_Dot`、`--Details=1`、`--ParseSpeed`、`--Language=raw`、`--HideParameter`。
2. https://mediaarea.net/en/MediaInfo/Support/Fields — 表头 `MediaInfo | Description | MPEG-7 | EBUCore 1.8 | PBCore 2.0`；正文 `as known for version 23.10`。
补：https://archlinux.org/packages/extra/x86_64/mediainfo/ — `mediainfo 26.10-1`、`BSD-2-Clause`、Build Date 2026-10-07。

## 7 缺口、矛盾、风险
- 未安装：所有运行时行为未实测；JSON `@type` 键名与“值均为字符串”未执行核对（后者 [INFERENCE]）。
- Help 称 PBCore 2.0，代码 schemaLocation 用 `pbcore-2.1.xsd` → 版本标注不一致。
- Fields 映射页明写版本 23.10，落后上游 26.10 → 新增字段可能没有 EBUCore/PBCore 映射（[documented contradiction]）。
- 默认 `--ParseSpeed=0.5`（Help.cpp），深层元数据可能被省略；设 1 会拉长大文件解析时间。
- CLI 只接收 FileName 参数，无 stdin 入口；管道优先的管线需先落盘（本仓库样本本就在磁盘，影响可忽略）。
- `--Output=Graph_Svg/Graph_Dot` 可能依赖独立 graph plugin，Arch 包依赖未列出 → 不采用。
- 帮助含 `--File_Curl;UserAgent`、`--Ssl_*`，传入 URL 时可走网络；本管线只传本地路径，保持无网络。
