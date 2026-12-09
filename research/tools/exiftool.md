# exiftool — TOOL 评估（trndsttr-media / 2026-12-09）

## 1. 身份、版本、精确调用
Perl 库 + 单文件 CLI，纯本地、无网络/认证/服务端。environment_observed：Arch 包 `perl-image-exiftool 13.55-1`；`exiftool -ver` → `13.55`；可执行文件实际为 `/usr/bin/vendor_perl/exiftool`（`/usr/bin/exiftool` 不存在），本机 PATH 含 `/usr/bin/vendor_perl`；Perl 5.044000。
documented：主页下载区 "Version 13.67 (8.0 MB) - Dec. 8, 2026"；history 页标注最新 production release 是 13.66（2026-12-06），13.67 未标 production；本机 13.55 为 2026-04-07 production release。即本机落后约 11 个版本段，Arch 包滞后约 8 个月。

读（目录 schema，原始机器值，避免 PrintConv 漂移）：
```
exiftool -j -n -G1 -api QuickTimeUTC=1 -r -ext mp4 -ext mov -ext jpg -ext png -ext webp \
  /fast/scratch/trndsttr-media/assets > catalog.json
```
写（隐私清理 + 溯源，保留 mtime）：
```
exiftool -all= -overwrite_original -P src.mp4 thumb.jpg
exiftool -overwrite_original -P -Title="..." -Artist="..." -Copyright="..." -Comment="..." src.mp4 thumb.jpg
```
写 MP4 时新建标签默认落 ItemList，其次 UserData，最后 Keys，并同时创建 QuickTime 与 XMP 两套；用 `-Keys:`/`-ItemList:` 组名可消除同名歧义（documented，TagNames/QuickTime.html 开头）。批处理常驻：`exiftool -stay_open True -@ -`，逐行喂参数、`-execute` 提交、`-stay_open False` 退出；与 `-csv`/`-json` 导入导出组合，可把整批资产当一张表读写。退出码 0/1/2（成功/有错/全部 `-if` 失败）。产物：catalog JSON/CSV + 就地修改的容器/图片。

## 2. 相对 FFmpeg n9.0.2 的唯一差异点
FFmpeg 的 mov/mp4 muxer 只有 `-movflags use_metadata_tags`（原文 "use mdta atom for metadata"）一条自定义键通道，且任何元数据写入都整体重封装（documented）。exiftool 的四条可观察增量：
1. **不重封装、载荷字节不变**地增删 MP4/MOV 标签：ItemList/UserData/Keys，含 AudioKeys/VideoKeys 轨道级键、多语言变体（`ItemList:Title-fra`）；`-api QuickTimeUTC=1` 处理 QuickTime 1904 时间基准。
2. **缩略图/封面写入面**：JPEG/PNG/WebP/AVIF/HEIC 的 EXIF/IPTC/XMP/GPS 读写（格式表 R/W），FFmpeg 无此写入接口（应用层无 EXIF IFD/GPS 标签订正；[INFERENCE]，由探针验证）。
3. **单进程批量表**：`-stay_open` + `-csv`/`-json` + `-if` + `-tagsFromFile`，`-fast2` 读时跳过 mdat；ffprobe 只能逐文件起进程且不可写。
4. **timed metadata**：`-ee` 解出 MOV/MP4/M2TS 内的 GPS 轨迹样本（主页明确列出）；ffprobe 只暴露 data stream，不解样本。
限制：写入仍复制整个文件（临时文件替换或原地覆盖），非 O(1)；`-overwrite_original` 原子替换但换 inode，`-overwrite_original_in_place` 保 inode/硬链接/扩展属性但更慢且非原子（documented）。MKV/WebM 只读（R），写需 mkvpropedit/ffmpeg。

## 3. 许可证与维护
documented：主页 License 段 "same terms as Perl itself"（Perl 5 即 Artistic-1.0-Perl OR GPL-1.0-or-later）。environment_observed：Arch 包元数据写 `Artistic-1.0-Perl OR GPL-3.0-or-later`，与上游表述不一致，以上游为准。
源码：https://github.com/exiftool/exiftool （主页 "ExifTool source code on GitHub" 官方链接；fetch 时 431 commits，2026-12-08 仍在发版）。

## 4. trndsttr 判定：optional
硬测试通过：本地 Perl CLI、无网络/认证、原生 JSON/CSV、退出码可枚举、无需任何客户端补丁——只消费其原生字段，非 schema 走私、非层级倒置。但不在上传关键路径：管线自身的重封装可用 `-map_metadata -1` 丢弃容器元数据，平台侧也会重建元数据；增量价值集中在缩略图/封面资产、归档母版原地修订、元数据审计、批量 CSV 表。若明确加入"缩略图/封面隐私清理"或"已发布母版原地标签修订"，升为 adopt。

## 5. 低成本经验探针（本项只允许 `exiftool -ver`，以下未执行）
```
cd /fast/scratch/trndsttr-media/probes
ffmpeg -v error -f lavfi -i testsrc2=s=320x240:r=10 -t 1 -c:v libx264 -pix_fmt yuv420p -movflags +faststart -y p.mp4
ffmpeg -v error -f lavfi -i color=c=red:s=64x64 -frames:v 1 -y t.jpg
v0=$(ffmpeg -v error -i p.mp4 -map 0:v -c copy -f md5 -); j0=$(ffmpeg -v error -i t.jpg -f md5 -)
exiftool -overwrite_original -P -QuickTime:GPSCoordinates="+39.9042+116.4074/" p.mp4
exiftool -overwrite_original -P -GPSLatitude=39.9042 -GPSLatitudeRef=N t.jpg
exiftool -j -n -api QuickTimeUTC=1 p.mp4 | jq -e '.GPSCoordinates|test("39.9042")'
exiftool -j -n t.jpg | jq -e '.GPSLatitude|tostring|test("39.9042")'
exiftool -overwrite_original -P -QuickTime:GPSCoordinates= -GPS:all= p.mp4 t.jpg
[ "$v0" = "$(ffmpeg -v error -i p.mp4 -map 0:v -c copy -f md5 -)" ] && echo VIDEO_PAYLOAD_UNCHANGED
[ "$j0" = "$(ffmpeg -v error -i t.jpg -f md5 -)" ] && echo JPEG_PIXELS_UNCHANGED
cp p.mp4 p2.mp4; i=$(stat -c %i p2.mp4); exiftool -overwrite_original_in_place -Comment=probe p2.mp4
[ "$i" = "$(stat -c %i p2.mp4)" ] && echo INODE_PRESERVED
exiftool -j -n p.mp4 | jq -e 'has("GPSCoordinates")|not'
```
预期断言：两条 jq 为真（GPS 可写可读）；删除后 `has(...)|not` 为真；`VIDEO_PAYLOAD_UNCHANGED`、`JPEG_PIXELS_UNCHANGED`、`INODE_PRESERVED` 均打印（标签变动不触碰编码载荷/像素，原地模式保 inode）。另加 `exiftool -a -G1 -s` 前后 diff，核查 `-all=` 对轨道级 Keys 的清除范围。

## 6. 主源（本会话已读）
1. https://exiftool.org/ — "License" 段（"same terms as Perl itself"）；"Supported File Types" 表：MP4/MOV、JPEG、PNG、WebP、AVIF、HEIC 为 R/W，MKA/MKV/MKS、WEBM 仅 R；"Download Version 13.67 … Dec. 8, 2026"；Known Problems 中 HEIC 修复条目。
2. https://exiftool.org/TagNames/QuickTime.html — 开头写入位置优先级与 QuickTime+XMP 双写；ItemList 表 `"©xyz" | GPSCoordinates | string`；Keys/AudioKeys/VideoKeys 的 Writable 列；QuickTimeUTC 说明。

## 7. 差距、矛盾、风险
- `-all=` 对 MP4 只保证 "Most top-level metadata is removed"（documented）→ 轨道级 Keys 可能残留，必须用 `-a -G1` diff 实证；未测。
- 本机 13.55 落后 13.66 production；若依赖新标签需上游 tarball/更新包，本次未安装。
- MKV/WebM 只读；该容器元数据须交由 mkvtoolnix/ffmpeg。
- 打包异常：仅 `/usr/bin/vendor_perl/exiftool`，裸 `exiftool` 因 PATH 才可用；CI/容器应固定绝对路径或上游安装。
- 混源素材时间：默认不转换 QuickTime 本地时间，`QuickTimeUTC=1` 假定 UTC，需按来源决定，否则时间戳偏移。
- 所有写入行为均为 documented；本地仅跑 `exiftool -ver`，无 empirically_tested。
