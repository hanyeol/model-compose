# 图像嵌入示例 (DINOv2 ViT-B/14)

本示例使用 Meta AI 的 DINOv2 ViT-B/14 在本地生成图像嵌入。DINOv2 是自监督视觉骨干,其特征在检索、聚类、分割探针、深度估计等下游任务上有很强迁移效果,且无需任何文本对齐。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 DINOv2 base 的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~350MB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传图像
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg"}'
   ```

## 组件说明

- **模型**: [facebook/dinov2-base](https://huggingface.co/facebook/dinov2-base)
- **架构**: `dinov2` (ViT-B/14,在 LVD-142M 上进行自监督蒸馏)
- **参数量**: 约 86M
- **输出维度**: 768 (CLS token 嵌入)
- **输入分辨率**: 224x224 (自动缩放 / 中心裁剪)
- **许可证**: Apache-2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 默认 L2 归一化的 768 维浮点数组 |

## 提示

- **DINOv2 vs CLIP**: DINOv2 没有文本塔。若用于纯视觉相似度 (近重复检索、视觉聚类、风格匹配) 请选它;若做图文跨模态检索,请使用同级 CLIP / SigLIP 示例。
- **池化选择**:
  - `cls` — CLS token 是强力的全局描述符 (默认)
  - `mean` / `max` — 对 patch tokens 聚合得到更密集的表示
- **其他变体**:
  - `facebook/dinov2-small` — 384 维,21M,速度快
  - `facebook/dinov2-large` — 1024 维,300M,质量最佳
  - `facebook/dinov2-giant` — 1536 维,1.1B
- **分辨率**: DINOv2 支持灵活输入尺寸;224~518 像素的近方形图像能让 patch 对齐保持良好。

## 故障排查

- **视觉上完全相同的图像相似度却很低**: 请确认两张图经过相同的预处理 / 池化;`cls` 与 `mean` 向量混用会破坏对比。
- **首次请求较慢**: 首次下载权重 (~350MB) 并加载不到一分钟,之后的请求会复用缓存。
- **想做图文检索**: DINOv2 无法与文本对齐;该场景请用 CLIP 或 SigLIP 嵌入。
