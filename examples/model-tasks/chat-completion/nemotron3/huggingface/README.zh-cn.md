# 使用 NVIDIA Nemotron 3 Super 120B 的聊天补全（FP8，HuggingFace）

本示例通过 HuggingFace 驱动运行 FP8 量化的大型 MoE 聊天模型 **NVIDIA Nemotron 3 Super 120B-A12B**。

> **需要较强硬件。** 即便在 FP8 下，120B / 12B 激活的 MoE 仍需要大量 GPU 显存，建议至少 1-2 张 H100/H200（80-141GB）级 GPU。

## 概述

1. **本地 Nemotron 3 Super**：通过 HuggingFace transformers 加载 `nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`。
2. **FP8 量化**：预量化的 FP8 检查点，在 Hopper 及更新架构 GPU 上相较 BF16 几乎不损失质量且显存更低。
3. **非流式聊天**：系统 + 用户提示，单块回复。

## 准备工作

### 前置条件

- 已安装 model-compose，并在 `PATH` 中可用。
- 推荐 **Hopper 级 GPU**（H100 / H200）以获得原生 FP8 计算；Ada Lovelace（L40S / RTX 6000 Ada）同样支持 FP8。
- 建议聚合 GPU 显存约 ~120GB+，很可能需要多 GPU 配置。
- 在 HuggingFace 页面接受 NVIDIA 模型许可并设置 `HF_TOKEN`（仓库通常门控）。

### 环境

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/chat-completion/nemotron3/huggingface
   ```

2. 导出 token：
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

- **家族**：NVIDIA Nemotron 3（Nemotron Super 层，第三代）。
- **仓库**：`nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-FP8`。
- **近似参数量**：总参数 120B，每 token 约 12B 激活（MoE）；FP8 量化。
- **显存**：聚合约 ~120GB+，在支持 FP8 的 Hopper 及以上 GPU 上效果最佳。
- **许可证**：NVIDIA Open Model License（门控，商用条款请查看模型卡）。
- **亮点**：原生 FP8，强推理与指令跟随，面向企业场景的对齐。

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

- **401 / 门控访问**：接受 NVIDIA 许可并设置 `HF_TOKEN`。
- **OOM**：增加 GPU、启用张量并行，或尝试更小的 Nemotron 层。
- **不支持 FP8**：你的 GPU 可能缺乏原生 FP8 支持；请升级到 Hopper 及以上，或使用 BF16 检查点。
