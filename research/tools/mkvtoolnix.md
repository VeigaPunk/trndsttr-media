# mkvtoolnix（mkvmerge / mkvpropedit / mkvextract）— TOOL 评估

访问日期 2026-12-09。标签口径：documented / environment_observed / empirically_tested / unavailable。本轮无 empirically_tested 项。

## 结论：optional

结构完全适配 trndsttr 硬测试：本地 CLI、无网络与鉴权、GPL-2.0、退出码 0/1/2、`mkvmerge -J` 机读 JSON；按发布形态直接消费，无需客户端补丁。唯一硬差异是 Matroska 的**就地元数据编辑**（FFmpeg 无此路径）。因此：
- 流水线保留 MKV 中间件/归档/交付物，或需要就地修语言、default/forced 标志、字幕字体附件、封面、章节 → **adopt**；
- 只交付 MP4（YouTube/TikTok 等）→ 不引入，MP4 atom 编辑归 exiftool/Bento4 域。

## 版本、许可证、维护（documented）

- 上游最新 **104.0 "Chimera"（2026-11-22）**；官网首页与 `NEWS.md` 一致，2026-12-09 检查无更新发布。
- 源码/维护：https://codeberg.org/mbunkus/mkvtoolnix ；README 原文 "This code comes under the GPL v2 (see ... COPYING)"；Arch 包元数据 `License(s): GPL-2.0-only`。
- 发版节奏：2026-05-24 v99、07-05 v100、08-24 v101、09-14 v102、10-18 v103、11-22 v104；v102 修 CVE-2026-90783（avilib，仅影响读取 AVI 的 mkvmerge）。维护活跃。
- 发行版：Arch `mkvtoolnix-cli` **103.0-1**（2026-10-24 构建，安装后 21.1 MB；2026-11-22 被标记 out-of-date，落后上游一版，无功能阻塞）。
- 本机：`command -v mkvmerge mkvpropedit || true` 无输出 → 两个二进制均不在 PATH（environment_observed）。即未安装，不等于不可用；本轮按只读约束不安装。

## 唯一可观察 niche 与精确调用

`mkvpropedit` 直接在既有 Matroska 文件上修改 SegmentInfo、TrackEntry、Tags、Chapters、Attachments；文档标题即 "Modify properties of existing Matroska files without a complete remux"，`--parse-mode fast` 通过 meta seek 元素定位（documented）。上游源码 `src/common/kax_analyzer.cpp` 在原文件内 truncate/搬移后续元素（main 分支抓取，约 668、705 行），不生成整文件临时副本（source-observed）。FFmpeg 的每次输出都经 muxer 写新文件，`-c copy -metadata` 仍会重建 Segment、Cluster、Cues 与随机 Segment UID（inference）。可观察断言：抽出码流哈希不变，文件大小只差元数据字节。

输入：既有 `in.mkv`；输出：**无新文件**，`in.mkv` 就地更新；退出码 0/1/2（documented §7）。

```bash
mkvpropedit in.mkv \
  --edit info --set "title=trndsttr" \
  --edit track:a1 --set language=zho \
  --edit track:v1 --set flag-default=1
```

机读核验：

```bash
mkvmerge -J in.mkv | jq '.tracks[] | {id,type,codec,language:.properties.language,default:.properties.default_track}'
```

注意编号差异（documented）：`mkvpropedit --edit track:n` 从 1 开始，顺序同 `mkvmerge --identify`；`mkvextract`/`--identify` 的 track ID 从 0 开始。

次要 native 能力（不构成决定性差异）：
- `mkvextract in.mkv timestamps_v2 0:ts.txt` + `mkvmerge -o out.mkv --timestamps 0:ts.txt in.mkv`：Matroska 外部时间戳格式，可强制重定时；FFmpeg 无对应格式。
- `mkvmerge -o out.mkv --split parts-frames:137-258,548-1211 in.mkv`；`--generate-chapters interval:45s`。
- `mkvpropedit --add-track-statistics-tags`：就地补 BPS/DURATION/NUMBER_OF_BYTES 等统计标签。

## 低成本探针（unavailable，本轮未执行）

原因：本机无 `mkvmerge`/`mkvpropedit`；按只读约束不安装。装 `mkvtoolnix-cli` 后可直接执行，含断言：

```bash
P=/fast/scratch/trndsttr-media/probes/mkv; mkdir -p "$P"; cd "$P"
ffmpeg -v error -y -f lavfi -i testsrc2=s=320x180:r=25:d=2 \
  -f lavfi -i sine=f=440:d=2 -c:v libx264 -preset ultrafast -c:a aac -shortest in.mkv
cp in.mkv before.mkv; s0=$(stat -c%s in.mkv)
mkvpropedit in.mkv --edit info --set 'title=probe' --edit track:a1 --set language=zho
s1=$(stat -c%s in.mkv)
mkvmerge -J in.mkv | jq -e '[.tracks[].properties.language] | index("zho") != null'
mkvextract before.mkv tracks 0:before.h264
mkvextract in.mkv tracks 0:after.h264
cmp before.h264 after.h264 && echo "SIZE $s0 -> $s1"
```

期望：`mkvpropedit` 退出 0；`jq -e` 输出 true；`cmp` 相等（视频码流未被重封装）；size 仅差几十字节至几 KiB。若 `cmp` 不等，则“就地”对该输入不成立，应改用 `--parse-mode full` 复核；若退出 1，先读 warning（documented 退出码语义）。

## 风险 / 缺口 / 未决

- 就地写是破坏性的：CLI 选项表无 backup，脚本须先复制或快照（inference）；中断可能留下半改文件。
- 元数据变长时源码会搬移后续数据，超大文件并非恒定“秒级”；fast 模式依赖 meta seek，ffmpeg 产出的 MKV 是否总带 seek head **未验证**。
- 文档只声明 Matroska；WebM（Matroska 子集）行为未测，不能改 MP4 原子元数据。
- `mkvmerge` 默认写随机 Segment UID、当前日期、track statistics tags；可复现归档需 `--segment-uid`、`--no-date`、`--disable-track-statistics-tags`（documented）。
- 未测：中文 LanguageIETF 双写（`language` 会同步旧 Language 与 LanguageIETF，documented §5）、cover.jpg 附件、GB 级搬移耗时；Arch 包会落后上游（103 vs 104）。

## 来源（本会话已读）

1. https://mkvtoolnix.download/doc/mkvpropedit.html — 标题、§2 Description、§2 `--parse-mode`、§7 Exit codes（另用其 §3 edit selectors、§5 language handling、示例）。
2. https://codeberg.org/mbunkus/mkvtoolnix/raw/branch/main/NEWS.md — "Version 104.0 \"Chimera\" 2026-11-22"、v102 安全修复。
   辅助官方页：mkvextract.html §2.7；mkvmerge.html §2.16 `--timestamps`、§17 External timestamp files；`mkvmerge-identification-output-schema-v20.json`。
