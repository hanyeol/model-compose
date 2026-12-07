# 图像嵌入示例 (SigLIP base)

本示例使用 Google 的 SigLIP (Sigmoid Loss for Language-Image Pre-training) base 模型 (patch16、分辨率 256) 在本地生成图像嵌入。借助 sigmoid 对损失与训练时更大的有效 batch,SigLIP 在同规模下的零样本分类与检索基准上普遍优于 CLIP。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 SigLIP base 的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~800MB) 需要网络连接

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

- **模型**: [google/siglip-base-patch16-256](https://huggingface.co/google/siglip-base-patch16-256)
- **架构**: `siglip` (ViT-B/16 图像塔 + 文本塔,共享 768 维潜空间)
- **输出维度**: 768
- **输入分辨率**: 256x256 (自动缩放)
- **许可证**: Apache-2.0

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 默认 L2 归一化的 768 维浮点数组 |

## 提示

- **图文匹配**: 必须与**同一** `google/siglip-base-patch16-256` 检查点生成的文本嵌入配对,计算余弦相似度即可获得零样本对齐分数。
- **SigLIP 与 CLIP 对比**: SigLIP 的 sigmoid 损失将 batch 与对分数解耦,固定温度已内置在模型中。无需在 batch 上做 softmax,原始余弦相似度即可直接解释。
- **更大变体**: 若需更高召回,可改用 `google/siglip-large-patch16-384` (1024 维,384x384) 或 `google/siglip2-base-patch16-224` (SigLIP 2 系列)。

## 故障排查

- **内存不足**: SigLIP base 很小。若仍出现 OOM,请检查同一 compose 文件是否共存其他组件。
- **首次请求较慢**: 首次下载权重 (~800MB) 并加载需要约一分钟,之后的请求会复用缓存。
- **同类对相似度偏低**: 请确认将 SigLIP 图像嵌入与来自同一检查点的 SigLIP *文本* 嵌入对比;跨模型嵌入互不兼容。
