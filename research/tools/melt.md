melt (MLT Multimedia Framework) — TOOL 评估

结论：optional。理由：当输入是 MLT/Kdenlive/Shotcut 项目或需要可序列化的多轨项目图时，melt 是唯一的原生 CLI 路径，本地、无网络/认证、无需客户端补丁；但通用合成与编码它只是 FFmpeg 库的另一层封装，会引入第二套图 schema，故不 adopt。

一、精确调用与版本（documented + environment_observed）
- 本机：`melt 7.42.0`，`/usr/bin/melt`；Arch 包 `mlt 7.42.0-1`，Build Date 2026-10-03，licenses `LGPL-2.1-only`，avformat 插件已装（`/usr/lib/mlt-7/libmltavformat.so`）。
- 上游 Latest 为 `v7.42.0`（Releases 页标记 “03 Oct”；Arch 包构建日期 2026-10-03，年份由此与当前日期推得）；`melt 7.42.0` 即当前版。
- 渲染既有项目的唯一文档化调用（输入 .mlt，输出 MP4，编码经 libavformat/libx264）：
  `melt /path/to/render_script.mlt -consumer avformat:/path/out.mp4 vcodec=libx264 crf=18 preset=slow acodec=aac ab=192k movflags=+faststart`
  Kdenlive 手册 "Starting Your Rendering Scripts in a Command Line Terminal" 明确：`$ melt your_script.mlt`；脚本由 Render 对话框 "Generate Script" 生成（必须保留 `.mlt` 扩展名）。
- 构图→项目文档（输入 melt 参数构建的 producer/playlist/tractor，输出 MLT XML）：
  `melt -profile atsc_1080p_30 colour:blue out=29 -track colour:red out=29 -transition luma in=0 out=29 a_track=0 b_track=1 -consumer xml:/path/graph.mlt`

二、相对 FFmpeg 的独有生态位（documented）
1. 真正独有：`melt` 原生消费/产出 MLT XML 多轨项目（westley 文档），因此可无 GUI 渲染 Kdenlive 的 “Generate Script” 渲染脚本（Shotcut 导出 job XML 的流程本 session 仅见二手摘要，未确认，不作为证据）。FFmpeg 无 `.mlt`/`.kdenlive` 输入，也不能把 `filter_complex` 反序列化成带元素 id 与引用语义的项目图。
2. 独有结构：`-consumer xml:` 把命令行构图存成 MLT XML，`-serialise` 存成 melt 命令脚本；XML 文档还能作为 producer 资源被嵌套，实现可复用的子合成（MLT XML 文档 "Basic Producers" 注 2）。FFmpeg filter graph 是无文档结构的单串。
3. 帧本位模型：playlist `<entry in out>` 以帧为单位、producer 可被多个 entry 以不同 in/out 复用；与 FFmpeg 的 PTS/时间基模型不同，适合确定性时间线。
4. 次要独有：`-jack`（JACK transport 同步）与 sdl2 实时预览；ffplay 无 transport 同步。仅 documented，未验证。
5. 明确非独有，不可作为采用理由：编解码（avformat 模块就是 FFmpeg 库，7.42 刚加 FFmpeg 9 支持）、叠化/混音/叠加（filter_complex 等价）、frei0r/LADSPA/libplacebo（FFmpeg 亦有）。

三、许可与维护（documented + environment_observed）
- 框架 LGPL-2.1（仓库 COPYING；Arch 包同）。注意模块混合许可：`libmltplusgpl.so`、frei0r 插件为 GPL，发行/嵌入时须按模块审计，只选 LGPL 模块可维持边界。
- 维护活跃：v7.42.0 2026-10-03、v7.40.0 2026-06-25、v7.38.0 2026-04-22；作者 ddennedy；近版含 OpenFX、libplacebo、ducking、FFmpeg 9 支持。
- 源：https://github.com/mltframework/mlt

四、风险与缺口（documented / 未测）
- 默认 profile 为 PAL：melt 文档明言输出会按配置归一化，"by default, will be PAL"。生成的 XML 或命令必须显式带 profile（或 `-profile`），否则 1080p 素材被静默归一化为 SD PAL。
- 帧率换算：in/out/length 为帧数，23.976/29.97 的秒→帧舍入是精度风险，需在生成端锁定 profile 与取整规则。
- 文档自述 "Error checking on command line parsing is weak"：不要把 melt flag 串当稳定编程接口；优先直接生成 XML，规避解析歧义。
- XML 解析器非验证（Only DTD 存在），schema 错误可能静默降级。
- 输出参数仍透传 libavformat/编码器；MLT 不新增编码器，硬件编码、并行线程行为未测。
- 未决：melt 直接打开 `.kdenlive` 项目本体（非 Generate Script 脚本）是否完整；Shotcut "View XML" 流程仅见二手摘要，未读官方页。

五、低成本探针（本 lane 只允许 `melt -version`，以下未运行）
```
mkdir -p /fast/scratch/trndsttr-media/probes
melt -profile atsc_1080p_30 colour:blue out=29 -track colour:red out=29 \
  -transition luma in=0 out=29 a_track=0 b_track=1 \
  -consumer avformat:/fast/scratch/trndsttr-media/probes/melt-luma.mp4 \
  vcodec=libx264 crf=30 preset=ultrafast acodec=aac
melt -profile atsc_1080p_30 colour:blue out=29 -track colour:red out=29 \
  -transition luma in=0 out=29 a_track=0 b_track=1 \
  -consumer xml:/fast/scratch/trndsttr-media/probes/melt-graph.mlt
melt /fast/scratch/trndsttr-media/probes/melt-graph.mlt \
  -consumer avformat:/fast/scratch/trndsttr-media/probes/melt-roundtrip.mp4 \
  vcodec=libx264 crf=30 preset=ultrafast acodec=aac
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=nb_read_frames -of csv=p=0 /fast/scratch/trndsttr-media/probes/melt-roundtrip.mp4
ffmpeg -v error -i /fast/scratch/trndsttr-media/probes/melt-luma.mp4 \
  -i /fast/scratch/trndsttr-media/probes/melt-roundtrip.mp4 -lavfi psnr -f null -
```
断言：`melt-graph.mlt` 含 `<mlt`、`<playlist`、`<tractor`；两输出 `nb_read_frames=30`；PSNR `average:inf`（XML 序列化往返无损）；第 15 帧 R/B 介于纯红与纯蓝之间（luma 叠化生效）。

六、来源（本 session 实读）
- https://www.mltframework.org/docs/melt/ — Section "Usage"（`-consumer xml`、`-serialise`、`-profile`）、"Consumers"、"Serialization"；默认 PAL 说明在 "Multiple Files"。
- https://docs.kdenlive.org/en/exporting/render.html — Section "Starting Your Rendering Scripts in a Command Line Terminal" 与 "Generating Rendering Scripts"。
- https://github.com/mltframework/mlt/releases — v7.42.0 Latest 及 changelog（FFmpeg 9、placebo、melt 退出码）。

标签：documented（melt/Kdenlive 文档）；environment_observed（melt 7.42.0、包 7.42.0-1、模块文件）；empirically_tested：无（仅版本探测）；unavailable：无。
