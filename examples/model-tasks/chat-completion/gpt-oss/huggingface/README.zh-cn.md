# 使用 gpt-oss-20b 的聊天补全（HuggingFace）

本示例通过 HuggingFace 驱动运行 OpenAI 的 **gpt-oss-20b**，来自 OpenAI `gpt-oss` 开放权重系列的聊天模型。

## 概述

1. **本地 OpenAI 开放权重模型**：通过 HuggingFace transformers 加载 `openai/gpt-oss-20b`。
2. **对话格式**：系统 + 用户提示，单块回复。
3. **无外部 API**：下载后完全本地运行。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- 推荐 **~40GB+ 显存** 的 GPU，可在 bfloat16/float16 下流畅推理；量化可降低需求。
- Python 环境自动管理。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/gpt-oss/huggingface
   ```

2. 在 HuggingFace 模型页接受相关许可条款，若为门控请设置 `HF_TOKEN`。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "你是一位乐于助人的 AI 助手。",
         "user_prompt": "请用通俗的语言解释量子计算。"
       }
     }'
   ```

   **使用 Web UI：** 打开 http://localhost:8081。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一位乐于助人的 AI 助手。",
     "user_prompt": "请用通俗的语言解释量子计算。"
   }'
   ```

## 组件详情

### 聊天补全模型组件

- **家族**：OpenAI `gpt-oss`（OpenAI 的开放权重聊天模型系列）。
- **仓库**：`openai/gpt-oss-20b`。
- **近似参数量**：约 20B 稠密参数。
- **显存**：bfloat16 下约 40GB；4bit 量化约 20-24GB。单张 H100 / A100（80GB）即可轻松支撑。
- **许可证**：OpenAI 开放权重许可证（商用条款请查看模型卡）。
- **亮点**：指令微调，遵循 OpenAI 聊天格式（system / user / assistant 角色）。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 定义助手行为的系统消息 |
| `user_prompt` | text | 是 | 用户消息 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **显存不足**：使用 bitsandbytes 4bit 加载或切换到更小的同系模型。
- **响应缓慢**：确认已安装 CUDA 版 PyTorch 并实际使用 GPU。
- **首次下载耗时长**：原始权重约 40GB。
