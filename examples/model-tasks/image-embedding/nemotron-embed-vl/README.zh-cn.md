# 图像嵌入示例 (Llama Nemotron Embed VL 1B v2)

本示例使用 NVIDIA 的 Llama Nemotron Embed VL 1B v2 在本地生成图像嵌入。它是基于 Llama Nemotron 系列的紧凑型多模态嵌入模型,设计用于生成图像 / 文本共享嵌入,服务于跨模态检索与多模态 RAG。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 1B 多模态嵌入模型的足够资源 (建议 8GB 以上 RAM;为获得合理延迟,建议搭配 4GB 以上显存的 GPU)
- 首次下载模型 (~2GB) 需要网络连接

> 本示例设置 `trust_remote_code: true`,因为 Nemotron Embed VL 仓库内置加载多模态管线所需的自定义建模代码。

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

- **模型**: [nvidia/llama-nemotron-embed-vl-1b-v2](https://huggingface.co/nvidia/llama-nemotron-embed-vl-1b-v2)
- **系列**: Llama Nemotron Embed VL (多模态嵌入模型)
- **架构**: 通过 `architecture: auto` 自动解析;仓库要求 `trust_remote_code: true`
- **参数量**: 约 1B
- **适用场景**: 跨模态 (图像 <-> 文本) 检索、多模态 RAG 索引、共享嵌入空间内的视觉相似度搜索
- **许可证**: 请参阅 HuggingFace 模型卡 (NVIDIA Open Model License / 商用前请确认)

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json | 多模态嵌入向量 (`normalize: true` 时为 L2 归一化) |

## 提示

- **为何使用多模态嵌入模型**: 与 DINOv2 (仅视觉) 或纯文本编码器不同,Nemotron Embed VL 将图像与文本投影到共享空间,可以用文本查询检索图像集合,反之亦然。
- **与文本编码器配套**: 文本查询应使用同一 Nemotron Embed VL 管线的文本侧进行嵌入,而非换成别的模型 — 否则两个空间不对齐。
- **trust_remote_code**: 仓库内置自定义建模类,需要启用 `trust_remote_code: true`。请仅对可信仓库启用。
- **池化 / 归一化**: `pooling: cls` 与 `normalize: true` 是检索的标准默认值。对 patch tokens 做平均池化在密集任务上可能更好,但必须对索引与查询一致应用。
- **替代模型**:
  - `openai/clip-vit-base-patch32` / `large` — 经典 CLIP,研究广泛
  - `google/siglip-base-patch16-224` — 更强的 SigLIP 替代
  - `facebook/dinov2-base` — 仅视觉,无文本对齐

## 故障排查

- **出现 `trust_remote_code` 提示或错误**: 仓库要求执行自定义代码。启用前请确认你信任该来源。
- **图像 / 文本相似度不一致**: 请确保两种模态都走同一模型的图像与文本管线;与 CLIP 或其他嵌入器混用会导致向量空间不共享。
- **首次请求较慢**: 首次下载权重 (~2GB) 并加载不到一分钟,之后的请求会复用缓存。
