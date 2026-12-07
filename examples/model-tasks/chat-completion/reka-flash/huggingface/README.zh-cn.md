# Reka Flash 3 聊天补全示例

本示例演示如何在 HuggingFace 驱动上使用 Reka AI 的 21B 通用聊天模型 **Reka Flash 3** 运行 `chat-completion` 任务。

## 概览

该工作流执行非流式聊天补全:

1. **HuggingFace 驱动**: 默认驱动通过 `transformers` 加载模型,不会单独启动运行时。
2. **Reka Flash 3**: `RekaAI/reka-flash-3` 是约 21B 参数的指令调优模型,定位为快速通用助手,具备不错的多语言覆盖。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- 全精度大约需要 48GB 显存的 CUDA GPU(一张 48GB 卡或两张 24GB 卡)。使用低精度可降低该需求。
- 存储约 40GB 权重所需的磁盘空间。

### 环境

1. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/reka-flash/huggingface
   ```

2. 首次运行时,`transformers` 会将权重下载到 Hugging Face 缓存中。

## 运行方式

1. **启动服务:**
   ```bash
   model-compose up
   ```

2. **运行工作流:**

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "你是一个乐于助人的 AI 助手。",
         "user_prompt": "请给我三个周末徒步旅行的建议。"
       }
     }'
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入系统提示和用户提示
   - 点击 "Run Workflow" 按钮

   **使用 CLI:**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一个乐于助人的 AI 助手。",
     "user_prompt": "请给我三个周末徒步旅行的建议。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (HuggingFace)
- **Type**: `model` 组件,`task: chat-completion`
- **Model**: `RekaAI/reka-flash-3`
- **参数量**: 约 21B 密集参数
- **许可证**: 请查阅 Hugging Face Hub 上的 Reka AI 模型卡
- **主要特性**: 快速的通用助手、多语言支持,适合中端 GPU 配置

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|-----------|------|----------|-------------|
| `system_prompt` | text | 否 | 设定助手行为的系统消息 |
| `user_prompt` | text | 是 | 助手需要响应的用户轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|-------|------|-------------|
| `generated` | text | 作为单一字符串返回的完整助手响应 |

## 自定义

### 低精度加载

```yaml
component:
  options:
    torch_dtype: bfloat16
```

### 采样参数

```yaml
action:
  params:
    temperature: 0.7
    top_p: 0.95
    do_sample: true
```

## 故障排查

- **CUDA 显存不足**: 切换到 bfloat16,或使用量化版本(如可用),或在两张 GPU 之间分片。
- **首次运行较慢**: 首次启动时约下载 40GB 权重,后续运行将复用缓存。
- **分词器/聊天模板错误**: 请保持 `transformers` 为最新版本;Reka Flash 3 使用专用的聊天模板。
