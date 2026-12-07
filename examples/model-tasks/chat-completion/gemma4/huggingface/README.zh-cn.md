# 使用 Gemma 4 的聊天补全（HuggingFace）

本示例使用 HuggingFace 驱动的内置 `chat-completion` 任务在本地运行谷歌的 **Gemma 4 E2B Instruct** 模型。

## 概述

1. **本地 Gemma 4 模型**：通过 HuggingFace transformers 加载 `google/gemma-4-E2B-it`。
2. **对话格式**：接收 `system` 和 `user` 提示，返回助手的完整回复。
3. **无外部 API**：首次下载模型后所有处理均在本地进行。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- 在 Gemma 4 模型卡上接受访问权限的 HuggingFace 账号（仓库已**门控**）。启动控制器前导出 `HF_TOKEN`。
- 强烈建议使用 GPU。E2B（有效 2B 激活）层在 bfloat16 下通常需要约 6-8GB 显存。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/gemma4/huggingface
   ```

2. 在 HuggingFace 上接受 Gemma 4 许可协议，然后：
   ```bash
   export HF_TOKEN=hf_xxx
   ```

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

   **使用 Web UI：** 打开 http://localhost:8081，填写提示，点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "你是一位乐于助人的 AI 助手。",
     "user_prompt": "请用通俗的语言解释量子计算。"
   }'
   ```

## 组件详情

### 聊天补全模型组件

- **家族**：Google Gemma 4（Gemma 开放模型系列的第四代）。
- **仓库**：`google/gemma-4-E2B-it`（指令微调）。
- **近似参数量**：每 token 约 2B 有效激活参数（E2B 层）。
- **显存**：bfloat16 下约 6-8GB，可装入单块消费级 GPU。
- **许可证**：Gemma 使用条款（门控，需在 HuggingFace 上接受）。
- **亮点**：强多语言支持，长上下文，工具调用原语，遵循 Gemma 安全策略。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 定义助手行为的系统消息 |
| `user_prompt` | text | 是 | 助手需要响应的用户消息 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 助手的完整响应 |

## 故障排查

- **模型下载时 401 / 访问被拒**：未接受 Gemma 许可协议，或缺失 `HF_TOKEN`。
- **显存不足**：降低精度或切换到更小的 Gemma 4 层。
- **首次运行很慢**：初始权重下载约数 GB。
