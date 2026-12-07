# 零样本文本分类示例 (DeBERTa-v3)

本示例使用 MoritzLaurer 的 DeBERTa-v3-base 零样本 v2.0 检查点,将文本分类到调用方自定义的标签集合中。该模型基于自然语言推理 (NLI) 数据训练,因此无需微调即可将同一个检查点指向任意标签集。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 足够的系统资源来运行 DeBERTa-v3 base (建议 4GB 以上 RAM)
- 用于首次下载模型的网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "The food was cold and the service was rude."}}'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入要分类的文本
   - 点击 "Run Workflow" 按钮

   **使用 CLI:**
   ```bash
   model-compose run --input '{"text": "The food was cold and the service was rude."}'
   ```

## 组件说明

- **模型**: [MoritzLaurer/deberta-v3-base-zeroshot-v2.0](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v2.0)
- **底层架构**: DeBERTa-v3 base (约 184M 参数)
- **方法**: 基于 NLI 的零样本 — 将每个标签作为假设,对输入 (前提) 进行打分
- **标签**: 在 `model-compose.yml` 的 `labels` 中配置 — 修改该列表即可重新指定分类器
- **许可证**: MIT (模型), Apache-2.0 (训练数据组合)

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `predicted` | object | 形如 `{ "label": "...", "score": 0.0-1.0, "scores": [...] }`,每个标签一条记录 |

## 自定义标签

无需更改权重,只需替换 `model-compose.yml` 中的 `labels` 就能重定向分类器:

```yaml
component:
  labels: [ billing, shipping, returns, technical-support, other ]
```

零样本方案接受任意英文标签名,建议保持标签简短且语义上互相区分,以获得最佳效果。

## 提示

- **假设模板**: v2.0 检查点内部使用 `"This example is {label}."`。请让标签在该模板中读起来自然。
- **多标签场景**: 搭配 `return_probabilities: true`,可在每个分数上应用自定义阈值 (例如 0.5),用于检测单个输入同时命中多个标签的情况。
- **语言**: 基础模型以英文为主。如需多语言零样本,请改用 `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`。

## 故障排查

- **各标签分数接近**: 标签语义过于相近或过于抽象。请尝试更具体、更贴近使用场景的标签。
- **内存不足**: 切换到更小的 NLI 主干,例如 `MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`。
- **首次请求较慢**: 首次下载模型 (约 750MB) 并加载需要约一分钟,之后的请求会复用缓存。
