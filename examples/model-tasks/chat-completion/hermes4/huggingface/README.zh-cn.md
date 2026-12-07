# Nous Hermes 4 聊天补全示例

本示例演示如何在 HuggingFace 驱动上使用 Nous Research 的旗舰助手模型 **Nous Hermes 4 405B** 运行 `chat-completion` 任务。

## 概览

该工作流执行非流式聊天补全:

1. **HuggingFace 驱动**: 默认驱动通过 `transformers` 加载模型,不会单独启动运行时。
2. **Hermes 4 405B**: `NousResearch/Hermes-4-405B` 是一款经过指令调优的 405B 密集聊天模型,以强可控性、良好遵循系统提示及推理行为见长。
3. **标准聊天格式**: 接收 `system` 提示和 `user` 提示,并以一整块形式返回完整响应。

## 准备工作

### 先决条件

- 已安装 model-compose 且在 `PATH` 中可用。
- **极高显存需求**: 全精度 405B 权重需要集群级主机 —— 最少双卡 H200,或等效多节点配置。单张消费级 GPU 无法加载。
- 原始权重需要数百 GB 的磁盘空间。

### 环境

1. 进入示例目录:
   ```bash
   cd examples/model-tasks/chat-completion/hermes4/huggingface
   ```

2. 首次运行时,`transformers` 会从 Hugging Face Hub 下载权重。托管部署时建议预先下载到缓存以减少冷启动时间。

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
         "user_prompt": "请草拟一份关于聚变能源的简要研究计划。"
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
     "user_prompt": "请草拟一份关于聚变能源的简要研究计划。"
   }'
   ```

## 组件详情

### Chat Completion 模型组件 (HuggingFace)
- **Type**: `model` 组件,`task: chat-completion`
- **Model**: `NousResearch/Hermes-4-405B`
- **参数量**: 约 405B 密集参数
- **许可证**: 请查阅 Hugging Face Hub 上的 Nous Research 模型卡
- **主要特性**: 强指令跟随、可控助手行为、以推理为导向的调优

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

为提高在双 GPU 主机上装载的可能性,可使用 bfloat16:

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

- **CUDA 显存不足**: 405B 模型无法在单张消费级 GPU 上运行。请使用多 GPU 主机(H200×2 或更大)、使用可用的量化权重,或先尝试更小的 Hermes 发布版本。
- **首次运行较慢**: 原始权重下载是主要耗时。生产环境请预先准备好缓存。
- **磁盘压力**: 模型缓存应当放在拥有数百 GB 可用空间的卷上。
