# 使用 GLM-4.5 Air 的聊天补全（HuggingFace）

本示例通过 HuggingFace 驱动运行 Z.ai 的 **GLM-4.5-Air**，GLM-4.5 聊天模型家族的紧凑变体。

## 概述

1. **本地 GLM-4.5 模型**：通过 HuggingFace transformers 加载 `zai-org/GLM-4.5-Air`。
2. **对话格式**：系统 + 用户提示，非流式回复。
3. **无外部 API**：模型下载后本地运行。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- bfloat16 下 GLM-4.5-Air 推荐约 **~20-24GB+ 显存**；量化可进一步降低需求。
- Python 环境自动管理。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/glm/huggingface
   ```

2. 部分 GLM 版本为门控发布。若涉及，请在模型页接受许可并设置 `HF_TOKEN`。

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

- **家族**：Z.ai（原智谱 AI）GLM-4.5 系列。
- **仓库**：`zai-org/GLM-4.5-Air`。
- **近似参数量**："Air" 层是 GLM-4.5 家族的紧凑成员，参数量约为数十亿级别。
- **显存**：bfloat16 下约 20-24GB；可装入单张高端消费级或专业级 GPU。
- **许可证**：GLM 许可证（商用条款请查看模型卡）。
- **亮点**：出色的中英文表现，支持长上下文，支持工具调用。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 系统消息 |
| `user_prompt` | text | 是 | 用户消息 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **401 / 门控**：在 HuggingFace 上接受许可并设置 `HF_TOKEN`。
- **显存不足**：使用 4bit 量化或借助 accelerate 做卸载。
- **首次运行慢**：初始权重下载约数 GB。
