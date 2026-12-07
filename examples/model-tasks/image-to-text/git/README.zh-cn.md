# 图像描述示例 (GIT)

本示例使用 Microsoft 的 GIT (Generative Image-to-text Transformer) 为图像生成描述,由 model-compose 内置的 image-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 GIT-base 的足够资源 (建议 4GB 以上 RAM,GPU 可选)
- 首次下载模型 (~700MB) 需要网络连接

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

- **模型**: [microsoft/git-base-coco](https://huggingface.co/microsoft/git-base-coco)
- **架构**: `git` (Generative Image-to-text Transformer,CLIP 风格图像编码器 + GPT 风格文本解码器)
- **参数量**: 约 170M
- **微调**: MS COCO caption
- **许可证**: MIT

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入图像 (JPEG、PNG 等) |
| `prompt` | text | 否 | 可选短提示;提供问题时也可做简单 VQA |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | GIT 生成的描述或简短答案 |

## 提示

- **描述风格**: GIT 在 COCO 上训练,生成的是简短、描述性的 caption (`"a dog running on a beach"`)。若需长文或风格化描述,请改用 BLIP-2 或多模态对话模型。
- **其他变体**: 可将 `microsoft/git-base-coco` 替换为 `microsoft/git-large-coco` (约 700M);对含大量文字的图像 (招牌、截图) 推荐 `microsoft/git-large-textcaps`。
- **VQA 模式**: 传入短 `prompt` (如 `"what color is the car"`);GIT 也有 VQAv2 微调版 (`microsoft/git-base-vqav2`)。
- **分辨率**: GIT 使用固定 CLIP 风格输入 (224x224);非常精细的场景可能会丢失细节。

## 故障排查

- **描述过于泛泛**: 改用 `git-large-coco` 检查点,或添加 prompt 引导生成。
- **首次请求较慢**: 首次下载权重 (~700MB) 并加载在常规硬件上通常不到一分钟,之后会复用缓存。
- **文字密集图像效果差**: 改用针对图像内文字调优的 `microsoft/git-large-textcaps`。
