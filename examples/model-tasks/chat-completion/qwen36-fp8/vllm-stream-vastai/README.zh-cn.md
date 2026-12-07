# Vast.ai 上的 Chat Completion 流式输出（vLLM, Qwen3.6-35B-A3B）

通过内置的 **vLLM** 驱动，在远程 [Vast.ai](https://vast.ai/) 的
**RTX PRO 6000**（Blackwell，96 GB）实例上运行 **Qwen3.6-35B-A3B** —
总参数 35B / 激活 3B 的 MoE（Mixture-of-Experts）模型，并以流式方式返回
token。Job 输出是文本流，客户端无需等待完整响应即可看到正在生成的 token。

## 概述

此示例组合了三个部分：

1. **`driver: vllm`** — 在远程 GPU 上用 vLLM 的 paged-attention 引擎加载
   Qwen3.6。与普通 HuggingFace 驱动相比，vLLM 的吞吐量高得多，并支持
   continuous batching 和 KV prefix caching。
2. **`runtime: vastai`** — 组件在 Vast.ai 实例上运行；首次请求时创建，
   空闲 `idle_timeout` 后停止。
3. **`streaming: true` + `${output as stream/text}`** — token 从模型产出后
   即通过 WebSocket 发出。

`reasoning_parser` 会剥离 Qwen3.6 的 `<think>…</think>` 片段，用户看到的
流中只有最终答案；如需保留原始推理轨迹，请删除该配置块。

## 先决条件

1. 已设置账单的 [Vast.ai](https://vast.ai/) 账号。
2. 在 Vast.ai 控制台中创建的**网络卷** —— **120 GB 或更大**。
   Qwen3.6-35B-A3B 的 bf16 权重约 70 GB；其余留给 pip 缓存、vLLM 的 torch
   inductor 缓存和 tokenizer 资产。请记下卷 ID。
3. 你的 [Vast.ai API 密钥](https://cloud.vast.ai/account/)。

## 环境配置

在此目录下创建 `.env` 文件（或在 shell 中导出变量）：

```bash
VASTAI_API_KEY=your-vastai-api-key
VASTAI_VOLUME_ID=your-volume-id
```

可选覆盖：

```bash
VASTAI_GPU_TYPE="RTX PRO 6000 WS"  # 默认值；必须与 cloud.vast.ai/create/ 的目录名完全一致
VASTAI_GPU_COUNT=1
VASTAI_CLOUD_TYPE=VERIFIED         # VERIFIED | DATACENTER | UNVERIFIED | ALL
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
   vLLM 会将 ~70 GB 权重下载到卷中，然后花 1–2 分钟进行引擎预热（CUDA
   graph 捕获、kernel 自动调优）—— 第一次请求的端到端预算大约 ~5–10 分钟。
   后续运行复用缓存权重和已预热的引擎，几秒内即可开始。
5. 模型生成的 token 通过 WS 连接实时流回。

最后一次请求 10 分钟后，实例自动停止（GPU 计费暂停）；卷和缓存权重保留，
下次请求时同一个实例在数秒内恢复。

## 输入 / 输出

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `system_prompt` | text | 否 | 设置助手行为的 system 消息 |
| `user_prompt` | text | 是 | 助手要响应的 user 轮次 |

Job 输出是文本流（`${output as stream/text}`），HTTP 响应按块逐步交付。

## vLLM 专属参数

`options:` 块调整的是**引擎本身**，而非单次请求采样：

| 选项 | 为何如此设置 |
|------|-------------|
| `dtype: bfloat16` | Qwen3.6 推荐精度；在 96 GB 下留有余量。 |
| `max_model_len: 32768` | 原生上下文为 262K，但每多 1K 上下文要消耗 ~0.6 GB 的 KV 缓存。在单张 96 GB GPU 上，32K 是实用上限；若要更长，需要降低 `gpu_memory_utilization` 或走多 GPU。 |
| `gpu_memory_utilization: 0.90` | vLLM 为 KV 缓存预分配一定比例的 VRAM。0.90 留出 OS/驱动余量；若想要更多并发序列可调到 0.95。 |
| `language_model_only: true` | Qwen3.6 带有视觉编码器，而本示例仅处理文本聊天；去掉视觉塔可节省 ~10 GB。 |
| `enable_expert_parallel: true` | 走 vLLM 的 MoE 专用调度路径。单 GPU 上 expert parallelism 本身意义不大，但专用代码路径仍比通用路径更快。 |
| `enable_prefix_caching: true` | 在共享提示前缀（相同的 system prompt、模板骨架）的请求之间复用 KV 块。对多轮/模板化工作负载收益显著。 |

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

Qwen3.6-35B-A3B 原生支持 262K token（可通过 YaRN 进一步扩展）。调大
`max_model_len` 的同时需要提升 Vast.ai 规格 —— 要么降低
`gpu_memory_utilization`（接受更少的并发序列），要么用 `gpu_count: 2+`
扩展到合适的 Vast.ai GPU 档位，并在 `options:` 中加上
`tensor_parallel_size: 2`。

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
- 由于 continuous batching + paged attention + prefix caching，vLLM 每次
  请求的 GPU 时间明显短于普通 HuggingFace 驱动，所以对高 QPS 负载 vLLM
  很快回本。冷启动场景下的主要成本仍是 ~30–90 秒的实例启动、首次 ~70 GB
  权重下载和 ~1–2 分钟的引擎预热。

## 参见

- `../huggingface-stream-vastai/` — 用普通 HuggingFace 驱动运行同款模型；
  更易调试，但高吞吐场景下更慢。
- `../vllm-stream/` — 在本地（不使用 Vast.ai）运行同款 vLLM 流式工作流。
- `../../../runtime/vastai-whisper/` — 用一个小（~1.6 GB）模型端到端验证
  Vast.ai 运行时流水线的最小示例。
