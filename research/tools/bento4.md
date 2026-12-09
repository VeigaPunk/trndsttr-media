# Bento4（mp4fragment / mp4edit / mp4dump）— TOOL 侦察

**verdict: optional**

trndsttr 硬测试：纯本地 CLI，无网络/鉴权/账号，产物为文件 + 文本/JSON 清单，不要求客户端补丁或 schema 迁就 → 不改变我们的形状（通过）。但默认上传准备链路（转码、faststart 封装、字幕、元数据）FFmpeg 已全包，Bento4 不承担载荷；只有"不改码流修 MP4 结构"这一格无可替代。故 optional，非 adopt、非 reject。

## 本机状态（environment_observed / unavailable）
- `command -v mp4fragment` → 空输出；`pacman -Qq bento4` → `error: package 'bento4' was not found`；`pacman -Ss '^bento4$'` 空 → 未安装，且不在 Arch 官方仓库。
- AUR：`bento4 1.6.0.641-1`，NumVotes 4，LastModified 2026-06-02；PKGBUILD 用 cmake 从 `Bento4-SRC-1-6-0-641.zip` 构建，另装 mp4dash/mp4dashclone/mp4hls 的 Python 包装。

## 版本与分发（documented）
- 下载页 "Version 1.6.0-641"；Linux 预编译 `https://www.bok.net/Bento4/binaries/Bento4-SDK-1-6-0-641.x86_64-unknown-linux.zip`；tag `v1.6.0-641` 末次提交 2023-11-25。
- 工具页版本串：mp4fragment "Version 1.7.0 (Bento4 Version 1.6.0.0)"、mp4edit/mp4dump "Version 1.2"、mp4encrypt "Version 1.6"、mp4dash "Version 2.0.0 r637" → 文档由 master 生成，领先最后 tag；master HEAD `0543d7fb27e29481fb0bab7bdba7fec6697ca077`，提交到 2026-12-05。
- 核对 tag 与 master 的 `Source/C++/Apps/Mp4Fragment/Mp4Fragment.cpp`：均 1482 行、均含 `--force-i-frame-sync`/`--index`/`--trim` 解析 → 关键开关在已发布 tag 中存在，非 master 独有（documented/source）。

## 精确调用与产物
1) 分片 + 索引 + open-GOP 修复
```
mp4fragment --fragment-duration 1000 --index --force-i-frame-sync auto in.mp4 frag.mp4
```
产物 `frag.mp4`（moof/mdat 分片；`--index` 重建 sidx）。`--force-i-frame-sync` 仅限 AVC/H.264，源码对非 AVC 直接报 `--force-i-frame-sync can only be used with AVC/H.264 video` 退出。
2) 任意 box 手术
```
mp4edit --insert moov:free.atom in.mp4 out.mp4
mp4edit --remove moov/udta in.mp4 out2.mp4
mp4edit --replace moov/udta:new_udta.atom in.mp4 out3.mp4
```
`<atom_source>` 须含 box 头+载荷（`<uuid>#file` 形式只给载荷）；`DoInsert` 以 `FindChild(path, true)` 定位容器，`moov`/`moov/udta` 均可。
3) 机器可读盒树
```
mp4dump --format json in.mp4
```

## 相对 FFmpeg 的唯一可观测细分
- ① `mp4fragment --force-i-frame-sync`：remux 层把 open-GOP 源全部 I 帧重标为 sync sample，不重编码即改善 seek/分片对齐。FFmpeg `-movflags` 全表（frag_custom、frag_discont、frag_every_frame、frag_keyframe、global_sidx、default_base_moof、isml、negative_cts_offsets、ismv、omit_tfhd_offset、prefer_icc、rtphint、separate_moof、skip_sidx、skip_trailer、use_metadata_tags、write_colr、write_gama、hybrid_fragmented）无等价项（据本地 ffmpeg.org 文档快照 `probes/ffbase_ffmpeg-formats.html.txt` 的 movflag 全表，documented 缺失）。
- ② `mp4edit` 任意 fourcc 的 insert/remove/replace（含 udta、自定义 uuid）；FFmpeg 只能写内建固定 box 集（`-movflags`、`-metadata`、`-color_*`），无法插任意 box。
- ③ `mp4dump --format json` 盒树含 size/offset，ffprobe 无 box 级视图。
- 弱差异，不主打：sidx——FFmpeg 有 `-movflags +global_sidx` 与 dash `-global_sidx`（仅 single_file 非流式），与 `--index` 逐片段重建不严格等价，需实测定论。
- 与上传合同无关：mp4dash/mp4hls（DASH/HLS/Smooth）、mp4encrypt 的 CBC1/CENS/CBCS + PSSH/EME/PlayReady/Marlin 信令（FFmpeg `encryption_scheme` 允许值仅 `none|cenc-aes-ctr`）、mp4dcfpackager、mp4compact、PIFF——DRM/流媒体域，不构成 adopt 理由。

## 许可与维护
双许可（https://www.bento4.com/about/）：GPL 或商业许可；源码头写明 GPL "version 2 ... or any later version"，即 GPL-2.0-or-later。仅子进程调用 CLI 不传染；链 lib 则整仓须 GPL 或购商业许可。源码 https://github.com/axiomatic-systems/Bento4 ，master 活跃（2026-12-05 仍有提交），但发布停于 2023-11 tag，下载页仍标 © 2020。

## 低成本探针（未执行；本任务仅允许 `command -v mp4fragment`）
```
cd /fast/scratch/trndsttr-media/probes
ffmpeg -v error -f lavfi -i testsrc2=s=320x180:r=30 -f lavfi -i sine=f=440:r=48000 \
  -t 2 -c:v libx264 -pix_fmt yuv420p -g 30 -c:a aac -b:a 64k -movflags +faststart src.mp4
mp4fragment --fragment-duration 1000 --index src.mp4 frag.mp4
mp4dump --format json frag.mp4 | jq -c '{sidx:[..|objects|select(.name=="sidx")]|length,moof:[..|objects|select(.name=="moof")]|length}'
ffprobe -v error -show_entries format=duration -of csv=p=0 frag.mp4
printf '\x00\x00\x00\x10freeBENTO4!!' > free.atom
mp4edit --insert moov:free.atom src.mp4 edited.mp4
mp4dump --format json edited.mp4 | jq -c '[..|objects|select(.name=="free")|.size]'
```
断言：2s 输入按 1000ms 分片 → `sidx`=1、`moof`≈2；ffprobe 时长 ≈2.000；`edited.mp4` 的 moov 下出现 size=16 的 `free`，且时长与 src 相同（媒体数据未重写）。

## 风险与未知
- 发布停滞：最后 tag 2023-11-25，master 领先（1.7.0/2.0.0 版本串只在未发布代码）→ 必须 pin `v1.6.0-641`，否则不可复现。
- 分发：官方仓库无包，AUR 4 票单人维护，供应链风险高于 FFmpeg。
- 与 GPAC MP4Box 覆盖重叠（`-frag`/`-crypt`/`-diso` 盒导出），双 adopt 会造成双打包器；本报告只对 FFmpeg 基线比较。
- `--force-i-frame-sync` 仅 AVC，HEVC open-GOP 无路径；`mp4edit` 不校验语义，坏 box 可直接废文件，须 `mp4dump`+ffprobe 双验。
- 全部能力为 documented；Bento4 未安装，无任何 empirically_tested 结论。

## 主源（本次会话已取）
1. https://www.bento4.com/documentation/mp4fragment/ — "mp4fragment" 段 options（`--fragment-duration`、`--index`、`--force-i-frame-sync`）。
2. https://www.bento4.com/documentation/mp4edit/ — "usage: mp4edit [commands]" 段（`--insert/--remove/--replace`）。
