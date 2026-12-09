# remotion — TOOL 评估（2026-12-09）

**verdict: `optional`** — DOM/CSS 动效通道可用，但不进 CLI-first 核心面。

## 1. 调用面（documented）
版本 `4.0.549`（npm latest，2026-12-09；release v4.0.549，2026-12-07）。

```
npx remotion render <entry-point|serve-url>? <composition-id> <output-location>
npx remotion render src/index.ts Hello out/hello.mp4 \
  --props=props.json --codec=h264 --crf=18 --concurrency=4 --frames=0-299
```
输入 = TSX 入口（必须调 `registerRoot()`）+ JSON props（内联串或文件路径）+ `public/` 资源；输出 = mp4/webm/mkv/gif/ProRes/PNG 序列（`--sequence`）/纯音频（mp3、aac、wav）/静帧（`remotion still`）。`--codec` 白名单：`h264|h265|av1|vp8|vp9|mp3|aac|wav|prores|h264-mkv|h264-ts|gif`，默认 h264。
原生 API：`bundle()` → `selectComposition()` → `renderMedia({serveUrl, composition, codec, outputLocation, inputProps})`（`@remotion/renderer`）。辅助：`npx remotion compositions src/index.ts`；`npx remotion browser ensure`（Chrome Headless Shell 落到 `node_modules/.remotion/chrome-headless-shell/[version]/[platform]/`）。

## 2. 相对 FFmpeg n9.0.2 的唯一生态位（有）
**浏览器排版引擎的声明式 DOM/CSS 合成 + 帧可寻址 + JSON 数据参数化**：FFmpeg 的 drawtext 无盒模型，libass 只覆盖 ASS 字幕排版，libplacebo 是着色器管线；三者都没有 CSS flex/grid、Web 字体 shaping、DOM/SVG 语义。Remotion 用 Chromium 布局，`useCurrentFrame()`/`delayRender()` 变成帧确定的离屏抓帧，`--props` 让同一组件按数据逐条实例化；改 props 只改像素不改时长，`ffprobe` 可验证帧数/尺寸/fps。
**编码层无生态位**：走自带 `@remotion/compositor-*`（内含 ffmpeg/ffprobe/Rust 二进制），v4.0 起 `--ffmpeg-executable` 已移除，x265/svtav1/rav1e/NVENC 参数接不进来。故只应产出中间物（ProRes、PNG 序列），编码与 QA 交系统 FFmpeg。

## 3. trndsttr 硬测
- **不服务"任意资产→资产"契约**：入口必须是含 `registerRoot()` 的 TSX，回退路径固定 12 条（`src/index.ts` 等），先要有 npm 工程 + React + bundler。这是把仓库形状改成 vendor 的框架形状，不是 CLI 过滤器。
- 许可非 OSI：个人/≤3 人公司/非营利/评估期免费，超限需 Company License；Automators $0.01/render、$100/月起。LICENSE.md 明示 5.0 改条款 → 契约漂移。
- 遥测：服务端 CLI 仅传 `--license-key` 时上报，且仅成功渲染后发事件；CLI 默认非计费 dev 渲染（`--is-production` 才计费）；5.0 起 Automators 强制。离线可渲染，但需一次联网 `browser ensure`。
- 无需客户端补丁，也不反客为主 → 可作可选 consumable；若交付物只允许 FFmpeg 可达的纯 CLI 变换，降为 `reject`。

## 4. 本机观测（environment_observed）
`command -v remotion` → 空（无全局 CLI，只能 npx / `node_modules/.bin/remotion`）；`node --version` → `v24.23.0`（fnm）；`/usr/bin/chromium`、`ffmpeg n9.0.2` 存在。未安装包，未跑 fixture。

## 5. 低成本探针（未运行，需授权 lane）
```
mkdir -p /fast/scratch/trndsttr-media/probes/remotion-probe && cd $_
npm init -y && npm i remotion@4.0.549 @remotion/cli@4.0.549 react react-dom
npx remotion browser ensure
npx remotion compositions src/index.ts
npx remotion render src/index.ts Hello out/hello.mp4 --props=props.json --codec=h264 --frames=0-29
ffprobe -v error -count_frames -select_streams v:0 \
  -show_entries stream=width,height,nb_read_frames,r_frame_rate,codec_name -of json out/hello.mp4
```
断言：`compositions` 打印 `Hello`；输出 `codec_name=h264,width=320,height=240,nb_read_frames=30`；改 `props.json` 一字符重渲，首帧裁剪区 md5 变、时长不变；同帧 `remotion still` 两次 md5 相同（帧确定性）。

## 6. 风险/未决
未实测 Arch 系统库是否满足 headless-shell（用自有二进制，非 `/usr/bin/chromium`）；`--enable-multiprocess-on-linux` 自 v4.0.137 默认 true、v5.0 移除。5.0 许可/遥测未定稿（PR #3750）。编码参数面窄（无 svtav1/x265 直通、无 libvmaf）。Chrome 下载在 node_modules 内，重建即失效。

## 7. 来源（本会话核对）
1. https://www.remotion.dev/docs/cli/render — `--props`、`--codec`、`--frames`、`--license-key`、`--is-production` 节。
2. https://github.com/remotion-dev/remotion/blob/main/LICENSE.md — "Free License → Eligibility"。
补充：https://www.remotion.dev/pricing；GitHub API `repos/remotion-dev/remotion` = stars 78627、forks 6851、open_issues 210、pushed_at 2026-12-09T17:54:09Z、license `NOASSERTION`；npm 周下载 4,154,695（2026-12-02..08）。
