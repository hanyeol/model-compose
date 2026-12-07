# 图像嵌入示例 (CLIP ViT-B/32)

本示例使用 OpenAI 的 CLIP ViT-B/32 在本地生成图像嵌入。CLIP 的图像嵌入与文本嵌入共享同一潜空间,非常适合图文检索、零样本分类以及多模态索引等场景。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 CLIP ViT-B/32 的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~600MB) 需要网络连接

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

- **模型**: [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- **架构**: `clip` (ViT-B/32 图像塔 + 文本塔,共享 512 维潜空间)
- **输出维度**: 512
- **输入分辨率**: 224x224 (自动缩放)
- **许可证**: MIT

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 默认 L2 归一化的 512 维浮点数组 |

## 提示

- **图文匹配**: 将其与同一 `openai/clip-vit-base-patch32` 检查点生成的文本嵌入配对,计算余弦相似度即可得到零样本对齐分数。
- **更大变体**: 若需更高召回,可改用 `openai/clip-vit-large-patch14` (768 维) 或 `laion/CLIP-ViT-H-14-laion2B-s32B-b79K` (1024 维)。
- **归一化**: 面向余弦相似度检索请保持 `normalize: true`;仅当需要原始 projection 激活值时才设为 `false`。

## 故障排查

- **内存不足**: CLIP B/32 很小。如仍出现 OOM,请检查同一 compose 文件中是否共存其他组件。
- **首次请求较慢**: 首次下载权重 (~600MB) 并加载需要约一分钟,之后的请求会复用缓存。
- **同类对的相似度偏低**: 请确认将 CLIP 图像嵌入与来自同一检查点的 CLIP *文本* 嵌入对比;跨模型嵌入互不兼容。
