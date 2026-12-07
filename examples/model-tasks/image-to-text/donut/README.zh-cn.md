# 文档视觉问答示例 (Donut)

本示例使用 NAVER Clova 的 Donut (Document Understanding Transformer) DocVQA 微调检查点,回答关于文档图像的自然语言问题,由 model-compose 内置的 image-to-text 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 Donut 的足够资源 (建议 6GB 以上 RAM,GPU 可选)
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
     -F "input[image]=@/path/to/invoice.png" \
     -F "input[question]=What is the total amount due?"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传文档图像 (发票、收据、表单等)
   - 输入关于文档的 `question`
   - 点击 "Run Workflow"

## 组件说明

- **模型**: [naver-clova-ix/donut-base-finetuned-docvqa](https://huggingface.co/naver-clova-ix/donut-base-finetuned-docvqa)
- **架构**: `donut` (无 OCR 的视觉编码器 + BART 风格解码器,约 200M 参数)
- **方法**: 不依赖单独 OCR,端到端读取文档,解码器直接生成结构化答案
- **微调**: DocVQA (SP-DocVQA 基准)
- **许可证**: MIT

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 文档页图像 (JPEG、PNG 等) |
| `question` | text | 是 | 关于文档的自然语言问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | Donut 对该问题的答案 |

## 提示

- **精确提问**: Donut-DocVQA 以 `"What is the invoice date?"`、`"Who is the recipient?"` 等简短事实型问题训练,避免开放式问题。
- **答案范围**: 模型返回 span 风格的简短答案 (日期、金额、姓名),不会给出完整句子。
- **图像质量**: Donut 不依赖 OCR,因此扫描分辨率与对比度至关重要。印刷文档建议至少 150DPI 等效。
- **其他 Donut 变体**:
  - `naver-clova-ix/donut-base-finetuned-cord-v2` — 收据 (CORD 基准)
  - `naver-clova-ix/donut-base-finetuned-rvlcdip` — 文档类型分类

## 故障排查

- **答案乱答或为空**: 问题可能超出 DocVQA 分布,请改为简短事实型表述,或改用适配您领域的 Donut 微调检查点。
- **首次请求较慢**: 首次下载模型 (~800MB) 并加载需要约一分钟,之后的请求会复用缓存。
- **手写页面准确率低**: Donut 主要基于印刷文档训练;若有手写或混合输入,请考虑更大的多模态模型。
