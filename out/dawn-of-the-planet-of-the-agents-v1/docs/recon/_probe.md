# opdomp tool probe (recon-probe)

## 可调用的 opdomp_* 工具
会话中可用：`opdomp_models`、`opdomp_image`、`opdomp_3d`、`opdomp_asset`、`opdomp_audio`、`opdomp_cancel`、`opdomp_pipeline`、`opdomp_status`、`opdomp_upload`、`opdomp_video`。
本次实际调用并成功返回：`opdomp_models`（查询 `gpt-image-2.6-sunburst`，并查询 entitled image 列表）、`opdomp_image`（`dryRun: true`）。

## dryRun 结果摘要
- 调用参数：model=`gpt-image-2.6-sunburst`，prompt=`test`，aspectRatio=`16:9`，resolution=`4K`，quality=`high`，outputFormat=`png`，out=`out/dawn-probe-dryrun.png`，dryRun=`true`。
- 返回：`dryRun: true`，`model: gpt-image-2.6-sunburst`，`kind: image`，`route: /images/generations`，`uploads: []`。
- `body` 键：`model`、`prompt`、`quality`、`output_format`、`output`（含 `aspect_ratio`、`resolution`）。
- 无拒绝/报错；`16:9` + `4K` 命中该模型允许的 resolutionPairs。
- 未写入任何文件，未产生付费任务。

## 付费生成可行性
模型目录中出现 `gpt-image-2.6-sunburst`（entitled 列表包含它），且 dryRun 校验通过、无拒绝信息，因此从本会话发起付费生成在工具/权限层面是可行的。按规则未执行任何付费调用。
