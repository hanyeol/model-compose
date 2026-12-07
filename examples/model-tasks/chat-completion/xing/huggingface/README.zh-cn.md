# 使用 Xing 4.0 的聊天完成示例（HuggingFace）

此示例使用 HuggingFace 驱动的内置 `chat-completion` 任务在本地运行 XingChen 的 **Xing 4.0 29B-A4B** 聊天模型。

## 概述

1. **本地 Xing 模型**：通过 HuggingFace transformers 加载 `XingChen-AGI/Xing4.0-29B-A4B`。
2. **自定义架构**：该仓库自带模型实现代码，因此配置中启用了 `trust_remote_code: true`。
3. **稀疏 MoE**：Xing 4.0 29B-A4B 是稀疏混合专家模型，每 token 激活约 4B 参数。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 `PATH` 中可用。
- HuggingFace 账户；Xing 4.0 开放下载，但模型卡可能要求同意 XingChen 社区条款。
- 推荐 GPU。29B 全量权重无法装入小显存 GPU，单 GPU 下在 bfloat16 下至少约需 24GB 显存，否则请使用量化或 tensor parallel。

### 关于 `trust_remote_code: true`

Xing 4.0 仓库通过随权重一同提供的 Python 文件定义 MoE 架构，而非仅依赖 HuggingFace transformers 内置架构。设置 `trust_remote_code: true` 可让加载器执行该代码，请仅对可信仓库启用。

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/xing/huggingface
   ```

2. 可选，导出 HuggingFace 令牌：
   ```bash
   export HF_TOKEN=hf_xxx
   ```

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **执行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "You are a helpful AI assistant.",
         "user_prompt": "Explain quantum computing in simple terms."
       }
     }'
   ```

   **使用 Web UI：**
   - 打开 http://localhost:8081，输入提示后点击 "Run Workflow"。

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "system_prompt": "You are a helpful AI assistant.",
     "user_prompt": "Explain quantum computing in simple terms."
   }'
   ```

## 组件详情

### 聊天完成模型组件

- **家族**：XingChen Xing 4.0 —— XingChen 聊天模型系列的第四代版本。
- **仓库**：`XingChen-AGI/Xing4.0-29B-A4B`（instruction-tuned，稀疏 MoE）。
- **参数规模**：总参数约 29B，每 token 激活约 4B。
- **显存需求**：若每次仅加载一组 expert，在 bfloat16 下单张 GPU 需约 24GB 显存；要达到满吞吐则建议多 GPU。
- **许可证**：XingChen 社区许可证（商业用途条款请查阅模型卡）。
- **主要特性**：激活参数成本低的稀疏 MoE、中英双语表现强、支持长上下文、具备 tool-use 能力。

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | 文本 | 否 | 设定助手行为的 system 消息 |
| `user_prompt` | 文本 | 是 | 助手需要回应的 user 轮次 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | 文本 | 完整的助手响应 |

## 故障排查

- **`trust_remote_code` 提示或报错**：配置中已启用 `trust_remote_code: true`，请确认未被覆盖关闭，且 transformers 版本足够新以兼容仓库自带代码。
- **显存不足**：启用 4-bit 量化、tensor parallel，或改用更小的 XingChen 档位。
- **首次运行较慢**：磁盘上约 29B 参数的 MoE 权重初始下载较大。
