# ffprobe-vmaf 侦察报告（2026-12-09）

**裁决：reject（不新增依赖）；原生方法 adopt。**

## 0 身份
不存在名为 `ffprobe-vmaf` 的独立项目。该项 = `ffprobe`（流/容器事实）+ `libvmaf`（Netflix VMAF 感知评分）。二者均属基线 FFmpeg/ffprobe n9.0.2：`libvmaf` 滤镜已编译（`--enable-libvmaf`），独立 `vmaf` CLI 随包存在且被 ffmpeg 依赖（`pacman -Qi vmaf` → Required By: ffmpeg），零新增依赖。[environment_observed]

## 1 精确调用
ffprobe（已执行，秒级只读）：
```
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,bit_rate -of json INPUT.mp4
```
sample 实测：h264 / 1920x1080 / yuv420p / 30/1 / nb_frames 4246 / bit_rate 6871334。

VMAF 主路径（滤镜；首输入 distorted，第二 reference）[documented]：
```
ffmpeg -v error -i DIST -i REF -lavfi "[0:v]settb=AVTB,setpts=PTS-STARTPTS[m];[1:v]settb=AVTB,setpts=PTS-STARTPTS[r];[m][r]libvmaf=log_fmt=json:log_path=out.json" -f null -
```
产物 `out.json`：逐帧 + 汇总。`model=version=vmaf_v0.6.1` 为默认；v1 可 `model=path=/usr/share/model/vmaf_v1.0.16/vmaf_v1.0.16_3d0h.json`（`path=` 透传属 [INFERENCE]，未执行）。

独立 CLI（只吃 y4m/yuv，须先解码）：
```
vmaf -r ref.y4m -d dist.y4m --json -o out.json --model version=vmaf_v0.6.1 --threads 4
```

## 2 唯一 niche
**无。** 基线已覆盖多模型、`feature`、json/xml/csv/sub 日志、线程/子采样/池化。CLI 仅多 `--no_prediction`、`--frame_cnt`、`--frame_skip_ref/dist`、`--cpumask/--gpumask`，可分别由 `feature=`、`-frames:v`、`trim`、`-cpuflags` 等价，且多一步 y4m 转封装。第三方包装器只是聚合既有 ffmpeg 输出 → trndsttr 红旗 5，不采纳。

## 3 许可与维护
- BSD-2-Clause-Patent（pacman 元数据；README 记 2020-02-27 由 Apache-2.0 改为 BSD+Patent）。
- 源 https://github.com/Netflix/vmaf ；最新 tag `v3.2.1`（本会话 `git ls-remote --tags`）。
- 本机包 `vmaf 3.2.1-1`（Build 2026-09-19），`libvmaf.so.3.2.0`；但 `vmaf --version` 报 `3.2.0` —— 版本串不一致，引用以包/tag 为准。

## 4 trndsttr 判决
`reject`：硬测试（是否原样服务）不通过——无基线外可观察能力，采纳即同源重复件。原生组合 `adopt`：`ffprobe -of json` + `ffmpeg -lavfi libvmaf` 直接接入，不引入厂商 schema 适配。

## 5 低成本探针（未执行，仅语法验证）
先 `P=/fast/scratch/trndsttr-media/probes; mkdir -p $P`：
```
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=30:duration=2 -pix_fmt yuv420p -f yuv4mpegpipe $P/ref.y4m
ffmpeg -v error -f lavfi -i testsrc2=size=320x240:rate=30:duration=2 -pix_fmt yuv420p -c:v libx264 -crf 40 -f yuv4mpegpipe $P/dist.y4m
ffmpeg -v error -i $P/dist.y4m -i $P/ref.y4m -lavfi "[0:v]setpts=PTS-STARTPTS[m];[1:v]setpts=PTS-STARTPTS[r];[m][r]libvmaf=log_fmt=json:log_path=$P/probe.json" -f null -
jq -e '.pooled_metrics.vmaf.mean < 99' $P/probe.json
```
断言：退出 0；`frames`=60；失真均值<99；同源自比≥99.9。均属预期，非实测。

## 6 主源（本会话已读）
1. https://ffmpeg.org/ffmpeg-filters.html#libvmaf — §11.150：首输入 distorted、默认 `version=vmaf_v0.6.1`、`log_fmt` 含 json、选项全集；§11.151 `libvmaf_cuda` 需 `--enable-nonfree --enable-ffnvcodec --enable-libvmaf`。
2. https://raw.githubusercontent.com/Netflix/vmaf/master/resource/doc/models_v1.md — v1 模型在 `model/vmaf_v1.0.16/`，用 `--model path=...` 选择；HDR 模型要求 `-Denable_zimg=true`。

## 7 缺口/风险
- [unavailable] `libvmaf_cuda`：`Unknown filter 'libvmaf_cuda'` → GPU VMAF 缺失（构建选项）。
- [unavailable] HDR：`/usr/share/model/hdr_vmaf_v1.1.8` 不存在，`ldd libvmaf.so.3` 无 zimg → HDR-VMAF 不可用，与文档要求一致。
- v1 仅以文件模型存在（`vmaf_v1.0.16*`）；内建 `version=` 串未见 v1（strings 仅见 v0.6.x/b_v0.6.3 片段）。
- `nb_frames` 依赖容器索引；缺失需 `-count_frames`（全解，成本高）。
- VMAF 对分辨率/帧率/PTS 对齐敏感（文档强调 `PTS-STARTPTS`、bicubic 缩放）；管线须固定缩放/帧率，否则分数不可比。
