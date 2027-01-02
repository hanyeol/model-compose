# Image Similarity Analyzer 示例

本示例演示如何使用 model-compose 的 `image-similarity-analyzer` 组件,按空间区域将当前图像与参考图像进行比对,给出**形状**(已识别部件之间的 IoU)与**颜色**(对应像素的 CIE ΔE)两方面的评分。

## 概述

与 LPIPS、SSIM、CLIP 图像相似度等标量相似度不同,本组件返回**结构化的按区域报告**:总分,加上每个区域的包围盒、形状/颜色子分、两者的最小值(最终 region score)、指示哪里漂移的 advice,以及可选的按像素色差热点列表。配上两张图像的 depth map 时,报告还会加入每个区域的 depth 偏移;打开 `return_chart` 可以把可视化叠加图作为 PIL 图像一并返回。其目的是让 AI 循环(图像生成、3D 渲染、人工修饰)直接看到*哪一部分*偏离了目标,而不仅仅是偏离了*多少*。

本示例包含 6 个工作流:

1. **自动区域比对**:根据颜色将参考图像自动分割为多个区域,然后与当前图像逐区域打分。
2. **比对 + 色差热点**:在上述基础上追加按像素色差的最大簇排序列表。当漂移跨越区域边界,或部件被添加/删除时特别有用。
3. **全局对齐后比对**:检测两张图像之间的全局 scale/shift,将当前图像 warp 到参考后再打分。避免相机或画布漂移拉低形状得分。
4. **手动区域比对**:仅在用户自定义的多边形内打分。可选择用"部件"颜色与周围颜色区分,例如把头发从皮肤上分离出来。
5. **比对 + 按区域 depth 偏移**:把两个 `depth-estimation` 作业(分别处理两张图像)串进分析器。经过尺度对齐后每个自动区域获得 `depth_offset` %,正值表示该区域**向前突出于参考**,负值表示**向后凹陷**。用来抓出 2D 形状/颜色通过但实际是平板的 3D 渲染。
6. **比对 + Chart 叠加**:运行完整流程并把三张 PIL 图附在结果上 —— 分数地图(绿 = 合格,红 = 不合格)、热点热图、depth 热图(红 = 向前,蓝 = 向后)。适合作为视觉证据附在 AI 提示中,或用于快速浏览漂移情况。

## 分数定义

- **Shape score** = 参考部件与检测到的图像部件的 intersection-over-union,缩放到 0-100。
- **Color score** = 100 - 4 × 重叠像素的平均 ΔE,在 0 处 clipping。
- **Region score** = `min(shape, color)`。达到 `goal_score`(默认 90)时该区域标记为 passed。
- **Overall score** = 按像素占比平方根加权的区域分数平均。尽可能排除平整背景,避免总分被拉高。

90 只是作者给出的工作阈值,并非绝对标准。请按内容调整 `goal_score` 并相应理解 "passed"。

## 准备

### 先决条件

- model-compose 已安装并在 PATH 中

分析器的 native 驱动只依赖 `numpy` 和 `Pillow`。使用 depth 的两个工作流(`compare-with-depth`、`compare-to-charts`)在首次运行时会额外下载 `depth-anything/Depth-Anything-V2-Small-hf`(约 100 MB)用于 depth 估计。

### 设置

进入示例目录:
```bash
cd examples/media-processing/image-similarity-analyzer
```

## 运行方法

1. **启动服务:**
   ```bash
   model-compose up
   ```

   服务将启动:
   - API 端点: http://localhost:8080/api
   - Web UI: http://localhost:8081

2. **调用 API (auto-compare):**
   ```bash
   curl -X POST http://localhost:8080/api/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "auto-compare",
       "input": {
         "image": "https://example.com/current.png",
         "reference": "https://example.com/reference.png",
         "goal_score": 90
       }
     }'
   ```

## 输出结构

单次调用返回:
```json
{
  "overall_score": 77.4,
  "goal_score": 90,
  "width": 1280,
  "height": 720,
  "regions": [
    {
      "name": "bottom-center brown",
      "bounding_box": {"x": 294, "y": 1222, "width": 108, "height": 60},
      "area": 12345,
      "area_ratio": 0.022,
      "shape_score": 41.0,
      "color_score": 67.0,
      "score": 41.0,
      "point": {"x": 350, "y": 1252},
      "advice": ["right edge is 3px right", "too bright (+2.1)"],
      "color_offset": {"light": 2.1, "red": -0.3, "yellow": 1.4},
      "edge_offset":  {"left": -1.0, "right": 3.0, "top": 0.0, "bottom": 2.0},
      "is_plain_background": false,
      "passed": false
    }
  ]
}
```

`return_hotspots: true` 会在结果中追加按累计 ΔE 降序排列的 `hotspots` 数组。`align: true` 会追加 `alignment` 块,报告检测到的 scale/shift 以及是否超过"显著漂移"阈值(`off_limit`)。`return_mask: true` 会把每个区域的参考部件掩码(PIL L 模式)附上,检测到的图像部件掩码若存在则作为 `aligned_mask` 附上。

同时提供 `image_depth` 与 `reference_depth` 时,每个符合条件的区域会得到 `depth_offset`(以参考 depth 范围的百分比表示,+ 表示向前,− 表示向后),顶层结果还会追加 `depth_mean_abs_offset`。`compare-with-depth` 工作流已经串好了两个 `depth-estimation` 作业,使用者只需传 RGB 对:

```bash
curl -X POST http://localhost:8080/api/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "compare-with-depth",
    "input": {
      "image": "https://example.com/current.png",
      "reference": "https://example.com/reference.png"
    }
  }'
```

启用 `return_chart: true`(即 `compare-to-charts` 工作流)时,结果会挂上最多 1500 px 宽的 PIL `RGB` 图:

- `chart` —— 参考 | 当前 | 区域分数叠加(叠加层上写着每个区域的分数)。
- `hotspot_chart` —— 仅当同时开启 `return_hotspots`;ΔE 热图 + 带编号的排序框。
- `depth_chart` —— 仅当提供 depth map;像素级 depth 偏差热图 + 每区域 `±N%` 标签。

在后续作业中用 `as image;base64` / `as image;data-uri` 进行序列化,或直接送进 VLM 提示做"把红色区域重绘一遍"之类的指令。

## 注意

- 指定 `regions` 时,**两张图像必须已经是相同尺寸**。参考坐标系中的多边形在当前图像画布不同时没有意义。
- 自动区域基于**参考**图像的颜色超像素生成;当前图像像素按颜色+位置匹配到各参考区域。因此大幅相机位移会拉低形状分,即便部件本身正确。请打开 `align: true`,或接受相机漂移与部件漂移一起被测量的事实。
- 手动区域未提供 `part_colors` 时 shape score 未定义,此时 region score 等于 color score。

## 来源

评分算法移植自 [paseriINU/reference-score](https://github.com/paseriINU/reference-score) (MIT),保持了原实现的数学,因此这里输出的分数可与原项目结果直接比较。
