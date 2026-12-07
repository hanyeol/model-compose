# Vast.ai 上的 Chat Completion 流式输出（HuggingFace, Qwen3.6-35B-A3B）

通过内置的 `huggingface` 驱动，在远程 [Vast.ai](https://vast.ai/) 的
**RTX PRO 6000**（Blackwell，96 GB）实例上运行 **Qwen3.6-35B-A3B** —
总参数 35B / 激活 3B 的 MoE（Mixture-of-Experts）模型，并以流式方式返回
token。Job 输出是文本流，客户端无需等待完整响应即可看到正在生成的 token。

## 概述

此示例组合了三个部分：

1. **`driver: huggingface`** — 在远程 GPU 上用 `transformers` 加载 Qwen3.6。
2. **`runtime: vastai`** — 组件在 Vast.ai 实例上运行；首次请求时创建，
   空闲 `idle_timeout` 后停止。
3. **`streaming: true` + `${output as stream/text}`** — token 从模型产出后
   即通过 WebSocket 发出。

`reasoning_parser` 会剥离 Qwen3.6 的 `<think>…</think>` 片段，用户看到的
流中只有最终答案；如需保留原始推理轨迹，请删除该配置块。

## 先决条件

1. 已设置账单的 [Vast.ai](https://vast.ai/) 账号。
2. 在 Vast.ai 控制台中创建的**网络卷** —— **120 GB 或更大**。
   Qwen3.6-35B-A3B 的 bf16 权重约 70 GB；其余留给 pip 缓存和 tokenizer
   资产。请记下卷 ID。
3. 你的 [Vast.ai API 密钥](https://cloud.vast.ai/account/)。

## 环境配置

在此目录下创建 `.env` 文件（或在 shell 中导出变量）：

```bash
VASTAI_API_KEY=your-vastai-api-key
VASTAI_VOLUME_ID=your-volume-id
```

可选覆盖：

```bash
VASTAI_GPU_TYPE="RTX PRO 6000"   # 默认值；必须与 cloud.vast.ai/create/ 的目录名完全一致
VASTAI_GPU_COUNT=1
VASTAI_CLOUD_TYPE=VERIFIED       # VERIFIED | DATACENTER | UNVERIFIED | ALL
```

## 如何运行

```bash
model-compose up

curl -N -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "system_prompt": "You are a helpful AI assistant.",
      "user_prompt": "Explain quantum computing in simple terms."
    }
  }'
```

`curl -N` 禁用客户端缓冲，token 一到达就会显示。http://localhost:8081
的 Web UI 也会随 token 到达逐步渲染。

首次请求时发生什么：

1. 销毁上一次会话遗留的、标签为 `mindor-<component>` 的孤立实例。
2. 在 Vast.ai 搜索匹配 `cloud_type` 的最便宜 RTX PRO 6000 报价并租用。
   进入 `running` 状态通常需要 ~30–90 秒。
3. 实例将 model-compose 安装到卷的 pip 缓存，并在 Vast 映射的主机端口
   上启动 IPC worker。
4. model-compose 通过 `ws://<public_ip>:<mapped_port>` 连接。首次运行时
   transformers 会将 ~70 GB 权重下载到卷中，根据区域的出口带宽可能需要
   数分钟。后续运行复用缓存的权重，可在数秒内加载完毕。
5. 模型生成的 token 通过 WS 连接实时流回。

最后一次请求 10 分钟后，实例自动停止（GPU 计费暂停）；卷和缓存权重保留，
下次请求时同一个实例在数秒内恢复。

## 输入 / 输出

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 设置助手行为的 system 消息 |
| `user_prompt` | text | 是 | 助手要响应的 user 轮次 |

Job 输出是文本流（`${output as stream/text}`），HTTP 响应按块逐步交付。

## 自定义

### 保留推理轨迹

删除 `reasoning_parser` 块即可流式返回包含 `<think>…</think>` 的原始输出。
Qwen3.6 默认进入 thinking 模式；如想要更简短、更快速的回答，请提供自定义
`chat_template`，或在 user 消息末尾追加 `/no_think` 指令。

### 采样

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

### 更长的上下文

Qwen3.6-35B-A3B 原生支持 262K token（可通过 YaRN 进一步扩展）。当你调大
`max_output_length` 并开始传入长输入时，请关注 VRAM —— 单张 RTX PRO 6000
（96 GB）在 bf16 下可以从容处理约 32K 上下文；超过之后要么启用 4-bit
量化，要么用 `gpu_count: 2+` 并切换到更高档的 Vast.ai GPU。

### 其他 GPU

把 `VASTAI_GPU_TYPE` 改成 https://cloud.vast.ai/create/ 列出的任一名称
（例如 `H100 SXM`、`H200`）。名称以空格分隔，并必须与目录完全一致。

## 清理

- `model-compose down` 会销毁实例。
- `model-compose stop` 保持实例已配置状态（仅暂停），下次 `start` 时数秒
  即可恢复。
- 网络卷 model-compose 从不触碰；不再需要时请在 Vast.ai 控制台手动删除。

## 成本概览

- RTX PRO 6000 verified 主机：运行时每小时大约 ~$0.70–1.20（取决于可用性；
  现货市场波动较大）。
- 120 GB 网络卷：按主机计价，通常每月几美元。
- 短对话（数百 token）每次请求的 GPU 时间不足一分钟，因此冷启动场景下的
  主要成本来自 ~30–90 秒的实例启动和首次 ~70 GB 权重下载。

## 参见

- `../huggingface/` — 在本地运行的非流式 HuggingFace 版本。
- `../vllm-stream/` — 使用 vLLM 驱动的同款流式工作流。
- `../../../runtime/vastai-whisper/` — 用一个小（~1.6 GB）模型端到端验证
  Vast.ai 运行时流水线的最小示例。
