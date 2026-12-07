# Typed Decision D3 模型任务示例

本示例演示如何使用 vllm-sr 的 D3-mini 模型与 model-compose 内置的 typed-decision 任务，实现一次性类型化决策。针对调用方提供的模式中的每个问题，返回被选中的值以及各候选项的概率，且不生成任何自由格式文本。

## 概述

此工作流提供本地结构化决策功能：

1. **类型安全输出**：每个问题是 `noul`（是/否）、`choice`（N 个命名选项之一）或 `score`（有序评分刻度）之一，响应保证是模式中的值
2. **逐问题概率**：为每个候选项返回模型的校准概率，可用于置信度阈值和期望值计算
3. **无自由文本生成**：D3 的 joint schema head 在单次前向传播中对所有允许的选项评分；没有 JSON 生成、没有 chain-of-thought、不会幻觉出模式之外的选项
4. **请求时模式**：问题集、选项和指令在调用时提供，不烘焙在组件中
5. **图像原生**：可随状态附带可选图像，决策可同时看文本与像素
6. **本地模型执行**：CUDA（推荐）、MPS（Apple Silicon）和 CPU 上完全离线运行

## 准备工作

### 先决条件

- 已安装 model-compose 并在 PATH 中可用
- 受支持的硬件路径之一：
  - **Linux 上的 NVIDIA GPU** — 推荐。4.5B BF16 权重可轻松装入约 11 GB VRAM 的消费级 GPU（RTX 4090、L4、A10G）
  - **Apple Silicon (Darwin arm64)** — 可用于烟雾测试；吞吐低于 CUDA
  - **CPU** — 支持但较慢；用于模式验证与离线实验
- 足够磁盘空间用于 D3-mini 快照（约 9 GB）
- Python 3.10 或更新版本

### 为何选择 D3-mini

D3-mini 是基于 Qwen3.5-4B 与 0.33B 视觉编码器构建的 4.5B 多模态决策模型，针对文本与图像上的"从这些选项中选择"模式进行了微调：

**优势：**
- **占用更小**：BF16 下约 11 GB VRAM 即可装入单块消费级 GPU — 作为更重的生成模型前置的低成本门控决策很实用
- **类型安全输出**：joint schema head 仅对允许的选项 token 评分，原理上不可能产生模式之外的选项
- **无需解析**：响应已经是类型化字典 — 没有 JSON 语法强制或修复
- **单次前向传播**：状态与图像编码一次，所有问题一起作答；对同一状态回答 N 个问题的成本接近一个
- **校准概率**：针对选项 logits 的逐问题 softmax 提供可用于下游阈值的概率
- **三种问题形态**：`noul`（是/否）、`choice`（命名选项）和 `score`（有序级别）覆盖大多数分类模式，无需提示工程

**权衡：**
- **Trust Remote Code**：D3-mini 的实现随 HuggingFace 仓库一起分发；驱动加载时传入 `trust_remote_code=True`
- **Transformers 版本固定**：模型卡严格固定 `transformers==5.17.0`。virtualenv 运行时会处理这一点，共享环境下可能需要独立 venv 以避免冲突
- **无原始 logits**：D3 的 API 仅返回概率；`return_logits` 不起作用
- **不应用 EXIF**：图像在读取时不应用 EXIF 旋转；若方向元数据重要，请先在上游旋转

### 环境配置

1. 导航到本示例目录：
   ```bash
   cd examples/model-tasks/typed-decision/d3
   ```

2. 无需额外环境配置 — D3-mini 检查点与依赖项自动管理。若需要使用令牌认证的 HuggingFace 会话，可设置 `HF_TOKEN`；公开权重无需令牌。

## 运行方法

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API（仅文本）：**
   ```bash
   # 支持消息分流：是否紧急、归属团队、1-5 严重度评分
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "The payment service is down for all customers.",
         "schema": {
           "urgent": {
             "type": "noul",
             "instructions": "Is this an urgent operational incident?",
             "criteria": {
               "true": "A production system is currently unavailable to real users.",
               "false": "Non-blocking issue, question, or feature request."
             }
           },
           "category": {
             "type": "choice",
             "instructions": "Which team owns this?",
             "criteria": {
               "payments": "Billing, checkout, or payment processing.",
               "infra": "Servers, deployment, or platform outages.",
               "product": "UX, feature behavior, or product feedback."
             }
           },
           "severity": {
             "type": "score",
             "instructions": "Rate business impact from 1 (trivial) to 5 (critical).",
             "criteria": [
               "trivial: cosmetic or single-user issue",
               "low: minor inconvenience for a few users",
               "medium: measurable revenue or productivity loss",
               "high: broad customer impact, some workaround exists",
               "critical: total outage with no workaround"
             ]
           }
         }
       }
     }'
   ```

   **使用 API（带图像）：**
   ```bash
   # 按内容对扫描文档页进行分类
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "text": "Classify this scanned page.",
         "image": "https://example.com/page.jpg",
         "schema": {
           "page_kind": {
             "type": "choice",
             "instructions": "What is on this page?",
             "criteria": {
               "photograph": "A full-bleed photo of a person, place, or object.",
               "diagram": "A technical diagram, chart, or schematic.",
               "text": "Mostly paragraphs or tables of printed text.",
               "mixed": "A mix of text and figures with neither dominant."
             }
           }
         }
       }
     }'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 在 `text` 中填写要判断的状态
   - 可选择附加 `image`
   - 在 `schema` 中填写逐问题映射（JSON 对象）
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{
     "text": "The payment service is down for all customers.",
     "schema": {
       "urgent": {"type": "noul", "instructions": "Urgent incident?"},
       "category": {"type": "choice", "instructions": "Which team owns this?", "criteria": {"payments": "", "infra": "", "product": ""}},
       "severity": {"type": "score", "instructions": "Impact 1-5.", "criteria": ["trivial", "low", "medium", "high", "critical"]}
     }
   }'
   ```

## 组件详情

### Typed Decision 模型组件（默认）
- **类型**：带 typed-decision 任务的模型组件
- **目的**：本地一次性类型化决策，附带校准的候选概率
- **模型**：vllm-sr/d3-mini（通过 `trust_remote_code=True` 加载）
- **族**：d3
- **功能**：
  - 通过 `huggingface_hub` 自动下载快照
  - 转发到组件 `device` 设置的设备放置（`auto`、`cuda`、`mps`、`cpu`）
  - 若设置 `precision`，在加载时作为 `torch_dtype` 传入
  - 针对 `noul`、`choice` 和 `score` 问题类型的逐选项概率
  - 支持随状态附带可选图像

### 模型信息：D3-mini
- **开发者**：vllm-sr
- **基座**：Qwen3.5-4B 配 0.33B 视觉编码器与为类型化决策训练的 joint schema head
- **参数量**：4.54B
- **流水线标签**：`image-text-to-text`
- **模态**：文本（状态）加可选图像；底层模型也支持视频，但当前任务表面仅接入图像
- **能力**：`noul`（是/否）、`choice`（命名选项）、`score`（有序级别）
- **许可**：Apache-2.0

## 工作流详情

### "Typed Decision (D3)" 工作流（默认）

**说明**：从状态（含可选图像）与逐问题模式进行一次性类型化决策；返回每个问题被选中的值与各候选项的概率，不生成任何自由格式文本。

#### 作业流程

本示例使用没有显式作业的简化单组件配置。

```mermaid
graph TD
    %% Default job (implicit)
    J1((Default<br/>job))

    %% Component
    C1[D3 Typed Decision Model<br/>component]

    %% Job to component connections
    J1 -.-> C1
    C1 -.-> |decision + probabilities| J1

    %% Input/Output
    Input((Input)) --> J1
    J1 --> Output((Output))
```

#### 输入参数

| 参数 | 类型 | 必需 | 默认值 | 描述 |
|------|------|------|--------|------|
| `text` | text | 是 | - | 模型要判断的状态（非结构化文本）。 |
| `image` | image | 否 | - | 可选图像，随状态一起传入；当 `text` 为列表时，可按状态分组传入图像列表。 |
| `schema` | json | 是 | - | 问题 ID 到逐问题规格的映射：`{type: noul, instructions, criteria?: {true?, false?}}`、`{type: choice, instructions, criteria: {name: description, ...}}` 或 `{type: score, instructions, criteria: [level1, level2, ...]}`。 |

#### 输出格式

| 字段 | 类型 | 描述 |
|------|------|------|
| `decision` | json | 每个问题被选中的值。 |
| `fields` | json | 当 `return_probabilities` 开启时填充的逐问题详情（`fields[qid].scores`）。 |

示例响应体：

```json
{
  "decision": {"urgent": true, "category": "infra", "severity": "high"},
  "fields": {
    "urgent": {"scores": {"yes": 0.94, "no": 0.06}},
    "category": {"scores": {"payments": 0.31, "infra": 0.58, "product": 0.11}},
    "severity": {"scores": {"trivial": 0.01, "low": 0.03, "medium": 0.09, "high": 0.63, "critical": 0.24}}
  }
}
```

`decision` 中的值：
- `noul` 问题解析为布尔（`p(true) >= 0.5`，true 侧键也接受 `yes`/`no`）
- `choice` 问题解析为获胜选项名（D3 自身的 `answer` 字段）
- `score` 问题解析为获胜级别名（D3 自身的 `answer` 字段）

## 系统要求

### 最低要求
- **RAM**：16 GB 以上系统内存
- **VRAM**：单 GPU BF16 约 11 GB；GPU 更小可回退到 `device: cpu` 或 `device_map="auto"`，但延迟增加
- **磁盘空间**：D3-mini 快照约 9 GB
- **CPU**：现代多核处理器（用于分词与任何被卸载的层）
- **互联网**：仅首次检查点下载时需要

### 性能说明
- 状态与图像在单次请求中编码一次并被所有问题复用；延迟相对问题数呈次线性增长
- 单块 RTX 4090（BF16，最多 1.6 兆像素页面图像一张，3 个问题）上，单次请求延迟通常在一秒以内
- 上游参考服务器以 lock 串行化请求；在 model-compose 中运行可让工作流不受该瓶颈影响地批处理输入
- Apple Silicon 路径可用，但并非目标部署平台

## 自定义

### 固定设备

驱动将 `device` 转发给已加载的模型。`auto` 会选择最佳可用加速器；需要特定设备时请覆盖：

```yaml
component:
  device: cuda                           # 单 GPU；CUDA 不可用时报错
  # device: mps                          # Apple Silicon
  # device: cpu                          # 模式调试 / 离线验证
```

### 设置精度

若未设置 `precision`，D3-mini 使用模型默认 dtype 加载。需要在加载时选择特定 `torch_dtype` 时设置：

```yaml
component:
  precision: bfloat16                    # bfloat16 | float16 | float32
```

### 多状态批处理

当需要对相同模式做多个独立决策时，向 `text` 传入列表；驱动内部按次批处理（D3 每次前向传播处理一条 record）：

```yaml
component:
  action:
    text: ${input.texts}                 # 字符串列表
    schema: ${input.schema}
    batch_size: 1
```

保持组件的 `max_concurrent_count: 1` — D3-mini 在单 GPU 上并发请求间无法高效共享显存。

### 启用快速注意力路径

上游模型支持可选的 `flash-linear-attention` 内核（搭配 `causal_conv1d`）以加速线性注意力层。驱动不会代为安装；若在受支持的平台上需要加速，请自行添加：

```bash
pip install flash-linear-attention causal_conv1d
```

缺失时 D3 回退到纯 PyTorch 实现并输出警告。

## 故障排除

### 常见问题

1. **检查点下载缓慢**：首次运行拉取约 9 GB。后续运行复用 `~/.cache/huggingface` 下的 HuggingFace 缓存
2. **加载时内存不足**：4.5B BF16 需约 11 GB VRAM。GPU 内存紧张时切换到 `device: cpu` 做模式验证
3. **Transformers 版本冲突**：驱动固定 `transformers==5.17.0`。virtualenv 运行时会隔离；在 venv 外运行请重装 `transformers` 以匹配
4. **带 EXIF 旋转的图像显示为侧向**：D3 读取图像时不应用 EXIF 方向；若方向元数据重要，请在上游先旋转

### 性能优化

- **GPU 放置**：在足够的 GPU 上，固定 `device: cuda` 以避免 device-map 开销
- **请求并发**：保持 `max_concurrent_count: 1` — 模型在单设备上是延迟与显存受限
- **问题描述**：更清晰、更有区分度的选项描述能带来更自信的概率
- **问题独立性**：D3 在共享前向传播中对每个问题独立评分。请在工作流中强制跨问题一致性，而不是依赖模型之间的一致
