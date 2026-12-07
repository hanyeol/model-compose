# Cohere Command A 聊天补全示例

本示例演示如何在 HuggingFace 驱动上使用 Cohere 开源权重企业助手 **Cohere Command A (03-2025)** 运行 `chat-completion` 任务。

> **许可证提示**: Command A 以 **CC-BY-NC-4.0**(非商业用途)协议发布。您可用于评估与实验,但该许可证下不允许生产/商业部署。

## 概览

该工作流执行非流式聊天补全:

1. **HuggingFace 驱动**: 默认驱动通过 `transformers` 加载模型,不会单独启动运行时。
2. **Command A**: `CohereLabs/c4ai-command-a-03-2025` 是 Cohere 针对企业 RAG、智能体式工具调用及多语言任务进行调优的助手模型。请注意 Hugging Face 组织名已从 **CohereForAI** 更名为 **CohereLabs**。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- 显存充足的 CUDA GPU。Command A 是较大的密集模型,推荐多 GPU 主机。
- 需对所拟使用场景同意 **CC-BY-NC-4.0** 许可证条款。

### 环境

1. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/command-a/huggingface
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
         "user_prompt": "请总结检索增强生成(RAG)的优势。"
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
     "user_prompt": "请总结检索增强生成(RAG)的优势。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (HuggingFace)
- **Type**: `model` 组件,`task: chat-completion`
- **Model**: `CohereLabs/c4ai-command-a-03-2025`
- **许可证**: **CC-BY-NC-4.0(仅非商业用途)**
- **主要特性**: 优秀的多语言覆盖、企业 RAG 与工具使用调优、长上下文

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
    temperature: 0.3
    top_p: 0.9
    do_sample: true
```

## 故障排查

- **CUDA 显存不足**: 降低精度(bfloat16/int8)、将模型切分到更多 GPU,或选择更小的 Cohere 发布版本。
- **找不到仓库**: 请务必使用 `CohereLabs/...` 路径,旧的 `CohereForAI/...` 组织名已废弃。
- **商业使用受限**: Command A 的 CC-BY-NC-4.0 许可证不允许商业使用。盈利产品请选择其他模型。
