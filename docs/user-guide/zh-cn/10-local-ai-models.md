# 第10章：使用本地 AI 模型

本章介绍如何在 model-compose 中使用本地 AI 模型。

---

## 10.1 本地模型概述

### 什么是本地模型？

本地模型是直接在您的系统上运行的 AI 模型，无需外部 API。model-compose 支持各种驱动程序和模型格式，提供灵活的模型执行环境。

### 支持的模型驱动

model-compose 支持以下模型驱动：

| 驱动 | 描述 | 主要用例 |
|--------|-------------|-------------------|
| `huggingface` | HuggingFace transformers | 通用推理，最广泛的模型支持 |
| `unsloth` | Unsloth 优化模型 | 快速微调，内存高效训练 |
| `vllm` | vLLM 推理引擎 | 高性能 LLM 服务，生产部署 |
| `llamacpp` | llama.cpp 引擎 | CPU 推理，GGUF 格式，低资源环境 |
| `custom` | 自定义实现 | 特殊模型，自定义逻辑 |

### 支持的模型格式

支持各种模型格式：

| 格式 | 描述 | 兼容驱动 |
|--------|-------------|-------------------|
| `pytorch` | PyTorch 默认格式 (.bin, .pt) | huggingface, unsloth |
| `safetensors` | 安全张量存储格式 | huggingface, unsloth |
| `onnx` | 优化的跨平台格式 | custom |
| `gguf` | llama.cpp 量化格式 | llamacpp |
| `tensorrt` | NVIDIA TensorRT 优化 | custom |

### 本地模型的优缺点

**优点：**
- **节省成本**：无 API 调用费用
- **隐私**：数据不会离开您的系统
- **离线执行**：无需互联网连接
- **定制**：应用微调、LoRA 适配器
- **低延迟**：无网络延迟（取决于本地硬件）

**缺点：**
- **硬件要求**：需要 GPU 内存和计算能力
- **模型大小**：需要下载和存储大型模型文件
- **配置复杂性**：环境设置、依赖管理
- **性能限制**：大型模型需要高端 GPU

### 基本用法

**简单模型加载（HuggingFace）**
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  # 默认驱动是 huggingface
```

**指定驱动**
```yaml
component:
  type: model
  task: text-generation
  driver: unsloth  # 使用 Unsloth 驱动
  model: unsloth/llama-2-7b-bnb-4bit
```

**加载本地文件**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: local
    path: /path/to/model
    format: pytorch
```

**GGUF 格式**
```yaml
component:
  type: model
  task: text-generation
  driver: llamacpp
  model:
    provider: local
    path: /models/llama-2-7b-chat.Q4_K_M.gguf
    format: gguf
```

---

## 10.2 模型安装和设置

### 指定模型源

model-compose 可以通过两个提供者加载模型：

#### 1. HuggingFace Hub (provider: huggingface)

**简单方法（字符串）**
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  # 自动从 HuggingFace Hub 加载
```

**详细配置**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    revision: main                  # 分支或提交哈希
    filename: pytorch_model.bin     # 特定文件
    cache_dir: /custom/cache        # 缓存目录
    local_files_only: false         # 仅使用本地缓存
    token: ${env.HUGGINGFACE_TOKEN} # 私有模型令牌
```

**HuggingFace 配置字段：**
- `repository`：HuggingFace 模型仓库（必需）
- `revision`：模型版本或分支（默认：`main`）
- `filename`：仓库中的特定文件（可选）
- `cache_dir`：模型文件缓存目录（默认：`~/.cache/huggingface/`）
- `local_files_only`：仅使用本地缓存（默认：`false`）
- `token`：私有模型访问令牌（可选）

#### 2. 本地文件 (provider: local)

**简单方法（路径字符串）**
```yaml
component:
  type: model
  task: text-generation
  model: /path/to/model
  # 自动识别为本地路径
```

**详细配置**
```yaml
component:
  type: model
  task: text-generation
  model:
    provider: local
    path: /path/to/model
    format: pytorch  # pytorch, safetensors, onnx, gguf, tensorrt
```

**本地配置字段：**
- `path`：模型文件或目录路径（必需）
- `format`：模型文件格式（默认：`pytorch`）

**本地路径识别规则：**

以这些模式开头的字符串会自动识别为本地路径：
- 绝对路径：`/path/to/model`
- 相对路径：`./model`、`../model`
- 主目录：`~/models/model`
- Windows 驱动器：`C:\models\model`

其他的识别为 HuggingFace Hub 仓库：
- `meta-llama/Llama-2-7b-hf`
- `gpt2`
- `username/custom-model`

### HuggingFace 模型下载

模型在首次运行时自动下载，所需包会自动安装：

```yaml
component:
  type: model
  task: chat-completion
  model: meta-llama/Llama-2-7b-chat-hf
  # 首次运行时下载到 ~/.cache/huggingface/
```

手动下载：
```bash
# 使用 HuggingFace CLI 预下载
pip install huggingface-hub
huggingface-cli download meta-llama/Llama-2-7b-chat-hf
```

### 模型缓存位置

model-compose 从 HuggingFace Hub 以外的来源下载的模型文件都集中在 `~/.cache/mindor/models/<family>/` 下（例如 `sonic/`、`musetalk/`、`wav2lip/` 等）。上游包原本会下载到 `site-packages` 或当前目录的辅助权重也包含在内。

HuggingFace Hub 模型仍保存在标准 HuggingFace 缓存中（`~/.cache/huggingface/`，或 `HF_HOME` / `HF_HUB_CACHE` 指向的位置），与其他 HuggingFace 工具共享。

使用 `MINDOR_CACHE_HOME` 可迁移该目录（模型位于 `$MINDOR_CACHE_HOME/models/`）。

### 访问私有模型

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    token: ${env.HUGGINGFACE_TOKEN}
```

环境变量设置：
```bash
export HUGGINGFACE_TOKEN=hf_your_token_here
model-compose up
```

### 使用特定模型版本

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    revision: v1.0  # 特定标签
    # 或提交哈希：revision: a1b2c3d4
```

### 离线模式

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: gpt2
    local_files_only: true  # 仅从本地缓存加载
```

---

## 10.3 支持的任务类型

model-compose 支持以下任务类型：

| 任务 | 描述 | 主要用例 |
|------|-------------|-------------------|
| `text-generation` | 文本生成 | 故事写作、代码生成 |
| `chat-completion` | 对话补全 | 聊天机器人、助手 |
| `text-to-text` | seq2seq 文本变换 | 翻译、摘要、改写 |
| `text-classification` | 文本分类 | 情感分析、主题分类 |
| `text-embedding` | 文本嵌入 | 语义搜索、RAG |
| `text-reranking` | 查询-文档评分 | 在 RAG 流水线中对检索结果重排序 |
| `typed-decision` | 带逐候选项概率的类型化分类 | 路由、策略校验、结构化分诊 |
| `image-to-text` | 图像描述 | 图像描述、VQA |
| `image-text-to-text` | 多模态图像 + 文本生成 | 视觉推理、多模态对话 |
| `image-embedding` | 图像嵌入 | 视觉检索、图像去重、聚类 |
| `image-text-scoring` | 图像与文本的匹配评分 | CLIPScore 质量门控、文本排序、零样本分类 |
| `video-embedding` | 视频嵌入 | 语义视频检索、去重、聚类 |
| `video-text-scoring` | 视频与文本的匹配评分 | 文本到视频的质量门控、零样本视频分类、视频检索排序 |
| `image-generation` | 图像生成 | 文本到图像转换 |
| `image-upscaling` | 图像放大 | 分辨率增强 |
| `text-to-speech` | 文本转语音合成 | 语音生成、克隆、设计 |
| `speech-to-text` | 语音识别 | 转录、字幕 |
| `speaker-diarization` | 谁在什么时候说话 | 会议、访谈的逐说话人分段 |
| `voice-activity-detection` | 检测音频中的语音片段 | ASR 前的静音过滤、字幕分割 |
| `face-detection` | 人脸检测 | 在图像中定位人脸 |
| `pose-detection` | 姿态检测 | 关键点估计 |
| `hand-detection` | 手部检测 | 每只手 21 个关键点，含左右手标识 |
| `object-detection` | 目标检测 | 使用类别标签和边界框检测目标 |
| `image-segmentation` | 图像分割 | 生成分区二值掩码（自动模式或框提示模式） |
| `text-to-video` | 从文本生成视频 | 由提示词驱动的短视频片段 |
| `image-to-video` | 从图像生成视频 | 让静态图像动起来，可选由提示词引导 |
| `video-to-video` | 从源片段变换视频 | 用提示词重新风格化片段（AnimateDiff），或用输入的姿态/表情驱动参考角色（Wan-Animate） |
| `image-to-3d` | 单图 3D 网格生成 | 从参考图像生成带纹理的 GLB 资产 |
| `model-3d-rigging` | 为现有 3D 网格自动绑定骨骼 | 为静态 OBJ/FBX/GLB 生成骨架与蒙皮权重，并输出已绑定的 GLB |
| `face-embedding` | 人脸嵌入 | 人脸识别、比较 |
| `face-tracking` | 人脸追踪 | 在视频帧中追踪身份并归纳为时间码片段 |
| `face-emotion-classification` | 面部表情分类 | 为人脸裁剪图像分配情绪标签（愤怒、快乐、惊讶等）及各类别的概率分布 |
| `pose-tracking` | 姿态追踪 | 在视频帧中按轨迹追踪人物（姿态），并归纳为时间码片段 |
| `object-tracking` | 目标追踪 | 在视频帧中按轨迹追踪目标，并归纳为时间码片段 |
| `shot-boundary-detection` | 镜头边界检测 | 检测视频中的硬切换，返回每个镜头的起止时间码 |
| `music-generation` | 音乐生成 | 音频/音乐合成 |
| `music-source-separation` | 音乐源分离 | 将混音拆分为人声 / 鼓 / 贝斯 / 其他音轨 |
| `music-transcription` | 音乐转录 | 将音频录音转换为 MIDI 和音符事件 |
| `music-beat-tracking` | 音乐节拍跟踪 | 检测音乐录音中的节拍和强拍位置 |
| `music-pitch-estimation` | 音乐音高估计 | 估计单声部（monophonic）录音的逐帧基频（f0） |
| `talking-head` | 肖像到视频的对口型 | 用驱动音频让静态肖像动起来（身份合成） |
| `lip-sync` | 视频到视频的对口型 | 将人脸视频的嘴部运动重新同步到新的音轨 |
| `motion-generation` | 动作生成 | 从文本提示生成 3D 人体/人形动作序列 |

### 10.3.1 text-generation

基于提示生成文本。

```yaml
component:
  type: model
  task: text-generation
  model: HuggingFaceTB/SmolLM3-3B
  action:
    prompt: ${input.prompt as text}
    params:
      max_output_length: 32768
      temperature: 0.7
      top_p: 0.9
```

**关键参数：**
- `max_output_length`：生成的最大令牌数
- `temperature`：生成随机性（0.0~2.0，越低越确定）
- `top_p`：核采样阈值
- `top_k`：Top-K 采样
- `repetition_penalty`：重复惩罚（1.0~2.0）

### 10.3.2 chat-completion

处理对话消息。

```yaml
component:
  type: model
  task: chat-completion
  model: HuggingFaceTB/SmolLM3-3B
  action:
    messages:
      - role: system
        content: ${input.system_prompt}
      - role: user
        content: ${input.user_prompt}
    params:
      max_output_length: 2048
      temperature: 0.7
```

**消息格式：**
- `role`：`system`、`user`、`assistant`
- `content`：消息内容

**覆盖 chat 模板：**

在组件上设置 `chat_template` 可覆盖分词器默认的 Jinja 模板（适用于 `huggingface`、`vllm` 和 `llamacpp` 驱动）：

```yaml
component:
  type: model
  task: chat-completion
  model: HuggingFaceTB/SmolLM3-3B
  chat_template: |
    {%- for message in messages %}
    <|{{ message.role }}|>
    {{ message.content }}</s>
    {%- endfor %}
```

**工具调用：**

本地 chat-completion 模型可以被配置为调用组件上公开的工具。声明一个 `tools` 目录，以及描述工具调用在模型原始输出中出现位置与解码方式的 `tool_call_parser`。解析器从左到右扫描：未匹配到调用的外部文本在 `content` 中保留为 `text` 块，每个匹配到的调用则成为带有生成 `id` 的 `tool_call` 块。

支持三种 body 格式——选择与模型 chat 模板匹配的一种：

```yaml
component:
  type: model
  task: chat-completion
  model: Qwen/Qwen2.5-7B-Instruct
  tools:
    - name: get_weather
      description: 获取某个城市的当前天气。
      parameters:
        type: object
        properties:
          city: { type: string }
        required: [ city ]
  # Hermes / Qwen 2.5 / Qwen 3 主线：<tool_call>{json}</tool_call>
  tool_call_parser:
    start_tag: '<tool_call>'
    end_tag:   '</tool_call>'
```

三种支持的 body 格式：

- **`json`**（默认）—— 标记之间的 body 是一个 JSON 对象（或对象数组）。用于 Hermes 风格模板（Qwen 2.5 / Qwen 3 主线、Mistral `[TOOL_CALLS]`、Llama 3.1 `<|python_tag|>{...}`）。若字段名不是 `arguments`（例如 Llama 3.1 使用 `parameters`），用 `arguments_key` 指定。
- **`pythonic`** —— body 是 Python 调用表达式，例如 `get_weather(city="Seoul")` 或 `[a(x=1), b(y=2)]`。用于 Llama 3.2 pythonic 模板。
- **`xml`** —— body 是 XML 包装器，参数为重复的 `<key>value</key>` 对。用于 Qwen3-Coder 的 `<function=NAME><parameter=KEY>VALUE</parameter>...</function>` 模板。每个值先尝试按 JSON 解析，失败则保留原始字符串。

当名称和参数不是 JSON 字段，而是字面子串或围栏块时（例如 DeepSeek V3/R1），通过 `name_marker` 和/或 `arguments_marker` 指定提取位置：

```yaml
# DeepSeek V3 / R1：嵌套批次信封；名称为 body 字面值，参数在围栏 JSON 块中
tool_call_parser:
  batch_start_tag: '<｜tool_calls_begin｜>'
  batch_end_tag:   '<｜tool_calls_end｜>'
  start_tag:       '<｜tool_call_begin｜>'
  end_tag:         '<｜tool_call_end｜>'
  name_marker:
    prefix: 'function<｜tool_sep｜>'
    suffix: "\n"
  arguments_marker:
    prefix: "```json\n"
    suffix: "\n```"

# Qwen3-Coder：XML 包装器，每个参数为 <parameter=KEY>VALUE</parameter>
tool_call_parser:
  start_tag: '<tool_call>'
  end_tag:   '</tool_call>'
  format:    xml
  name_marker:
    prefix: '<function='
    suffix: '>'
  arguments_marker:
    key_prefix: '<parameter='
    key_suffix: '>'
    value_end:  '</parameter>'
```

格式错误的 body（无效 JSON、缺失键、未终止的 pythonic 调用、未终止的 XML 参数）会被保留为字面 `text` 块，以免单个坏输出吞没整段响应。完整字段参考见 [Compose 参考 → components → model](../../reference/compose/components/model.md)。

### 10.3.3 text-to-text

运行 seq2seq（encoder-decoder）变换，如翻译、摘要和改写。

```yaml
# 翻译（Helsinki-NLP）
component:
  type: model
  task: text-to-text
  driver: huggingface
  model: Helsinki-NLP/opus-mt-en-fr
  action:
    text: ${input.text as text}
```

```yaml
# 摘要（BART）
component:
  type: model
  task: text-to-text
  driver: huggingface
  architecture: bart
  model: facebook/bart-large-cnn
  action:
    text: ${input.document as text}
    params:
      max_output_length: 150
```

```yaml
# T5 系列（需要在输入文本中包含任务前缀）
component:
  type: model
  task: text-to-text
  driver: huggingface
  architecture: t5
  model: t5-base
  action:
    text: "summarize: ${input.document}"
```

**支持的架构：**
- `auto`（默认）：从模型自动推断
- `bart`：BART 系列 encoder-decoder 模型
- `t5`：T5 系列模型（需要在输入文本中携带任务前缀）

### 10.3.4 text-classification

将文本分类到类别中。

```yaml
component:
  type: model
  task: text-classification
  model: distilbert-base-uncased-finetuned-sst-2-english
  action:
    text: ${input.text as text}
    output:
      label: ${result.label}
      score: ${result.score}
```

### 10.3.5 text-embedding

将文本转换为高维向量。

```yaml
component:
  type: model
  task: text-embedding
  model: sentence-transformers/all-MiniLM-L6-v2
  action:
    text: ${input.text as text}
    output:
      embedding: ${result.embedding}
```

使用示例（RAG 系统）：
```yaml
workflow:
  title: Document Search
  jobs:
    - id: embed-query
      component: embedder
      input:
        text: ${input.query}
      output:
        query_vector: ${result.embedding}

    - id: search
      component: vector-store
      action: search
      input:
        vector: ${jobs.embed-query.output.query_vector}
        top_k: 5
```

### 10.3.6 text-reranking

使用 cross-encoder 对每个 (query, document) 对进行评分，并按相关性排序返回文档。这是典型检索流水线的第二阶段：先由向量库拉取宽粒度候选集，再由 reranker 精修最优结果。

```yaml
component:
  type: model
  task: text-reranking
  model: BAAI/bge-reranker-v2-m3
  action:
    query: ${input.query}
    documents: ${input.candidates}
    top_k: 5
```

**关键参数：**
- `query`：查询字符串。传入列表可一次运行多个独立的重排任务。
- `documents`：候选文档。可为字符串，或与 `document_field: <field>` 搭配使用的对象。
- `top_k`：每个查询仅保留前 K 个结果。
- `score_threshold`：丢弃分数低于此值的结果。
- `return_documents`：为 `false` 时结果仅包含 `index` 和 `score`。
- `batch_size`（默认 `32`）：对单个查询的候选列表，每次 forward pass 处理多少对 (query, document)。文档较长或 GPU 内存较小时请调低 —— 注意力内存按 `O(batch_size × length²)` 增长。与大多数任务的 `batch_size` 不同,它不会把多个重排任务合并执行,每个 (query, candidates) 调用都独立处理。

使用示例（RAG 重排阶段）：
```yaml
workflow:
  title: Reranked Document Search
  jobs:
    - id: embed-query
      component: embedder
      input:
        text: ${input.query}

    - id: retrieve
      component: vector-store
      action: search
      input:
        vector: ${jobs.embed-query.output}
        top_k: 50

    - id: rerank
      component: reranker
      input:
        query: ${input.query}
        candidates: ${jobs.retrieve.output}
        document_field: text
        top_k: 5
```

### 10.3.7 typed-decision

根据调用方提供的模式，为每个问题返回类型化答案，并附带逐候选项的概率。评分器直接读取答案 token 的 logits，因此输出保证是允许值之一 —— 没有自由格式生成、没有 JSON 解析。

**问题类型**（`schema` 中的每一项）：
- `noul` — 是/否。可选 `criteria: {true?: ..., false?: ...}` 用于细化两个选项的文本描述。
- `choice` — 从 N 个命名选项中选一个。`criteria` 是 `{name: description}` 映射。
- `score` — 按有序刻度打分。`criteria` 是级别描述的列表，索引 0 在前。结果是**期望级别**（浮点数），由跨级别的 softmax 平均得到。

支持四种系列（均使用 `driver: custom`）。每个组件挑选其中一个；如需组合，请运行多个组件。

```yaml
component:
  type: model
  task: typed-decision
  driver: custom
  family: laya                          # 'laya' | 'kev' | 'nimble' | 'clef'
  preset: multilingual                  # 仅 laya，可选：'english' | 'multilingual' | 'typed-decisions'
  action:
    text: ${input.text}
    schema: ${input.schema}
    return_probabilities: true
```

**关键参数：**
- `text`：评分器判断的非结构化文本。传入列表可一次评分多个输入。
- `schema`：问题 ID 到问题规范的映射。每个规范包含 `type: noul | choice | score`、`instructions`，以及（`noul` 除外的）`criteria`。
- `return_probabilities`：在 `fields[qid].scores` 中为每个问题返回逐候选项分数。
- `return_logits`：返回每个问题 softmax 前的原始 logits（`nimble` 和 `clef` 会在 API 层暴露 logits）。

**结果结构**：`{ decision: { qid: value }, fields?: { qid: { scores: {...} } } }`。`noul` 解析为布尔值，`choice` 解析为获胜选项名，`score` 解析为期望级别。

**系列：**

- `laya`（Convai Innovations，[示例](../../examples/model-tasks/typed-decision-laya)）— 基于 ModernBERT/mmBERT 的非自回归评分器，带 RLCD 训练的决策头。上游 `convaiinnovations/laya` 仓库将三个检查点作为子文件夹打包，`preset` 用于选择其中之一 —— `english`（ModernBERT-large，512-token 上下文，仓库根目录）、`multilingual`（mmBERT-base，100+ 语言，最多 1024 token —— 通过 `max_seq_length` 可扩展至 8192）或 `typed-decisions`（在四个 typed-decisions 工作流上微调）。若将 `model` 指向独立检查点，请将 `preset` 留空；若两者都省略，则回退到捆绑仓库 + `preset: multilingual` 组合。可在 CUDA、MPS（Apple Silicon）或 CPU 上运行。在 Linux+x86_64 上启用 `fast: true` 可使用 TileLang 融合 CUDA 内核。
- `kev`（Jared Palmer，[示例](../../examples/model-tasks/typed-decision-kev)）— LoRA 适配器、指针评分头与元数据的捆绑，架设在冻结的 Qwen3.5 基础模型之上（基础模型 ID 从检查点的 `head.pt` 读取，无需手动覆盖）。规格：0.8B / 4B / 9B。后端在 Apple Silicon 上自动选择 MLX，在 CUDA/CPU 上选择 Torch；`max_state_length` 与 `max_branch_length` 分别限制共享状态和每个问题分支的长度。
- `nimble`（Bespoke Labs，[示例](../../examples/model-tasks/typed-decision-nimble)）— 首次启动时将 LoRA 适配器合并到基础模型（默认 Qwen/Qwen3.5-9B），合并后的快照会被缓存。在 Apple Silicon 上需要 MLX，在 Linux 上需要支持 BF16 的 NVIDIA GPU；驱动会自动选择后端。
- `clef`（Cloudflare，[示例](../../examples/model-tasks/typed-decision-clef)）— 基于 Qwen3.8-27B 构建的 27B 多模态 joint-schema 决策模型。`joint_schema_model` 模块包含在 HF 仓库内；驱动将快照加入 `sys.path` 并通过 `load_release_model` 加载。可同时接受文本状态与图像、视频帧。BF16 推理需约 55 GB VRAM；可通过 `device: cuda | mps | cpu` 固定设备，或保留 `auto` 让 device-map 自动分流。

### 10.3.8 image-to-text

分析图像并生成文本。提供两种驱动：

- `huggingface`（默认）：使用 BLIP、GIT、Pix2Struct、Donut、Kosmos-2 等生成式模型进行图像描述。
- `custom`：通过 `family` 选择的非生成式专用模型。目前支持 `rapidocr`（光学字符识别）。

**使用 HuggingFace 生成图像描述：**

```yaml
component:
  type: model
  task: image-to-text
  model: Salesforce/blip-image-captioning-large
  architecture: blip
  action:
    image: ${input.image as image}
    prompt: ${input.prompt as text}
```

**支持的架构（HuggingFace）：**
- `blip`、`blip2`：图像描述
- `git`：生成式图像到文本
- `pix2struct`：文档 / UI 理解
- `donut`：文档理解 Transformer
- `kosmos2`：接地式多模态语言模型

**使用 RapidOCR 进行 OCR：**

```yaml
component:
  type: model
  task: image-to-text
  driver: custom
  family: rapidocr
  model: v6-small   # 根据语言选择 —— 见下方矩阵
  language: en      # ISO 639-1 / BCP 47 代码
  action:
    image: ${input.image as image}
    output:
      text: ${result}
```

`model` 是 PP-OCR 版本+规格组合的短名称。每个 model 捆绑的语言集不同：

| Model | 支持语言 |
|-------|---------|
| `v6-small`（默认）、`v6-tiny`、`v6-medium` | `en`、`zh`、`zh-CN` |
| `v5-mobile` | `en`、`zh`、`zh-CN`、`ko` |
| `v5-server` | 仅 `zh`、`zh-CN` |
| `v4-mobile` | `en`、`zh`、`zh-CN`、`ja`、`ko` |
| `v4-server` | 仅 `zh`、`zh-CN` |

`*-server` 模型只捆绑中文识别器 —— 其他语言请使用对应版本的 `*-mobile` 模型。

默认情况下 RapidOCR 以换行拼接的字符串形式返回识别文本，与 HuggingFace 描述输出格式一致。设置 `return_polygons: true` 后将返回 `{text, polygons: [{text, polygon, score}], width, height}` 结构，其中 `polygon` 列表采用 `{x, y}` 点格式，可直接传入 [`image-drawing`](../../reference/compose/components/image-drawing.md) 组件的 `points` 字段用于叠加绘制。

### 10.3.9 image-embedding

将图像编码为固定大小的向量，用于视觉相似度、图像去重和检索索引。

```yaml
component:
  type: model
  task: image-embedding
  driver: huggingface
  architecture: clip
  model: openai/clip-vit-base-patch32
  action:
    image: ${input.image as image}
    batch_size: 16
    params:
      normalize: true
```

**支持的架构：**
- `clip`：OpenAI CLIP — 通过 `get_image_features` 编码图像
- `siglip`：Google SigLIP — 通过 `get_image_features` 编码图像
- `dinov2`：Meta DINOv2 — 自监督编码器，使用 `params.pooling` 聚合
- `auto`：`AutoModel` 自动回退 — 若加载的模型公开 `get_image_features` 则走该路径，否则对 `last_hidden_state` 进行池化

CLIP 和 SigLIP 具有内置池化，因此 `params.pooling` 被忽略。DINOv2（以及 `auto` 加载了无投影头的模型时）通过 `params.pooling` 选择 `cls`（默认）、`mean` 或 `max`。

结果：每张图像返回一个向量（`List[float]`）。列表输入返回向量列表；异步流输入返回按序产出向量的异步迭代器。

### 10.3.10 image-text-scoring

以余弦相似度为图像与文本的语义匹配打分（密集分数，而非嵌入）。适用于生成图像的 CLIPScore 质量门控、候选文本排序，或以多个候选文本对一张图像进行打分的零样本分类。

```yaml
component:
  type: model
  task: image-text-scoring
  driver: huggingface
  architecture: clip
  model: openai/clip-vit-base-patch32
  action:
    image: ${input.image as image}
    text: ${input.prompt}
```

**支持的架构：**
- `clip`：OpenAI CLIP — 图像/文本联合投影，带 logit-scale 的 softmax
- `siglip`：Google SigLIP — 与 CLIP 相同形状；需搭配自身的 tokenizer/processor

**评分模式（由输入长度决定）：**
- `pairwise` — `len(image) == len(text)`。按对返回余弦（两者皆为 1 时为标量）。
- `texts_to_image` — 1 张图像 × N 个文本。沿文本轴返回余弦列表；`softmax` 对文本进行排序。
- `images_to_text` — N 张图像 × 1 个文本。沿图像轴返回余弦列表；`softmax` 对图像进行排序。

长度不匹配时抛出错误。开启 `params.return_logit` 可同时返回 softmax 前的 logit（余弦 × logit_scale）。`params.return_softmax`（默认开启）在成对数 ≥ 2 时附带概率。广播模式下 softmax 始终沿多侧轴归一化。

结果：每个评分任务返回包含 `cosine` 字段的 `ImageTextScore` 字典。列表 / 流输入时，外层形状与输入一致——每个任务一个结果。

### 10.3.11 video-embedding

将视频帧序列编码为单个固定大小的向量，适用于语义视频检索、去重或聚类。通常与 `video-frame-extractor` 搭配，先从源视频中采样帧。

```yaml
component:
  id: video-embed
  type: model
  task: video-embedding
  driver: huggingface
  architecture: xclip
  model: microsoft/xclip-base-patch32
  action:
    frames: ${input.frames}
    params:
      normalize: true
    output: ${result}
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `frames` | image / list | **必需** | 一个视频的帧、帧列表、逐视频帧批次的列表，或帧批次的流 |
| `batch_size` | int | `1` | 每批处理的视频数量 |
| `params.normalize` | bool | `true` | 对输出向量做 L2 归一化 |

**支持的架构：**
- `xclip`：Microsoft X-CLIP（视频-文本对比；如 `microsoft/xclip-base-patch32`）。
- `videomae`：VideoMAE 掩码自编码器（如 `MCG-NJU/videomae-base`）。
- `auto`：从加载的模型配置自动推断。

结果形态：

```json
[0.021, -0.114, 0.087, ...]
```

典型流水线：`video-frame-extractor` → `video-embedding` → `vector-store` 进行检索。

### 10.3.12 video-text-scoring

为视频（帧序列）与文本的语义匹配打分。X-CLIP 的 forward 会根据视频对文本嵌入进行条件化调整，**无法通过独立嵌入两侧来复现分数**——该任务直接调用完整的 forward。适用于文本到视频的质量门控、零样本视频分类，或视频检索排序。

```yaml
component:
  type: model
  task: video-text-scoring
  driver: huggingface
  architecture: xclip
  model: microsoft/xclip-base-patch32
  action:
    frames: ${input.frames}
    text: ${input.prompt}
```

**支持的架构：**
- `xclip`：Microsoft X-CLIP——带有视频条件化文本嵌入的视频-文本对比模型。

**评分模式（由输入长度决定）：**
- `pairwise` — `N videos == K texts`。每对一个余弦（单对时为标量）。
- `texts_to_video` — 1 个视频 × N 条文本。沿文本轴返回余弦列表；`softmax` 对文本进行排序。
- `videos_to_text` — N 个视频 × 1 条文本。沿视频轴返回余弦列表；`softmax` 对视频进行排序。

**输入形状：**
- 平铺帧列表 → 本任务中 1 个视频。
- 嵌套帧列表 → 将 N 个视频打包到 **一个任务** 中，通过一次 X-CLIP forward 计算 N × K 完整交叉矩阵。
- 帧批次的异步流 → 每个 tick 产生一个评分任务。

Collect 模式（平铺或嵌套）始终产出 1 个结果，因为所有视频都在一次 forward 中打包处理。开启 `params.return_logit` 可同时返回 softmax 前的 logit；`params.return_softmax`（默认开启）在成对数 ≥ 2 时附带概率。softmax 始终沿多侧轴归一化。

结果：每个评分任务返回包含 `cosine` 字段的 `VideoTextScore` 字典。

典型流水线：先用 `video-frame-extractor` 从源视频中采样帧，再把这些帧与提示词或候选文本列表一起传入 `video-text-scoring`。

### 10.3.13 image-generation

从文本提示生成图像。

```yaml
component:
  type: model
  task: image-generation
  architecture: flux
  model: black-forest-labs/FLUX.1-dev
  action:
    prompt: ${input.prompt as text}
    width: 1024
    height: 1024
    params:
      inference_steps: 50
```

**支持的架构：**
- `flux`：FLUX 模型
- `sdxl`：Stable Diffusion XL
- `hunyuan`：HunyuanDiT

**VAE 分块解码：**`huggingface` 驱动默认一次性解码整个 latent。如果在高分辨率下显存不足，可在组件上设置 `vae_tiling: true` 按分块解码；这样可以在较小的 GPU 上节省显存，但可能在分块边界留下淡淡的竖线或横线。

### 10.3.14 image-upscaling

增强图像分辨率。

```yaml
component:
  type: model
  task: image-upscaling
  architecture: real-esrgan
  model: RealESRGAN_x4plus
  action:
    image: ${input.image as image}
    params:
      scale: 4
```

**支持的架构：**
- `real-esrgan`：Real-ESRGAN
- `esrgan`：ESRGAN
- `swinir`：SwinIR
- `ldsr`：潜在扩散超分辨率
- `hat`：HAT（Hybrid Attention Transformer）— 仅支持 ONNX，不依赖 torch。Scale 和分块大小从 ONNX 图中自动读取。示例仓库：`MahoCommerce/Real_HAT_GAN_sharper-ONNX`（fp32，原生 4 倍）。HAT 在 fp16 中数值不稳定，Maho 导出在 CoreML 上无法运行 — Apple Silicon 请设置 `device: cpu`。

### 10.3.15 text-to-speech

从文本合成语音音频。此任务使用 `driver: custom`，通过 `family` 字段选择模型系列，通过动作的 `method` 字段选择生成方式。支持八个系列：`qwen`、`kokoro`、`chatterbox`、`luxtts`、`tada`、`cosyvoice`、`fireredtts3`、`supertonic`。

**可用方法：**

| 方法 | 描述 |
|------|------|
| `generate` | 使用预设语音合成，可选带风格控制 |
| `clone` | 从参考音频片段克隆语音 |
| `design` | 从自然语言描述创建新语音 |
| `edit` | 编辑现有音频（内容、语速、音调、音量） |

并非每个系列都实现所有方法 —— 请参见下方系列小节和[参考对照表](../reference/compose/components/model.md#text-to-speech)。

**公共 action 字段（所有系列）：**

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `method` | string | **必需** | 生成方式：`generate`、`clone`、`design`、`edit` |
| `text` | string/array | **必需** | 要合成的文本（或文本列表）；`edit` 会忽略 |
| `language` | string | `null` | 文本语言；用于按语言条件化的系列 |
| `seed` | int | `null` | 可复现生成的随机种子；不支持种子控制的驱动会忽略 |
| `batch_size` | int | `1` | 每批处理的输入文本数量 |

#### 系列：`qwen`

阿里 Qwen3-TTS。三种方法均可用；选择匹配方法的检查点。

推荐检查点：

| 模型 | 方法 | 描述 |
|------|------|------|
| `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | `generate` | 带风格控制的内置语音 |
| `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | `clone` | 从参考音频克隆语音 |
| `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` | `design` | 从描述设计语音 |

`generate` — 选择一个内置语音并可选添加风格指令：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | vivian}
    instructions: ${input.instructions | ""}
```

`clone` — 从一段简短参考片段复现目标语音：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-Base
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text as text}
    seed: ${input.seed | null}
    temperature: 0.7
    max_output_length: 2048
```

设置 `seed` 可使克隆结果可复现，`temperature`（及 `subtalker_temperature`）用于控制采样变化，`max_output_length` 用于限制生成长度，避免永不发出 EOS 的运行无限停滞。四项均为可选；省略时使用检查点自身配置的默认值。

`design` — 用自然语言描述所需语音：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: qwen
  model: Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
```

支持语言：英语、中文、日语、韩语、德语、法语、俄语、葡萄牙语、西班牙语、意大利语 —— 根据 `language` 的 ISO 639-1 前缀解析（例如 `ko`、`zh-CN`）。

#### 系列：`kokoro`

Kokoro TTS。轻量级、预设语音合成；仅支持 `generate`。

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: kokoro
  model: hexgrad/Kokoro-82M
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | af_heart}
    speed: ${input.speed | 1.0}
```

语音 ID 遵循 Kokoro 的 `<language><gender>_<name>` 约定（例如 `af_heart`、`af_bella`、`am_michael`、`bf_emma`）。支持语言：美式英语、英式英语、日语、普通话、西班牙语、法语、印地语、意大利语、巴西葡萄牙语。输出采样率：24 kHz。

#### 系列：`chatterbox`

Resemble AI Chatterbox。带表现力控制（`exaggeration`、`cfg_weight`、`temperature`）的预设合成和零样本克隆。

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: chatterbox
  model: ResembleAI/chatterbox
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    exaggeration: 0.6
    cfg_weight: 0.5
    temperature: 0.8
```

如要使用预设合成，将 `method` 切换为 `generate` 并去掉 `reference_audio`。建议参考音频长度：5 秒或以上。

#### 系列：`luxtts`

LuxTTS。带精细流匹配控制的零样本克隆；仅支持 `clone`。

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: luxtts
  model: BeaverAI/luxtts-v1
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    num_steps: 4
    guidance_scale: 3.0
    speed: 1.0
```

通过 `num_steps`（默认 `4`）和 `guidance_scale`（默认 `3.0`）在质量和速度之间权衡。输出采样率：48 kHz。在 CPU 上，线程数会自动限制。

#### 系列：`tada`

Hume TADA。零样本克隆；仅支持 `clone`。若省略 `reference_text`，TADA 会使用内置 ASR 转录参考片段 —— 仅支持英语。

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: tada
  model:
    repository: HumeAI/tada-v0.1
    allow_patterns: ["*.safetensors", "*.json", "*.txt", "*.bin", "*.model"]
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
```

分词器默认使用无门控的 `unsloth/Llama-3.2-1B` 镜像；如需覆盖，请在组件级设置 `tokenizer` 字段。输出采样率：24 kHz。由于 Apple Silicon 上流匹配不稳定，MPS 会回退到 CPU。

#### 系列：`cosyvoice`

FunAudioLLM CosyVoice / CosyVoice2 / CosyVoice3。AutoModel 工厂会检查模型目录内的 `cosyvoice{,2,3}.yaml` 来选择正确版本。

首次启动时运行时会从 GitHub 下载并安装上游的 `cosyvoice` 与 `matcha` 包（锁定 commit）。不需要 `git` CLI，但首次运行可能耗时较长。

`generate` — 在 `CosyVoice-300M-SFT` 上使用内置说话人，或在 v2/v3 上使用预注册的零样本说话人：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice-300M-SFT
  device: cuda:0
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice}
```

`clone` — 带转录时走零样本，无转录时走跨语种（任意语言的参考）：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice2-0.5B
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
```

`design` — 指令引导的语音设计（仅 CosyVoice2/3）：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: cosyvoice
  model: FunAudioLLM/CosyVoice2-0.5B
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
    reference_audio: ${input.reference_audio as audio}
```

仅 CUDA 生效的加速开关：`load_jit`、`load_trt`、`load_vllm`、`fp16`。在 CPU 上会被静默忽略。

#### 系列：`fireredtts3`

FireRedTeam FireRedTTS3。两个预设共享同一系列：

- `preset: base` — 仅克隆，带语言条件化。
- `preset: instruct` — 克隆，加语音设计与音频编辑。

首次启动时运行时会从 GitHub 下载并安装上游的 `fireredtts3` 包（锁定 commit）。

在 `base` 预设上进行 `clone`：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: base
  model: FireRedTeam/FireRedTTS3
  device: cuda:0
  action:
    method: clone
    text: ${input.text as text}
    reference_audio: ${input.reference_audio as audio}
    reference_text: ${input.reference_text | ""}
    language: ${input.language | en}
```

在 `instruct` 预设上进行 `design` —— 描述目标语音：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: instruct
  model: FireRedTeam/FireRedTTS3-Instruct
  device: cuda:0
  action:
    method: design
    text: ${input.text as text}
    instructions: ${input.instructions as text}
```

在 `instruct` 预设上进行 `edit` —— `text` 字段会被忽略；仅由指令改写音频：

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: fireredtts3
  preset: instruct
  model: FireRedTeam/FireRedTTS3-Instruct
  device: cuda:0
  action:
    method: edit
    reference_audio: ${input.reference_audio as audio}
    instructions: ${input.instructions as text}
    mode: ${input.mode | semantic}
```

编辑模式：`semantic` 用于自由格式的内容编辑，`acoustic` 用于诸如 `adjust the speed to 1.2` 之类的模板指令。两个预设的输出采样率均为 24 kHz。在 `base` 预设上调用 `design`/`edit` 会抛出运行时错误。

#### 系列：`supertonic`

Supertone Supertonic 3。基于 ONNX Runtime 的端上多语言 TTS，默认在 CPU 上运行（没有 CUDA/MPS 代码路径）。只支持 `generate`，提供 10 种内置声线和 31 种原生语言代码，以及用于其他输入的 `na` 回退。

```yaml
component:
  type: model
  task: text-to-speech
  driver: custom
  family: supertonic
  model:
    repository: supertone-oss-archive/supertonic-3
    revision: aafc6e32416a594460b32413efc49d7fe4ce6d46
  device: cpu
  action:
    method: generate
    text: ${input.text as text}
    voice: ${input.voice | F1}
    language: ${input.language | en}
    speed: ${input.speed | 1.05}
```

内置声线：`M1`-`M5`（男声）与 `F1`-`F5`（女声）。`voice` 值中含有路径分隔符或以 `.json` 结尾时，将作为 Voice Builder 导出文件加载。支持语言：阿拉伯语、保加利亚语、克罗地亚语、捷克语、丹麦语、荷兰语、英语、爱沙尼亚语、芬兰语、法语、德语、希腊语、印地语、匈牙利语、印度尼西亚语、意大利语、日语、韩语、拉脱维亚语、立陶宛语、波兰语、葡萄牙语、罗马尼亚语、俄语、斯洛伐克语、斯洛文尼亚语、西班牙语、瑞典语、土耳其语、乌克兰语、越南语。超出此集合的代码会被映射为 `na`，推理仍会继续执行。可选动作字段：`speed`（0.7-2.0）、`total_steps`（5-12，默认 8）、`max_chunk_length`、`silence_duration`。输出采样率：44.1 kHz，16-bit 单声道。

### 10.3.16 speech-to-text

将音频转录为文本，可选带逐段或逐词时间戳。支持 HuggingFace transformers 后端（Whisper 系列）以及若干 `custom` 系列（faster-whisper、crisper-whisper、fun-asr、vibevoice、tiny-asr）。

```yaml
component:
  id: transcriber
  type: model
  task: speech-to-text
  driver: custom
  family: faster-whisper
  model:
    provider: huggingface
    repository: Systran/faster-whisper-large-v3
  compute_type: float16
  action:
    audio: ${input.audio as audio}
    language: en
    return_timestamps: true
    timestamp_level: word
    output: ${result as json}
```

**公共 action 字段：**

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `audio` | audio | **必需** | 输入音频文件、音频列表或 async 流 |
| `language` | string | `null` | 语言代码（`en`、`ko` ...）；未设置时在支持处触发自动检测 |
| `return_timestamps` | bool | `false` | 在结果中包含逐段时间戳 |
| `timestamp_level` | string | `segment` | `segment` 或 `word`；`word` 级需要后端支持 |
| `time_offset` | time / list | `null` | 加到每段时间戳上的偏移；标量广播，列表按音频配对 |
| `batch_size` | int | `1` | 每批处理的音频数量 |
| `streaming` | bool | `false` | 增量发出转录 chunk |

各系列的专属 action 字段包括：`faster-whisper` 与 HuggingFace `whisper` 驱动的 Whisper 风格解码参数（`num_beams`、`temperature`、`no_speech_threshold`, ...）；`crisper-whisper` 的风格/热词控制（`mode`、`hotwords`、`longform_strategy`, ...）；`vibevoice` 的采样 / beam / 上下文旋钮（`temperature`、`top_p`、`num_beams`、`context_info`）。Fun-ASR 在组件上配置 VAD 与标点（`voice_activity_detection`、`punctuation`）。TinyASR 不暴露任何逐调用解码旋钮，语言包（`pack`）与 CPU 线程数（`threads`）在组件上固定，且不支持 `span`。

纯文本模式（默认）为每个输入返回一个字符串；带时间戳模式返回 `{ text, start_time, end_time }` 分段列表，当 `timestamp_level: word` 时还会附加 `words` 数组。

```json
[
  {
    "text": "Hello world",
    "start_time": 0.12,
    "end_time": 1.03,
    "words": [
      { "text": "Hello", "start_time": 0.12, "end_time": 0.44 },
      { "text": "world", "start_time": 0.46, "end_time": 1.03 }
    ]
  }
]
```

当 `streaming: true` 时，Whisper 系列后端会随解码进度以 token 级别流式输出 chunk —— `return_timestamps: false` 时是纯文本 chunk，开启时间戳时是带 `"type": "segment"` 的分段字典。VibeVoice 的流式检查点按 chunk 输出转录文本；离线检查点则将收集到的分段逐个重发（每个带 `"type": "segment"`），或在关闭时间戳时将整段转录作为单一字符串 chunk 输出。

#### 支持的系列

| 系列 | 后端 | 说明 |
|------|------|------|
| `faster-whisper` | [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | CTranslate2 Whisper 运行时；支持 beam search、VAD、分块长音频 |
| `crisper-whisper` | [nyralabs/crisperwhisper](https://pypi.org/project/crisperwhisper/) | 逐词精准的 Whisper 变体。优先选择 `ct2` fork，否则回退到 `transformers`。尺寸简称（`large`、`turbo`、`medium`、`small` 及 `*_pro`）会解析到 `nyralabs/CrisperWhisper2.0_<size>` |
| `fun-asr` | [FunAudioLLM/FunASR](https://github.com/modelscope/FunASR) | 以中文为主的多语言 ASR，可选 VAD 与标点阶段。默认模型：`FunAudioLLM/Fun-ASR-MLT-Nano-2512` |
| `vibevoice` | [microsoft/VibeVoice](https://github.com/microsoft/VibeVoice) | 流式和离线 ASR 检查点。默认：`microsoft/VibeVoice-ASR-Streaming-1.5B`。在 10 种语言中自动检测语言 |
| `tiny-asr` | [TelegramMessenger/TinyASR](https://huggingface.co/TelegramMessenger/TinyASR) | INT4 Zipformer ASR；仅 CPU，每个语言包 30–38 MiB，覆盖 74+ 语言。`pack` 指定语言包（如 `ko`、`en-ru-uk`）或本地 `.tzf.gz` 路径。内置 VAD、语种识别、标点与逐词时间戳 |

HuggingFace 的 `whisper` 驱动通过 `transformers` 运行原版 Whisper 检查点；当你需要 transformers 生态（LoRA 适配器、量化）而非 CT2 加速的 `faster-whisper` 时选它。

### 10.3.17 speaker-diarization

按说话人对音频文件分段，返回带起止时间和说话人标签的逐说话人语段。运行 `pyannote.audio` 说话人分割流水线。

```yaml
component:
  id: diarizer
  type: model
  task: speaker-diarization
  driver: custom
  family: pyannote
  model:
    provider: huggingface
    repository: pyannote/speaker-diarization-3.1
    token: ${env.HUGGINGFACE_TOKEN}
  action:
    audio: ${input.audio as audio}
    min_speaker_count: 2
    max_speaker_count: 4
    params:
      min_segment_duration: 250ms
      merge_gap: 500ms
    output: ${result as json}
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `audio` | audio | **必需** | 输入音频文件、音频列表或 async 流 |
| `speaker_count` | int | `null` | 已知的精确说话人数量 |
| `min_speaker_count` | int | `null` | 考虑的说话人数量下限 |
| `max_speaker_count` | int | `null` | 考虑的说话人数量上限 |
| `batch_size` | int | `1` | 每批处理的音频数量 |
| `streaming` | bool | `false` | 以 async iterator 输出语段（伪流式：流水线需要先接收整段音频） |
| `params.min_segment_duration` | duration | `"0s"` | 丢弃短于此值的语段 |
| `params.merge_gap` | duration | `"0s"` | 在此间隔内合并同一说话人的相邻语段 |

Duration 字段接受 `"250ms"`、`"0.5s"` 或纯数字（秒）格式。

结果形态（按 `start_time` 排序、包含 `segments` 数组的逐音频 dict）：

```json
{
  "segments": [
    { "speaker": "SPEAKER_00", "start_time": 0.48,  "end_time": 3.72,  "confidence": 1.0 },
    { "speaker": "SPEAKER_01", "start_time": 3.90,  "end_time": 7.16,  "confidence": 1.0 },
    { "speaker": "SPEAKER_00", "start_time": 7.44,  "end_time": 12.02, "confidence": 1.0 }
  ]
}
```

`confidence` 固定为 `1.0` —— pyannote 不暴露逐语段置信度。pyannote 的说话人分割并非真正可流式：`streaming: true` 时会将相同的语段逐个重发以维持 `AsyncIterator` 契约，每个 chunk 在语段字段之外还带有 `"type": "segment"`。

默认的 `pyannote/speaker-diarization-3.1` 检查点在 HuggingFace 上受门控。请接受许可，并通过 `model.token`（或 `${env.HUGGINGFACE_TOKEN}`）传入访问令牌。

#### 支持的系列

| 系列 | 后端 | 说明 |
|------|------|------|
| `pyannote` | [pyannote/pyannote-audio](https://github.com/pyannote/pyannote-audio) | 运行任意 `pyannote.audio` 分割流水线；需要接受 HuggingFace 许可 |

### 10.3.18 voice-activity-detection

检测音频文件中的语音片段，返回每个片段的起止时间和置信度。静音区域从结果中省略。通常用作 speech-to-text 前的预处理步骤，以跳过静音并减少幻觉。

```yaml
component:
  type: model
  task: voice-activity-detection
  driver: custom
  family: silero
  device: cpu
  action:
    audio: ${input.audio as audio}
    sample_rate: 16000
    params:
      threshold: 0.5
      min_speech_duration: 250ms
      min_silence_duration: 500ms
      speech_padding_time: 100ms
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `sample_rate` | int | `16000` | 目标采样率（16000 或 8000）；根据需要重采样 |
| `threshold` | float | `0.5` | 语音概率阈值（0.0 - 1.0）；越高越严格 |
| `min_speech_duration` | duration | `250ms` | 丢弃短于此值的语音块 |
| `min_silence_duration` | duration | `500ms` | 分割相邻块所需的静音时长 |
| `speech_padding_time` | duration | `100ms` | 为每个检测到的块两侧添加的填充 |

Duration 字段接受 `"250ms"`、`"0.5s"` 或纯数字（秒）格式。

结果形态（包含 `segments` 数组的逐音频 dict；省略静音区域）：

```json
{
  "segments": [
    { "start_time": 0.124, "end_time": 44.58,  "confidence": 0.916 },
    { "start_time": 47.07, "end_time": 150.02, "confidence": 0.937 }
  ]
}
```

当 `streaming: true` 时，每个输入的结果是一个 async iterator，每当一个语音片段被确认时便发出一个 chunk。每个 chunk 在 segment 字段之外还带有 `"type": "segment"`。

#### 支持的系列

| 系列 | 后端 | 说明 |
|------|------|------|
| `silero` | [snakers4/silero-vad](https://github.com/snakers4/silero-vad) (pip) | 轻量级 CNN (~1MB)；模型捆绑在 pip 包中 |

### 10.3.19 face-embedding

从人脸图像中提取特征向量。

```yaml
component:
  type: model
  task: face-embedding
  model: buffalo_l
  action:
    image: ${input.image as image}
```

### 10.3.20 face-tracking

在视频帧序列中追踪人脸。逐帧检测结果归入身份轨迹 — `insightface` 家族按人脸嵌入的余弦相似度归并，`yolo` 家族则沿用 Ultralytics 追踪器的持久 `track_id` — 同一身份的连续命中合并为时间码片段。

根据你需要的轨迹关联方式选择家族：
- `insightface` — 人脸嵌入（512-d ArcFace）。能跨越长时间遮挡 / 场景切换 / 衣着变化重新关联同一人。仅限写实人脸。
- `yolo` — 仅使用空间 + 运动（ByteTrack / BoT-SORT）。没有身份概念，但能稳定处理 InsightFace 难以应对的动漫 / 插画内容，并且与需要稳定逐帧包围盒的 detailer 工作流配合良好。

```yaml
# InsightFace: 跨越遮挡 / 重现的身份感知聚类
component:
  type: model
  task: face-tracking
  driver: custom
  family: insightface
  model:
    provider: local
    path: ./.models/antelopev2
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    return_track_image: true
    params:
      similarity_threshold: 0.4
      min_frame_count: 2
      merge_gap: 1.0
```

```yaml
# YOLO: 适配动漫 / 插画，由追踪器分配 id，bbox 平滑
component:
  type: model
  task: face-tracking
  driver: custom
  family: yolo
  model:
    provider: local
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    return_track_image: true
    params:
      min_confidence: 0.5
      min_frame_count: 2
      merge_gap: 1.0
      bounding_box_smoothing: 0.5
      tracker: bytetrack
```

接受单个帧序列、序列列表或帧批次的 async 流；对流式输入延迟运行，不缓存整个视频。`return_track_image` 为每个片段附加 1 张裁剪，`return_detection_image` 则为每帧的每个检测各附加 1 张裁剪 — 仅在下游需对每一帧独立分类时开启后者，内存开销与 `帧数 × 每帧脸数` 成正比。`bounding_box_smoothing` 将当前 bbox 与上一帧 bbox 做 EMA 融合 — 在于跟踪区域之上进行裁剪或合成前非常有用。完整选项和结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#face-tracking)。

### 10.3.21 face-emotion-classification

对已裁剪的人脸图像进行表情分类，返回 top-1 标签以及各类别的概率向量。使用 `for-each` 在 `face-detection` 或 `face-tracking` 之后链接。使用 HSEmotion（在 AffectNet 8 类上训练的 EfficientNet-B0）。

```yaml
component:
  type: model
  task: face-emotion-classification
  driver: custom
  family: hsemotion
  action:
    image: ${input.face_image as image}
    output:
      label: ${result.label}
      scores: ${result.probabilities}
```

接受单个人脸裁剪图像、裁剪图像列表或裁剪图像的 async 流。完整选项和结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#face-emotion-classification)。

### 10.3.22 pose-tracking

在视频帧序列中追踪人物（姿态）。逐帧姿态检测按底层追踪器的持久 `track_id` 分组，同一轨迹的连续命中合并为时间码片段。使用 Ultralytics YOLO-pose。

```yaml
component:
  type: model
  task: pose-tracking
  driver: custom
  family: yolo
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    skeleton_format: openpose
    return_track_image: true
    params:
      min_confidence: 0.5
      min_frame_count: 3
      merge_gap: 0.5
```

接受与 face-tracking 相同的输入形态。`return_track_image` 为每个片段附加 1 张裁剪，`return_detection_image` 为每帧的每个检测各附加 1 张裁剪（内存开销与 `帧数 × 每帧姿态数` 成正比）。完整选项、流式 chunk 结构与结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#pose-tracking)。

### 10.3.23 object-tracking

在视频帧序列中追踪目标。逐帧检测按追踪器的持久 `track_id` 分组，同一轨迹的连续命中合并为时间码片段，可选对小间隔进行插值。使用 Ultralytics YOLO。

```yaml
component:
  type: model
  task: object-tracking
  driver: custom
  family: yolo
  action:
    frames: ${input.frames}
    frame_rate: ${input.frame_rate}
    labels: [ person, car ]
    return_track_image: true
    params:
      min_confidence: 0.3
      min_frame_count: 3
      merge_gap: 0.5
      tracker: bytetrack
```

接受与 face-tracking 相同的输入形态。`return_track_image` 为每个片段附加 1 张裁剪，`return_detection_image` 为每帧的每个检测各附加 1 张裁剪（内存开销与 `帧数 × 每帧目标数` 成正比）。完整选项、流式 chunk 结构与结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#object-tracking)。

### 10.3.24 object-detection

在图像中检测目标，返回每个目标的边界框、类别标签和置信度分数。支持两种驱动：`custom` 使用 Ultralytics YOLO 在检查点学过的固定类别（默认 COCO 80 类）内检测，`huggingface` 使用 OWLv2 / OWLViT，在推理时通过自由文本标签查询进行 **open-vocabulary** 检测。

**YOLO（固定类别）：**

```yaml
component:
  type: model
  task: object-detection
  driver: custom
  family: yolo
  action:
    image: ${input.image as image}
    labels: [ person, dog ]      # 可选：类别过滤
    return_image: true           # 在每个检测项中包含裁剪的 PIL 图像
    params:
      min_confidence: 0.4
      crop_margin_ratio: 0.05    # 仅扩大裁剪图像 5%（bounding_box 坐标不变）
```

**OWLv2 / OWLViT（open-vocabulary）：**

```yaml
component:
  type: model
  task: object-detection
  driver: huggingface
  architecture: owlv2        # 或：owlvit
  model: google/owlv2-base-patch16-ensemble
  action:
    image: ${input.image as image}
    labels: ${input.labels as list}   # 自由文本查询 — 必填
    params:
      min_confidence: 0.1
      iou_threshold: 0.3
```

`custom` 驱动支持任意 Ultralytics YOLO 检测（或分割）`.pt` 检查点。`huggingface` 驱动支持 Hub 上任意 `Owlv2ForObjectDetection` 或 `OwlViTForObjectDetection` 检查点；`labels` 变为必填的自由文本查询列表，结果中的 `label` 字段原样返回匹配到的查询字符串。完整选项和结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#object-detection)。

### 10.3.25 image-segmentation

从图像中生成分区二值分割掩码。支持**自动模式**（对每个不同区域生成掩码）和**框提示模式**（在用户提供的边界框周围优化掩码，例如来自 `object-detection` 的输出）。通过 Ultralytics 使用 Meta 的 Segment Anything Model (SAM)。

```yaml
component:
  type: model
  task: image-segmentation
  driver: custom
  family: sam
  action:
    image: ${input.image as image}
    box_prompt: ${input.box_prompt as json}   # 可选：省略则为自动模式
    max_segment_count: 20
    params:
      min_confidence: 0.6
```

支持任意 Ultralytics SAM 检查点（`sam_b.pt`、`sam2_b.pt`、`mobile_sam.pt` 等）。完整选项和结果结构请参见 [Model Component 参考](../reference/compose/components/model.md#image-segmentation)。

### 10.3.26 text-to-video

从文本提示生成短视频片段。使用 `driver: custom`，通过 `family` 字段选择模型系列，并通过 `preset` 字段选择检查点变体。

```yaml
component:
  type: model
  task: text-to-video
  driver: custom
  family: wan
  preset: t2v-a14b
  model: Wan-AI/Wan2.2-T2V-A14B
  device: cuda:0
  action:
    prompt: ${input.prompt as text}
    negative_prompt: ${input.negative_prompt | ""}
    width: 1280
    height: 720
    frame_rate: 24
    params:
      num_frames: 81
      inference_steps: 50
      guidance_scale: 5.0
```

**支持的系列与预设：**
- `wan`
  - `t2v-a14b` — Wan2.2 T2V 27B（14B 激活）；需要 ~80GB+ VRAM。
  - `ti2v-5b` — Wan2.2 混合文本+图像到视频 5B；可在单个 24GB GPU（RTX 4090）上运行。
- `minimax-h3` — MiniMax-H3 Omni-Transformer；根据文本提示联合生成 24 fps 视频和 32 kHz 立体声音频。检查点默认 `MiniMaxAI/MiniMax-H3`，通过 diffusers 的 `MiniMaxH3ModularPipeline` 加载。Omni-Transformer 约 33B 参数，单 GPU 环境需要 `cpu_offload: true`；H100 级硬件可无需 offload。

MiniMax-H3 在 component 层暴露 attention 后端选择：

```yaml
component:
  type: model
  task: text-to-video
  driver: custom
  family: minimax-h3
  backend: sol        # 默认: torch
  cpu_offload: true
  device: cuda:0
  action:
    prompt: ${input.prompt as text}
    params:
      inference_steps: 50
      guidance_scale: 5.0
      sol_attn:       # 仅在 backend: sol 时读取
        tau: 1.0
        thresh_type: diag
        dense_steps: 1
```

- `backend: torch`（默认）— 通过 diffusers 的标准 SDPA / FlashAttention 调度运行注意力，可在任意 CUDA GPU 上运行。
- `backend: sol` — 在主变换器块上安装 Sol-Attn flex_attention processor。在 NVIDIA Blackwell 消费级 SM120（RTX 5090 / RTX PRO 6000）上验证。非 SM120 主机在每次调用时回退到 dense attention，因此 component 可移植运行；可测得的速度提升仅限于 SM120。

结果是每个提示对应一个 mp4 流（批量提示则为 mp4 流列表）；当系列为 `minimax-h3` 时，mp4 同时包含视频与音频轨道。完整选项请参见 [Model Component 参考](../reference/compose/components/model.md#text-to-video)。

### 10.3.27 image-to-video

生成让输入图像动起来的短视频片段，可选由文本提示引导。

```yaml
component:
  type: model
  task: image-to-video
  driver: custom
  family: wan
  preset: i2v-a14b
  model: Wan-AI/Wan2.2-I2V-A14B
  device: cuda:0
  action:
    image: ${input.image as image}
    prompt: ${input.prompt | ""}
    frame_rate: 24
    params:
      num_frames: 81
      inference_steps: 40
      guidance_scale: 5.0
```

**支持的系列与预设：**
- `wan`
  - `i2v-a14b` — Wan2.2 I2V 27B（14B 激活）；需要 ~80GB+ VRAM。
  - `ti2v-5b` — Wan2.2 混合文本+图像到视频 5B；可在单个 24GB GPU 上运行。

`width`/`height` 可选；省略时使用输入图像的尺寸。结果形态与 `text-to-video` 相同（每个输入一个 mp4 流）。

### 10.3.28 video-to-video

变换现有视频片段。支持两个驱动系列：

- **`huggingface`（AnimateDiff）** — 用文本提示重新风格化片段，同时保留其运动。由 HuggingFace diffusers 的 AnimateDiff 流水线叠加在 Stable Diffusion 1.5 检查点之上驱动。
- **`custom`（Wan-Animate）** — 用输入片段的姿态和表情驱动参考角色。

```yaml
# AnimateDiff — 用提示词重新风格化，同时保留运动
component:
  type: model
  task: video-to-video
  driver: huggingface
  architecture: animatediff
  model:
    provider: huggingface
    repository: SG161222/Realistic_Vision_V5.1_noVAE
  motion_adapter:
    provider: huggingface
    repository: guoyww/animatediff-motion-adapter-v1-5-3
  # 可选的 IP-Adapter — 提供 action 级别的 `reference_image` 以引导外观。
  ip_adapter:
    provider: huggingface
    repository: h94/IP-Adapter
    checkpoint: models/ip-adapter_sd15.bin
  device: cuda
  action:
    video: ${input.video as video}
    prompt: ${input.prompt}
    negative_prompt: ${input.negative_prompt | "bad quality, worst quality, low resolution"}
    reference_image: ${input.reference_image as image?}
    frame_rate: ${input.frame_rate as integer}
    seed: ${input.seed as integer}
    params:
      num_frames: ${input.num_frames as integer}
      inference_steps: ${input.inference_steps as integer | 25}
      guidance_scale: ${input.guidance_scale as number | 7.5}
      denoise_strength: ${input.denoise_strength as number | 0.5}
      ip_adapter_scale: ${input.ip_adapter_scale as number | 0.6}
```

```yaml
# Wan-Animate — 用输入片段的运动驱动参考角色
component:
  type: model
  task: video-to-video
  driver: custom
  family: wan
  preset: animate-14b
  model: Wan-AI/Wan2.2-Animate-14B
  # 预处理检查点 —— 姿态提取和人体检测始终必需。
  pose2d_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/pose2d/vitpose_h_wholebody.onnx
  det_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/det/yolov10m.onnx
  # 可选 —— 仅在替换模式和带图像编辑的姿态重定向时需要。
  sam2_model: Wan-AI/Wan2.2-Animate-14B/process_checkpoint/sam2/sam2_hiera_large.pt
  flux_kontext_model: black-forest-labs/FLUX.1-Kontext-dev
  cpu_offload: false
  device: cuda:0
  action:
    video: ${input.driving_video as video}
    reference_image: ${input.reference_image as image}
    prompt: ${input.prompt | ""}
    params:
      clip_len: 77
      inference_steps: 20
      guidance_scale: 1.0
      resolution_width: 1280
      resolution_height: 720
      preprocess_fps: 30
```

**支持的系列 / 架构：**

- `huggingface` → `animatediff` — Stable Diffusion 1.5 检查点 + AnimateDiff 运动适配器。任意 SD 1.5 微调都能作为外观骨干。
- `custom` → `wan`（`animate-14b`）— Wan2.2 Animate 14B。需要 CUDA。

**AnimateDiff 备注：** `num_frames`/`fps` 可选；省略时会消费全部输入帧，输出继承源片段的原生 fps，从而保留输入的播放时长。AnimateDiff 在约 16 帧窗口上训练，因此在很长的片段上质量会退化 —— 请在上游将长输入拆成短段（例如使用 `video-clipper`），并在下游拼接结果。当提供 `reference_image` 时，IP-Adapter 会转移色彩/纹理/主体线索；将 `ip_adapter_scale` 保持在 `0.5-0.7` 附近。

**Wan-Animate 备注：** `reference_image` 是必需的 —— 它是被驱动片段动画化的目标角色。驱动会先运行 Wan 预处理流水线（姿态提取、人体检测，以及可选的用于角色替换的 SAM2 与用于姿态重定向的 FLUX.1-Kontext），随后再进入主生成步骤，因此对应的检查点必须在组件上声明。设置 `params.replace_flag: true` 进行角色替换（需要 `sam2_model`），或 `params.use_flux: true`（配合 `params.retarget_flag: true`）进行基于编辑的重定向（需要 `flux_kontext_model`）。`cpu_offload: true` 以吞吐量为代价降低峰值 VRAM。

结果是每个输入对应一个 mp4 流（批量输入则为列表）。完整选项请参见 [Model Component 参考](../reference/compose/components/model.md#video-to-video)。

### 10.3.29 image-to-3d

从单张图像生成 3D GLB 资产。`family: pixal3d` 将 sparse-structure / shape / texture flow-matching 各阶段串联起来生成带烘焙 PBR 贴图的网格；`family: anigen` 生成绑定网格（骨骼 + 蒙皮权重烘焙进标准 glTF skinned-mesh）以及独立的骨架可视化。

```yaml
component:
  type: model
  task: image-to-3d
  driver: custom
  family: pixal3d
  device: cuda
  model:
    provider: huggingface
    repository: TencentARC/Pixal3D
  low_vram: false
  action:
    image: ${input.image as image}
    seed: ${input.seed as integer}
    params:
      texture_size: 4096
      shape_slat_sampling_steps: 12
      tex_slat_sampling_steps: 12
```

对于 AniGen，在组件上选择 SS-Flow 和 SLAT-Flow 变体，并在动作中切换要返回的输出：

```yaml
component:
  type: model
  task: image-to-3d
  driver: custom
  family: anigen
  device: cuda
  model:
    provider: huggingface
    repository: VAST-AI/AniGen
  ss_variant: solo      # solo（默认，精准几何）、epic、duet
  slat_variant: auto    # auto（默认，网络自选关节数）、control
  action:
    image: ${input.image as image}
    seed: ${input.seed as integer}
    return_mesh: true
    return_skeleton: true
    params:
      ss_steps: 25
      slat_steps: 25
      texture_size: 1024
```

**支持的系列与预设：**
- `pixal3d` — Pixal3D 单图→带纹理的 GLB。需要 CUDA GPU。1536 分辨率（默认）下峰值 VRAM 约 18 GB；`low_vram: true` + 1024 分辨率下约 10-12 GB。
- `anigen` — AniGen 单图→绑定 GLB 加骨架可视化。需要显存不低于 18 GB 的 CUDA GPU（仅 Linux；CUDA 11.8 或 12.x）。

对 Pixal3D，`low_vram: true` 会将各阶段模型保留在 CPU、按需迁到 GPU，用推理延迟换取更低峰值 VRAM；`manual_fov`（弧度）用于替代基于 MoGe 的自动 FOV 估计。对 AniGen，`slat_variant: control` 遵循 `params.joints_density`（0-4），默认 `auto` 会自选关节数。输出形态取决于系列 —— `pixal3d` 每个输入返回一个 `.glb` 流（`model/gltf-binary`）；`anigen` 每个输入返回一个包含 `mesh` 与 `skeleton` GLB 流的 dict（若 `return_image: true` 还包含 `image`）。完整选项请参见 [Model Component 参考](../reference/compose/components/model.md#image-to-3d)。

### 10.3.30 model-3d-rigging

接收一个现有的 3D 网格（OBJ、FBX、GLB、VRM），自动生成骨架与逐顶点蒙皮权重，然后将二者合并回源网格，输出已完整绑定骨骼的 GLB。与从图像起步的 `image-to-3d` 不同，该任务消费已存在的网格。使用 `driver: custom` 并通过 `family` 字段选择模型系列。

```yaml
component:
  type: model
  task: model-3d-rigging
  driver: custom
  family: unirig
  device: cuda
  # `model` 默认值为 `VAST-AI/UniRig`；仅在使用本地镜像时才需要覆盖。
  runtime: virtualenv
  max_concurrent_count: 1
  action:
    model_3d: ${input.model_3d as model-3d}
    seed: ${input.seed as integer | 12345}
    return_mesh: ${input.return_mesh as boolean | true}
    return_skeleton: ${input.return_skeleton as boolean | false}
    return_skin: ${input.return_skin as boolean | false}
```

**支持的系列与预设：**
- `unirig` —— VAST-AI 的统一自动绑骨模型（支持人形、动物与一般铰接对象）。要求 CUDA GPU 且至少 8 GB VRAM。仅 Linux 支持；驱动在首次运行时会自动安装 `bpy`（PyPI 的无头 Blender）、`open3d`、`python-box` 与 `fast-simplification`，冷启动约需 15-20 分钟。

UniRig 的三阶段流水线（骨架预测 → 蒙皮权重预测 → 合并）通过将上游 `run.py` 移植到 Python 层在进程内运行 —— 不依赖 shell 编排。`return_mesh: true`（默认）返回合并后的已绑定 GLB；`return_skeleton` / `return_skin` 额外暴露第 1/2 阶段的 FBX，便于调试。VRM 输入需要 VRM Blender 插件（未内置），因此开箱即用的输入格式为 OBJ / FBX / GLB。请使用 `max_concurrent_count: 1` 串行化：每次请求会短暂将 `os.chdir` 固定到绑定的 UniRig 安装根目录，以便任务 YAML 的相对 `configs/*.yaml` 引用能够解析；并发请求会竞争进程全局 cwd。完整选项请参见 [Model Component 参考](../reference/compose/components/model.md#model-3d-rigging)。

### 10.3.31 shot-boundary-detection

检测视频中的镜头边界（硬切换和转场），返回每个镜头的起止时间码和帧号。使用深度学习模型逐帧识别精确的切换点。使用 `driver: custom`，通过 `family` 字段选择模型系列。

```yaml
component:
  id: shot-detector
  type: model
  task: shot-boundary-detection
  driver: custom
  family: transnetv2
  model:
    provider: local
    path: ./models/transnetv2-weights
  max_concurrent_count: 1
  action:
    video: ${input.video as file}
    params:
      threshold: 0.5
    output: ${result as json}
```

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `video` | video | **必需** | 输入视频文件、视频列表或 async 流 |
| `start_time` | time | `null` | 源视频中开始检测的时间点（如 `00:01:00`、`60s`） |
| `end_time` | time | `null` | 源视频中停止检测的时间点 |
| `batch_size` | int | `1` | 每批处理的视频数量 |
| `streaming` | bool | `false` | 每检测到一个镜头就发出一个 chunk（逐输入流） |
| `params.threshold` | float | `0.5` | 帧被判定为镜头边界的置信度阈值（0.0 - 1.0）；越高边界越少 |

结果形态（包含 `shots` 数组的逐视频 dict）：

```json
{
  "shots": [
    {
      "index": 0,
      "start_time": "00:00:00.000",
      "end_time": "00:00:12.345",
      "start_frame": 0,
      "end_frame": 370,
      "duration": "00:00:12.345"
    },
    {
      "index": 1,
      "start_time": "00:00:12.345",
      "end_time": "00:00:28.678",
      "start_frame": 370,
      "end_frame": 860,
      "duration": "00:00:16.333"
    }
  ]
}
```

当 `streaming: true` 时，每个输入的结果是一个 async iterator，每检测到一个镜头边界便发出一个 chunk。每个 chunk 在镜头字段之外还带有 `"type": "shot"`。

#### 支持的系列

| 系列 | 后端 | 说明 |
|------|------|------|
| `transnetv2` | [soCzech/TransNetV2](https://github.com/soCzech/TransNetV2) | 深度学习镜头检测器；GPU 加速（TensorFlow）。将 `model.path` 指向包含 `saved_model.pb` 与 `variables/` 的 SavedModel 文件夹 |

与 `video-scene-detector` 组件（通过 PySceneDetect/FFmpeg 使用经典 CV 启发式规则聚合语义相似帧）相比，`shot-boundary-detection` 运行专门训练用于定位切换点的神经网络，在现代剪辑内容上通常更准确。

### 10.3.32 music-generation

生成或编辑音乐音频。动作的 `method` 字段用于选择操作 —— 从提示词从头生成（同时也用于 MIDI 合成）、以新风格翻唱现有曲目、重写指定区间、在结尾之后延续、在源音频上叠加新乐器层、为纯人声源生成伴奏、规划可编辑的 ABC 乐谱。使用 `driver: custom`，通过 `family` 字段选择模型系列；ACE-Step 需要 `preset` 字段选择检查点变体，YuE2 使用 `vae`、`ar_adapter`、`nar_adapter`、`backend`、`quantization`、`memory_budget` 和 `cpu_offload`。MiniMax-Music3 不需要任何后端特定参数，仅用结构化描述文本加上带段落标签的歌词生成。

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: ace-step
  preset: acestep-v15-turbo
  model: /path/to/ace-step-checkpoints
  device: cuda:0
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics | ""}
    params:
      duration: 30
      bpm: 120
      key_scale: C
      time_signature: 4/4
      inference_steps: 8
      guidance_scale: 5.0
```

**支持的 method：**

| Method | 用途 | 必填字段（除公共字段外） |
|--------|------|--------------------------|
| `generate` | 从头生成音乐 | `prompt`（可选：`lyrics`、`reference_audio`） |
| `cover` | 以新风格翻唱现有曲目 | `source`、`prompt`（可选：`lyrics`） |
| `rewrite` | 重新生成指定 `[start_time, end_time]` 区间 | `source`、`start_time`、`end_time`、`prompt`（可选：`lyrics`） |
| `extend` | 将源音频延续到自然结尾之后 | `source`、`prompt`（可选：`lyrics`） |
| `layer` | 在源音频上叠加新乐器或声部 | `source`、`track_class`（可选：`prompt`、`lyrics`） |
| `accompany` | 为纯人声源生成伴奏（仅 `ace-step`） | `vocal`、`track_classes`（可选：`prompt`） |
| `score` | 规划可编辑的 ABC 乐谱（仅 `yue2`；不渲染音频） | `style`、`lyrics` |

**支持的 family 和 preset：**
- `ace-step`
  - `acestep-v15-turbo` — 快速 turbo 变体（默认 `inference_steps: 8`）。
  - `acestep-v15-base` — base 变体（推荐 `inference_steps: 32`）。
  - `acestep-v15-sft` — SFT 变体（推荐 `inference_steps: 50`）。
- `midi-ddsp`
  - 使用特定 URMP 乐器音色（violin、viola、cello、double-bass、flute、oboe、clarinet、saxophone、bassoon、trumpet、horn、trombone、tuba）合成单声部 MIDI 文件。`method: generate` 搭配 `midi` 和 `instrument` 字段使用。多声部 MIDI 会被拒绝。
- `yue2`
  - 具备可编辑 ABC 乐谱规划的完整歌曲生成。`generate` 从 `style` + `lyrics` 创作，`cover` 重新演绎提供的 ABC 乐谱，`score` 仅返回规划后的 ABC。`params.cot_mode` 选择思维链风格（`full` 含和弦符号、`melody` 用于翻唱、`off` 直接生成）。渲染 48 kHz 立体声音频。
- `minimax-music3`
  - 根据结构化描述文本与带有 `[verse]`、`[chorus]`、`[bridge]` 等段落标签的歌词生成完整歌曲。仅支持 `method: generate`，`params.duration` 可将时长控制在 300 秒以内。通过 diffusers 的 `MiniMaxMusic3ModularPipeline` 渲染 44.1 kHz 立体声音频。

`ace-step` 和 `midi-ddsp` 均不支持 HuggingFace Hub 标识符，`model` 必须是本地检查点目录。`yue2` 和 `minimax-music3` 同时接受 HuggingFace 仓库 ID（例如 `m-a-p/YuE2-3B`、`MiniMaxAI/MiniMax-Music3`）和本地路径。

MIDI-DDSP 固定依赖 TensorFlow 2.11 且无法与宿主 mindor 栈共存，因此组件必须在隔离运行时（`virtualenv`、`docker` 或 `apple-container`）下运行；`native` / `embedded` / `process` 运行时会在加载时被拒绝。

YuE2 的非量化预设需要支持 BF16 的 CUDA GPU 和 ≥24 GB VRAM。请通过 `quantization.type: fp8`、`cpu_offload: ar` 以及较小的 `vae.tile_size` 适配更小的预算。在 macOS 15.1 以下版本，MPS 后端无法执行 VAE 的超大 Conv1d 层，请设置 `cpu_offload: vae`（或 `cpu_offload: [ar, vae]`）让解码器在 CPU 上运行。选择 `backend: vllm` 时会自动安装模型的 `[fast]` 附加依赖（vLLM + Triton）。

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: midi-ddsp
  runtime:
    type: virtualenv
    driver: pyenv
    python: "3.10.14"
  model: /path/to/midi_ddsp_model_weights_urmp_9_10
  action:
    method: generate
    midi: ${input.midi}
    instrument: violin
```

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: yue2
  model: m-a-p/YuE2-3B
  device: cuda
  action:
    method: generate
    style: ${input.style as text}
    lyrics: ${input.lyrics as text}
    params:
      cot_mode: full
```

```yaml
component:
  type: model
  task: music-generation
  driver: custom
  family: minimax-music3
  model: MiniMaxAI/MiniMax-Music3
  device: cuda
  action:
    method: generate
    prompt: ${input.prompt as text}
    lyrics: ${input.lyrics as text}
    params:
      duration: 60
```

生成音频的方法返回每个输入的 PCM 音频流（批处理输入则返回流列表）；YuE2 的 `score` 则返回 `{ abc, truncated }`。每个 method 的完整字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#music-generation)。

### 10.3.33 music-source-separation

将混合录音分离为独立的乐器音轨（人声、鼓、贝斯、其他）。使用 `driver: custom`，并通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: music-source-separation
  driver: custom
  family: demucs
  model: htdemucs_ft
  device: cpu   # htdemucs_ft 不支持 MPS，请使用 cpu 或 cuda
  action:
    audio: ${input.audio as audio}
    params:
      stems: [ vocals ]   # 省略时会返回模型可产出的所有音轨
      overlap: 0.25
      shifts: 1
```

**支持的 family：**

| Family | 适用范围 | 说明 |
|--------|----------|------|
| `demucs` | 四音轨（或六音轨）分离 | Meta AI 的 Hybrid Transformer Demucs。`htdemucs_ft` 是微调后的集成模型；`htdemucs_6s` 额外提供 `guitar` 和 `piano` 音轨 |
| `mdx-net` | 人声分离 | 基于 ONNX Runtime 的 UVR MDX-Net。伴奏音轨通过从混音中减去人声得到 |
| `bs-roformer` | 可配置的音轨分离 | lucidrains 的 Band-Split RoFormer。该包仅包含架构本身——请将 `model` 指向预训练的 `.ckpt`/`.safetensors`，并将 `params` 与该 checkpoint 匹配 |
| `mel-band-roformer` | 可配置的音轨分离 | BS-RoFormer 的 mel-band 变体。mel 滤波器组在模型构建时确定，因此 `params.sample_rate` 必须与 checkpoint 保持一致 |

当仅请求一个音轨时，该动作返回单个音频流。当请求多个音轨时（例如 `stems: [vocals, drums, bass, other]`），或当省略 `stems` 从而返回模型可产出的所有音轨时，返回 `{ "<stem_name>": <stream>, ... }` 形式的映射。提高 `shifts` 和 `overlap` 会以更长的运行时间换取更干净的分离效果。

与 `music-transcription` 组合使用可将每个音轨转录为独立的 MIDI，或对人声音轨使用 `speech-to-text` 以获得更清晰的歌词转录。完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#music-source-separation)。

### 10.3.34 music-transcription

将录制的音频转录为 MIDI 文件和音符事件（起始时间、结束时间、音高、力度）的 JSON 列表。使用 `driver: custom`，并通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: music-transcription
  driver: custom
  family: basic-pitch
  device: auto
  action:
    audio: ${input.audio as audio}
    return_pitch_bends: false
    params:
      onset_threshold: 0.5
      frame_threshold: 0.3
      minimum_note_length: 58.0
```

**支持的 family：**

| Family | 适用范围 | 说明 |
|--------|----------|------|
| `basic-pitch` | 复音、乐器无关 | Spotify Basic Pitch (ICASSP-2022)；通过 ONNX 在 CPU 上运行；检查点随 wheel 一同分发 |
| `piano-transcription` | 仅限 88 键钢琴 | ByteDance Piano Transcription；可检测延音踏板事件；首次使用时自动下载约 180 MB 检查点 |

该动作为每个输入返回包含两个字段的字典：`midi`（MIDI 文件）和 `notes`（`{start_time, end_time, pitch, velocity}` 对象的 JSON 列表，时间以秒为单位，音高为 MIDI 音符编号）。启用 `return_pitch_bends` 时，Basic Pitch 会为每个音符添加 `pitch_bends` 数组。Piano Transcription 会直接将踏板事件写入 MIDI。

与 `music-source-separation` 组合使用，可对混音中的每个音轨独立转录（例如将人声与伴奏作为不同声部分别转录）。完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#music-transcription)。

### 10.3.35 music-beat-tracking

检测音乐录音中的节拍和强拍位置。每个检测到的节拍都会记录其在小节中的位置——可用于节拍同步剪辑、速度/拍号分析、DJ 风格的时间伸缩以及结构分段。使用 `driver: custom`，并通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: music-beat-tracking
  driver: custom
  family: beat-this
  device: auto
  model: final0
  dbn: false
  action:
    audio: ${input.audio as audio}
    return_metadata: true
```

**支持的 family：**

| Family | 后端 | 说明 |
|--------|------|------|
| `beat-this` | CPJKU Beat This! (ISMIR 2024) | 基于 Transformer 的节拍/强拍联合估计器；检查点在首次使用时自动从 HuggingFace 下载；通过 `dbn: true` 可启用 madmom DBN 后处理 |

该动作为每个输入返回包含 `beats` 列表的字典。每个事件包含 `time`（秒）、`is_downbeat`（小节起点时为 `true`）以及 `beat_number`（在小节中的位置——强拍上为 `1`，随后为 `2, 3, ...`；第一个强拍之前的弱起拍为 `null`）。当 `return_metadata: true` 时，还会包含 `duration`。

完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#music-beat-tracking)。

### 10.3.36 music-pitch-estimation

估计单声部（monophonic）录音的逐帧基频（f0）并返回密集的音高轮廓。可用于旋律提取、人声音准分析、乐谱对齐，以及逐帧的 pitch-shift / autotune / vocoder 驱动。使用 `driver: custom`，并通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: music-pitch-estimation
  driver: custom
  family: pesto
  device: auto
  model: mir-1k_g7
  action:
    audio: ${input.audio as audio}
    pitch_unit: hz
    params:
      reduction: alwa
```

对于长录音或实时输入，启用分块流式处理以渐进式发出逐帧事件：

```yaml
component:
  type: model
  task: music-pitch-estimation
  driver: custom
  family: pesto
  model: mir-1k_g7
  sample_rate: 48000
  streaming:
    chunk_size: 240          # 5 ms @ 48 kHz
    max_batch_size: 4
  action:
    audio: ${input.audio as audio}
    streaming: true
```

**支持的 family：**

| Family | 后端 | 说明 |
|--------|------|------|
| `pesto` | Sony CSL PESTO (ISMIR 2023) | 自监督、转调等变的音高估计器。支持 `torch`（默认）和 `onnx` 后端；ONNX 需要通过 PESTO 仓库的 `python -m realtime.export_onnx` 预先导出图 |

该动作为每个输入返回包含 `frames` 列表的音高轮廓字典。每一帧包含 `time`（秒，跳跃对齐）、`pitch`（`pitch_unit: hz` 时为 Hz，`pitch_unit: semitone` 时为分数 MIDI 半音）、`confidence`（有声帧概率，[0, 1]）和 `volume`（帧能量，线性标度）。当 `return_metadata: true` 时，还会包含 `sample_rate`、`frame_rate` 和 `duration`。在流式模式下，响应是带类型的事件的分块流 —— 每个块包含 `type` 字段：`type: "frame"` 事件携带上述逐帧字段，当 `return_metadata: true` 时，流末尾会追加单个 `type: "metadata"` 事件，携带 `sample_rate`、`frame_rate`、`duration` 和 `frame_count`。

PESTO 是单声部估计器——在和弦和密集混音上置信度会崩溃。对于多声部输入，请先使用 `music-source-separation` 组件分离单声部音轨。

完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#music-pitch-estimation)。

### 10.3.37 talking-head

让静态肖像跟随驱动音频片段进行对口型（并带头部运动）。与编辑现有视频嘴部的 `lip-sync` 不同，`talking-head` 从单张图像合成头部运动和表情。使用 `driver: custom`，通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: talking-head
  driver: custom
  family: sadtalker
  preset: v0.0.2-256
  preprocessor: full
  model: vinthony/SadTalker
  device: cuda:0
  action:
    image: ${input.image as image}
    audio: ${input.audio as audio}
    params:
      still: true
      expression_scale: 1.0
      pose_style: 0
```

**支持的 family：**

| Family | 预设 | 说明 |
|--------|------|------|
| `sadtalker` | `v0.0.2-256`、`v0.0.2-512` | 经典 Audio2Coeff + 人脸渲染器；256 预设约需 6 GB VRAM，512 约需 12 GB。暴露参考视频运动迁移和手动 yaw/pitch/roll 关键帧。 |
| `hallo2` | （单一构建） | 基于扩散的肖像动画器，带长视频分块拼接模式。暴露逐信号权重（pose/face/lip）以及可选的内置超分辨率。 |
| `hallo3` | （单一构建） | 更新的基于 DiT 的肖像视频生成器；接受可选的文本提示。质量更高，但推理时间更长。 |
| `sonic` | （单一构建） | LeonJoe13/Sonic，基于 SVD-XT 骨干与 whisper-tiny 音频嵌入；产生富有表现力的头部运动。 |
| `echomimic` | `v1`、`v2` | AntGroup EchoMimic：v1 用于肖像取景，v2 用于半身，可选运动同步参考视频。 |
| `float` | （单一构建） | 流匹配肖像动画器，带按情感条件化；扩散系选项中最快的一个。 |

**关键 action 字段**（因系列而异 —— 完整列表请参见参考）：

- `image`、`audio` — 必需输入；均可为单值、列表或流。
- `params.frame_rate` — 输出帧率（默认 25）。
- `params.inference_steps` — 去噪 / 流匹配步数（支持的系列）。
- `params.cfg_scale`、`params.guidance_scale` — classifier-free guidance 控制。
- `params.still`（SadTalker）、`params.crop`（Float）— 保持头/身体静止，仅让嘴部动。
- `params.enhancer` — 可选的逐帧人脸增强器（`gfpgan`、`RestoreFormer`）（SadTalker）。
- `params.long_video` — 为长于模型上下文窗口的音频启用分窗口拼接（Hallo2、Hallo3）。

结果是一个 mp4 流（批量输入则为流列表），每个都带 `format: "mp4"` 与匹配所请求帧率的 `fps` 属性。完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#talking-head)。

### 10.3.38 lip-sync

将人脸视频的嘴部运动重新同步到驱动音频片段。仅重新生成嘴部区域；身份、表情、头部姿态和背景直接来自源视频。使用 `driver: custom`，通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: lip-sync
  driver: custom
  family: wav2lip
  preset: wav2lip-gan
  device: cuda:0
  action:
    video: ${input.video as video}
    audio: ${input.audio as audio}
    params:
      face_crop_scale: 0.1
      resize_factor: 1
      face_smoothing: true
```

**支持的 family：**

| Family | 预设 | 说明 |
|--------|------|------|
| `wav2lip` | `wav2lip`、`wav2lip-gan` | 经典 GAN 对口型；VRAM 占用最小、推理最快。自动从 Easy-Wav2Lip 发布镜像拉取预设检查点。 |
| `musetalk` | `v1`、`v15` | 扩散潜空间的 VAE+UNet，带 InsightFace + Whisper 前端。质量高于 Wav2Lip；v1.5 使用基于 parsing 的融合。自动拉取 `TMElyralab/MuseTalk`。 |
| `latentsync` | `1.5`、`1.6` | 字节跳动基于扩散的对口型；在 512×512 (v1.6) 下输出最锐利。v1.6 约需 12GB VRAM，v1.5 约需 6GB。自动拉取 `ByteDance/LatentSync-<preset>`。 |

**关键 action 字段**（因系列而异 —— 完整列表请参见参考表）：

- `video`、`audio` — 必需输入；均可为单值、列表或流。
- `params.frame_rate` — 输出帧率；未设置时默认为源视频的帧率。
- `params.face_bounding_box` — 绕过人脸检测的 LTRB 像素元组（Wav2Lip）。当源视频的自动检测失败时提供。
- `params.face_crop_scale` — 模型消费人脸裁剪前应用的 Columbia 风格 face crop scale（Wav2Lip、MuseTalk v1.5）。在特写镜头中加大数值可避免下巴被裁掉。
- `params.parsing_mode` — 用于融合的人脸 parsing 区域：`jaw`、`neck` 或 `raw`（MuseTalk v1.5）。
- `params.inference_steps`、`params.guidance_scale` — 扩散采样控制（LatentSync）。
- `params.generator_batch_size` — UNet 推理批大小（Wav2Lip、MuseTalk）。
- `params.use_float16` — fp16 推理，节省内存和降低延迟（MuseTalk、LatentSync）。

若音频长于视频，Wav2Lip 和 MuseTalk 会循环源帧（MuseTalk 使用 ping-pong，Wav2Lip 使用正向重复）以填满时间线。LatentSync 精确生成与音频等长的时长，并裁剪源视频以匹配。

结果是一个 mp4 流（批量输入则为流列表），每个都带 `format: "mp4"` 与匹配输出帧率的 `fps` 属性。完整的 family 字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#lip-sync)。

### 10.3.39 motion-generation

从文本提示生成 3D 人体或人形动作序列。输出是以模型原生帧率扩散采样的关节位置、旋转矩阵和足部接触标签序列，打包为 NPZ 文件。使用 `driver: custom`，通过 `family` 字段选择模型后端。

```yaml
component:
  type: model
  task: motion-generation
  driver: custom
  family: kimodo
  preset: Kimodo-SOMA-RP-v1.1
  device: cuda
  action:
    method: generate
    prompt: ${input.prompt as text}
    seed: ${input.seed as integer}
    params:
      duration: 6.0
      diffusion_steps: 20
      cfg_weight: [2.0, 2.0]
```

**支持的 family：**

| Family | 后端 | 备注 |
|--------|------|------|
| `kimodo` | [NVIDIA Kimodo](https://research.nvidia.com/labs/sil/projects/kimodo/) | 基于约 700 小时动作捕捉数据训练的运动学动作扩散模型。preset 选择骨架（SOMA、Unitree G1、SMPL-X）；检查点在首次使用时从 `nvidia/<preset>` 自动拉取。 |

**Kimodo preset：**
- `Kimodo-SOMA-RP-v1.1` *(默认)* — SOMA 77 关节骨架，Bones Rigplay 1（700 小时）。
- `Kimodo-SOMA-SEED-v1.1` — SOMA 骨架，BONES-SEED 子集（288 小时）。
- `Kimodo-G1-RP-v1` — Unitree G1 机器人骨架，Bones Rigplay 1。
- `Kimodo-G1-SEED-v1` — Unitree G1 骨架，BONES-SEED 子集。
- `Kimodo-SMPLX-RP-v1` — SMPL-X 骨架（research 许可）。

Kimodo 仅在 CUDA（RTX 3090 / 4090 / A100，约 17 GiB 显存）上经过官方测试。设置 `text_encoder_device: cpu` 可将 LLM2Vec 文本编码器从 GPU 分离，使显存使用降至约 3 GiB 以下。macOS 没有官方支持 —— `device: cpu` 可用但速度慢，`device: mps` 可能在不支持的运算符上推理时报错。

结果是每个输入的 content type 为 `application/x-npz` 的 `BytesStreamResource`（批量输入则为列表）。NPZ 负载包含 `posed_joints [T,J,3]`、`global_rot_mats` / `local_rot_mats [T,J,3,3]`、`foot_contacts [T,4]`、`root_positions`、`smooth_root_pos`、`global_root_heading` 以及 `fps`。运动学约束（全身关键帧、2D 路径点、末端执行器目标）在 Kimodo 底层 API 中受支持，但尚未通过此组件公开。完整字段列表请参见 [Model Component 参考](../reference/compose/components/model.md#motion-generation)。

---

## 10.4 模型配置（设备、精度、批量大小）

### 设备配置

```yaml
component:
  type: model
  task: text-generation
  model: gpt2
  device: cuda         # 'cuda', 'cpu', 'mps' (Apple Silicon)
  device_mode: single  # 'single', 'auto' (multi-GPU)
```

**设备选项：**
- `cuda`：NVIDIA GPU
- `cpu`：仅 CPU
- `mps`：Apple Silicon GPU (M1/M2/M3)

**设备模式：**
- `single`：单 GPU
- `auto`：跨多个 GPU 自动分布

多 GPU 示例：
```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  device: cuda
  device_mode: auto  # 自动分布到多个 GPU
```

### 精度配置

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  precision: float16  # 'auto', 'float32', 'float16', 'bfloat16'
```

**精度选项：**
- `auto`：自动选择（GPU 使用 float16，CPU 使用 float32）
- `float32`：最高精度，最多内存使用
- `float16`：一半内存，更快推理（CUDA）
- `bfloat16`：float16 的替代方案，更稳定（现代 GPU）

精度比较：

| 精度 | 内存 | 速度 | 精度 | 推荐用途 |
|-----------|--------|-------|----------|-----------------|
| float32 | 100% | 基准 | 最高 | CPU，需要高精度 |
| float16 | 50% | 2倍快 | 略有降低 | CUDA GPU |
| bfloat16 | 50% | 2倍快 | 比 float16 更稳定 | 现代 GPU (A100, H100) |

### 量化

量化以减少内存并提高速度：

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  quantization: int8  # 'int8', 'int4', 'fp4', 'nf4'（省略则不量化）
```

**量化选项：**
- （省略 `quantization:`）：不量化（默认）
- `int8`：8 位整数（需要 bitsandbytes）
- `int4`：4 位整数（需要 bitsandbytes）
- `fp4`：4 位浮点（需要 bitsandbytes）
- `nf4`：4 位 NormalFloat（用于 QLoRA）

也可以将 `quantization` 展开为完整配置：

```yaml
quantization:
  type: nf4
  compute_dtype: bfloat16
  double_quant: true
```

### 批量大小

```yaml
component:
  type: model
  task: text-classification
  model: distilbert-base-uncased
  action:
    batch_size: 32  # 一次处理的输入数量
```

批量大小选择指南：
- **小批量（1-8）**：低延迟，实时推理
- **中批量（16-32）**：平衡吞吐量/延迟
- **大批量（64+）**：最大吞吐量，批量处理

### 低内存加载

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  low_cpu_mem_usage: true  # 最小化 CPU RAM 使用
  device: cuda
```

---

## 10.5 使用 LoRA/PEFT 适配器

LoRA（低秩适应）是一种通过添加小型适配器模块来将模型适应特定任务的技术，无需微调整个模型。

适配器采用**注册后激活**模型：组件仅声明可用的适配器（名称 + 来源），每个动作选择要激活的适配器及其权重。动作中省略 `peft_adapter` 字段时，仅使用基础模型进行推理。

### 注册并激活 LoRA 适配器

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  peft_adapter:
    - type: lora
      name: alpaca
      model: tloen/alpaca-lora-7b
  action:
    prompt: ${input.prompt as text}
    peft_adapter:
      - name: alpaca
```

### 多个 LoRA 适配器

在组件上注册多个适配器，并在每个动作中进行混合：

```yaml
component:
  type: model
  task: text-generation
  model:
    provider: huggingface
    repository: meta-llama/Llama-2-7b-hf
    token: ${env.HUGGINGFACE_TOKEN}
  peft_adapter:
    - type: lora
      name: alpaca
      model: tloen/alpaca-lora-7b
    - type: lora
      name: assistant
      model: plncmm/guanaco-lora-7b
  action:
    prompt: ${input.prompt as text}
    peft_adapter:
      - name: alpaca
        weight: 0.7
      - name: assistant
        weight: 0.8
```

### 适配器权重

在动作级别使用 `weight` 参数控制每个适配器的影响：

```yaml
action:
  peft_adapter:
    - name: style-adapter
      weight: 0.5  # 50% 影响
```

- `weight: 0.0`：实际上禁用适配器
- `weight: 0.5`：应用 50%
- `weight: 1.0`：应用 100%（默认）

### 本地 LoRA 适配器

在组件中用本地路径注册适配器，然后在动作中按名称引用：

```yaml
component:
  peft_adapter:
    - type: lora
      name: custom-lora
      model:
        provider: local
        path: /path/to/lora/adapter
  action:
    peft_adapter:
      - name: custom-lora
```

### LoRA 用例

**1. 领域适应**
```yaml
# 医疗领域专用模型
component:
  peft_adapter:
    - type: lora
      name: medical
      model: medalpaca/medalpaca-lora-7b
  action:
    peft_adapter:
      - name: medical
```

**2. 风格控制**
```yaml
# 结合多种写作风格
component:
  peft_adapter:
    - type: lora
      name: formal
      model: user/formal-writing-lora
    - type: lora
      name: technical
      model: user/technical-lora
  action:
    peft_adapter:
      - name: formal
        weight: 0.6
      - name: technical
        weight: 0.4
```

**3. 多语言支持**
```yaml
# 增强韩语支持
component:
  peft_adapter:
    - type: lora
      name: korean
      model: beomi/llama-2-ko-7b-lora
  action:
    peft_adapter:
      - name: korean
```

---

## 10.6 模型服务框架

对于大规模生产环境或高性能推理，可以使用专用的模型服务框架。

> **重要**：vLLM 和 Ollama 等模型服务框架使用本地模型，但通过 HTTP API 通过 `http-server` 或 `http-client` 组件访问，而不是 `model` 组件。这是因为单独的服务器进程加载和服务模型。

### vLLM

vLLM 是用于大型语言模型的高性能推理引擎。

#### vLLM 特性

- **PagedAttention**：内存高效的注意力机制
- **连续批处理**：高吞吐量
- **快速推理**：优化的 CUDA 内核
- **OpenAI 兼容 API**：轻松集成现有代码

#### vLLM 配置示例

```yaml
component:
  type: http-server
  manage:
    install:
      - bash
      - -c
      - |
        eval "$(pyenv init -)" &&
        (pyenv activate vllm 2>/dev/null || pyenv virtualenv $(python --version | cut -d' ' -f2) vllm) &&
        pyenv activate vllm &&
        pip install vllm
    start:
      - bash
      - -c
      - |
        eval "$(pyenv init -)" &&
        pyenv activate vllm &&
        python -m vllm.entrypoints.openai.api_server
          --model Qwen/Qwen2-7B-Instruct
          --port 8000
          --served-model-name qwen2-7b-instruct
          --max-model-len 2048
  port: 8000
  action:
    method: POST
    path: /v1/chat/completions
    headers:
      Content-Type: application/json
    body:
      model: qwen2-7b-instruct
      messages:
        - role: user
          content: ${input.prompt as text}
      max_tokens: 512
      temperature: ${input.temperature as number | 0.7}
      stream: true
    stream_format: json
    output: ${response[].choices[0].delta.content}
```

#### vLLM 参数

**服务器参数：**
- `--model`：模型名称或路径
- `--port`：服务器端口
- `--host`：绑定主机
- `--served-model-name`：API 的模型名称
- `--max-model-len`：最大序列长度
- `--tensor-parallel-size`：张量并行（多 GPU）
- `--dtype`：数据类型（auto、float16、bfloat16）

**推理参数：**
- `max_tokens`：生成的最大令牌数
- `temperature`：生成随机性
- `top_p`：核采样
- `streaming`：启用流式响应

### Ollama

Ollama 是在本地运行大型语言模型的简单工具。

#### Ollama 特性

- **简易安装**：一键安装
- **模型库**：预优化模型
- **低门槛**：无需复杂配置
- **REST API**：简单的 HTTP 接口

#### Ollama 自动管理（http-server 组件）

当 model-compose 自动安装和运行 Ollama 时：

```yaml
component:
  type: http-server
  manage:
    install:
      - bash
      - -c
      - |
        # macOS/Linux
        curl -fsSL https://ollama.ai/install.sh | sh
        # 下载模型
        ollama pull llama2
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/generate
  headers:
    Content-Type: application/json
  body:
    model: llama2
    prompt: ${input.prompt as text}
    stream: false
  output:
    response: ${response.response}
```

**流式示例：**

```yaml
component:
  type: http-server
  manage:
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/generate
  body:
    model: llama2
    prompt: ${input.prompt as text}
    stream: true
  stream_format: json
  output: ${response[].response}
```

**聊天 API：**

```yaml
component:
  type: http-server
  manage:
    start: [ ollama, serve ]
  port: 11434
  method: POST
  path: /api/chat
  body:
    model: llama2
    messages: ${input.messages}
  output:
    message: ${response.message.content}
```

#### 使用现有 Ollama 服务器（http-client）

当 Ollama 服务器已经在运行时：

```yaml
component:
  type: http-client
  endpoint: http://localhost:11434/api/generate
  method: POST
  body:
    model: llama2
    prompt: ${input.prompt as text}
  output:
    response: ${response.response}
```

### TGI (Text Generation Inference)

HuggingFace 的生产级推理服务器。

```yaml
component:
  type: http-client
  endpoint: http://localhost:8080/generate
  method: POST
  headers:
    Content-Type: application/json
  body:
    inputs: ${input.prompt as text}
    parameters:
      max_new_tokens: 512
      temperature: 0.7
      top_p: 0.9
  output:
    generated_text: ${response.generated_text}
```

### 框架比较

| 框架 | 优点 | 缺点 | 推荐用途 |
|-----------|------|------|-----------------|
| **vLLM** | 最佳性能，高吞吐量 | 复杂设置，仅 CUDA | 生产，大规模服务 |
| **Ollama** | 易于安装，低门槛 | 有限的模型，有限的控制 | 开发，原型设计，个人使用 |
| **TGI** | HuggingFace 集成，稳定性 | 比 vLLM 慢 | 使用 HuggingFace 生态系统时 |
| **transformers** | 最大兼容性，定制 | 性能较低 | 研究，实验，自定义模型 |

---

## 10.7 性能优化技巧

### 1. 选择适当的精度

```yaml
# 使用 GPU
component:
  type: model
  model: large-model
  precision: float16  # 或 bfloat16（现代 GPU）
  device: cuda

# 仅 CPU
component:
  type: model
  model: small-model
  precision: float32  # float32 在 CPU 上更稳定
  device: cpu
```

### 2. 使用量化

```yaml
# 当内存有限时
component:
  type: model
  model: meta-llama/Llama-2-13b-hf
  quantization: int8  # ~50% 内存减少
  device: cuda
```

### 3. 适当的批量大小

```yaml
# 优化吞吐量
component:
  type: model
  task: text-classification
  model: bert-base
  action:
    batch_size: 32  # 根据 GPU 内存调整
```

### 4. 模型缓存

```yaml
# 缓存以重用模型
component:
  type: model
  model:
    provider: huggingface
    repository: gpt2
    cache_dir: /data/model-cache  # 使用快速 SSD
```

### 5. 使用多个 GPU

```yaml
# 模型并行
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-70b-hf
  device: cuda
  device_mode: auto  # 自动分布到多个 GPU
```

### 常见性能问题和解决方案

| 问题 | 原因 | 解决方案 |
|-------|-------|----------|
| 首次运行慢 | 模型下载、编译 | 预下载模型，预热 |
| OOM（内存不足） | 模型大于 GPU 内存 | 量化，降低精度，较小批量 |
| 低吞吐量 | 批量大小小 | 增加批量大小 |
| 高延迟 | 批量大小大 | 减小批量大小，实时处理 |
| 不稳定输出 | float16 精度问题 | 使用 bfloat16 或 float32 |

---

## 10.8 按需模型加载

按需加载让模型组件**在首次使用时延迟加载**,并在**空闲或其他模型需要内存时自动卸载**。当声明的模型数量超过设备内存一次可容纳的数量时,这是自然的策略 —— 例如,三个不同的 7B 模型共享 24 GB GPU,交替使用。

该功能**按组件选择启用**。非模型组件不受影响。不启用按需加载时,模型行为与以前一致:在控制器启动时预加载,并在进程生命周期内驻留。

### 何时使用

当**满足任何**以下条件时,为组件启用按需加载:

- 多个重型模型共享一块 GPU 且不并发使用
- 某些模型频繁调用,其他偶尔调用(为活跃集合回收内存)
- 希望开发时控制器启动更快(跳过预加载)

**保持关闭**按需加载适用于始终处于热态的组件:支撑向量存储的嵌入模型、每次请求都要调用的路由分类器等。这些应预加载并常驻。

### 启用按需加载

模型组件的三个字段控制生命周期:

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  device: cuda
  preload: false            # 控制器启动时不加载
  on_demand: true           # 空闲时 / 内存压力下卸载
  demands:
    - device: cuda:0
      memory: 14GB          # 该模型每个设备需要的内存
```

- `preload`(默认 `true`)—— 控制器启动时加载。设为 `false` 则延迟到首次请求。
- `on_demand`(默认 `false`)—— 启用自动卸载。接受 `true`(使用默认值)或配置对象(见下方[调优](#按需行为调优))。
- `demands`(`on_demand: true` 时必需)—— 每个设备的声明内存。驻留管理器用此决定在需要空间时逐出哪个模型。单设备模型也可写成扁平对象:`demands: { device: cuda:0, memory: 14GB }`。

**组合:**

| `preload` | `on_demand` | 行为 |
|---|---|---|
| `true`(默认) | `false`(默认) | 启动时加载,永远驻留。**旧版默认。** |
| `false` | `false` | 首次请求时加载,之后驻留。 |
| `false` | `true` | 首次请求时加载,空闲时自动卸载。按需加载最常见形式。 |
| `true` | `true` | 启动时加载,但仍可能因内存压力被卸载。 |

### 工作方式

**启动时:** `preload: true` 的组件加载并在驻留账本中声明内存。`preload: false` 的组件只是在账本中注册并等待。日志行 `Component 'X': model will be loaded on demand` 确认组件处于等待状态。

**首次请求时:** 生命周期管理器先执行准入(检查声明内存是否能放入目标设备,必要时逐出其他按需模型),然后加载模型。耗时记录为 `Component 'X': model loaded in Ys`。后续请求复用驻留的模型。

**空闲时:** 最后一个处理中的请求完成后,启动空闲计时器(默认 **5 分钟**)。计时器触发前若无新请求到达,则卸载模型。每个新请求重置计时器。日志:`idle timeout reached, evicting model` → `model unloaded`。

**内存压力下:** 当组件请求准入而设备没有空间时,驻留管理器在该设备上挑选逐出候选 —— 优先级最低的在前,同级则最久未使用的在前 —— 卸载后再准入新请求。若无可逐出候选,请求会等待(最长 `admission_timeout`),最终以 `InsufficientMemoryError` 失败。

**设备范围:** 仅 cuda 设备被容量追踪。`cpu` 和 `mps` 被视为**无边界(unbounded)** —— 这些设备上按需的空闲卸载仍然有用,但准入从不会因内存阻塞。这符合现实:CPU RAM 压力由 OS 处理,而 Apple Silicon 统一内存并不暴露可用的"free"数值。

### 按需行为调优

`on_demand` 字段也可以是配置对象(全部字段都有默认值):

```yaml
component:
  type: model
  task: text-generation
  model: meta-llama/Llama-2-7b-hf
  device: cuda
  preload: false
  demands:
    - device: cuda:0
      memory: 14GB
  on_demand:
    priority: normal          # lowest | low | normal | high | highest
    idle_timeout: 5m          # 此时长空闲后卸载;"0s" 禁用
    cooldown_period: 30s      # 卸载后防止再被逐出的窗口
    eviction_grace_period: 10s # 加载后防止被逐出的窗口
    admission_timeout: 30s    # 此窗口内准入不成功则失败
```

- **`priority`** —— 决定逐出顺序。内存紧张时,驻留管理器先逐出优先级最低的候选。对延迟敏感的模型用 `high` 或 `highest`;后台/批量作业用 `low` 或 `lowest`。同优先级内按 LRU。
- **`idle_timeout`** —— 模型可空闲多久后自动卸载。较大值以内存换取更少重新加载。设为 `"0s"` 禁用空闲卸载(仅由内存压力逐出)。
- **`cooldown_period`** —— 模型卸载后,此窗口内不会被选为逐出候选。防止抖动(卸载→立即重载→再卸载)。
- **`eviction_grace_period`** —— 模型加载后,此窗口内不会被选为逐出候选。保护刚加载的模型在首次请求前不被赶出。
- **`admission_timeout`** —— 准入请求的最大等待。若设备在此窗口后仍满(所有候选被使用中、cooldown 或 grace 固定),请求抛出 `InsufficientMemoryError`。

时长字段接受字符串(`"5m"`、`"30s"`、`"500ms"`)或数字秒(`30`、`0.5`)。

### 一块 GPU 多个模型

```yaml
components:
  - id: generator
    type: model
    task: text-generation
    model: meta-llama/Llama-2-7b-hf
    device: cuda
    preload: false
    on_demand:
      priority: high        # 最后被逐出
      idle_timeout: 10m
    demands:
      - device: cuda:0
        memory: 14GB

  - id: classifier
    type: model
    task: text-classification
    model: distilbert-base-uncased
    device: cuda
    preload: false
    on_demand:
      priority: low         # 最先被逐出
      idle_timeout: 2m
    demands:
      - device: cuda:0
        memory: 1GB

  - id: embedder
    type: model
    task: text-embedding
    model: sentence-transformers/all-MiniLM-L6-v2
    device: cuda
    preload: true           # 始终驻留
    demands:
      - device: cuda:0
        memory: 500MB
```

在 16 GB GPU 上,此配置使 embedder 永久驻留(500 MB),按需加载 generator 或 classifier,当两者竞争时,`low` 优先级 classifier 先被卸载。

### 可观察性

按需状态转换以 `INFO` 级别记录:

| 事件 | 日志行 |
|---|---|
| 启动,无预加载 | `Component 'X': model will be loaded on demand` |
| 启动,预加载完成 | `Component 'X': model preloaded in Ys` |
| 请求后延迟加载 | `Component 'X': model loaded in Ys` |
| 空闲计时器触发 | `Component 'X': idle timeout reached, evicting model` |
| 卸载完成 | `Component 'X': model unloaded` |
| 驻留管理器逐出 | `Evicting candidate 'X' failed: ...`(仅失败时) |

生命周期状态也可通过组件的 `lifecycle_state` 属性以编程方式读取(值为 `UNLOADED` / `LOADING` / `LOADED` / `UNLOADING` / `ERROR` 之一),但主要用于调试 —— 正常运行无需检查。

### 故障排除

**`'demands' is required when 'on_demand' is enabled`** —— 按需加载需要内存提示来决定逐出。为模型使用的每个设备添加 `demands` 条目。

**`InsufficientMemoryError: admission timeout`** —— 设备在 `admission_timeout` 之后仍满。原因与补救:
- 所有候选都在使用中(counter > 0)。只能等待或增加 `admission_timeout`。
- 候选处于 `cooldown_period` 或 `eviction_grace_period`。若不担心抖动可缩短这些窗口。
- 声明的 `memory` 大于单次逐出可释放的量(例如一块 16 GB GPU 上 `cuda:0` 20 GB 的条目)。降低需求,或在 model-compose 之外释放内存。

**模型卸载过于积极** —— 提高 `idle_timeout`,或将组件改为 `preload: true` + `on_demand: false` 使其永不卸载。

**模型过频繁重载(抖动)** —— 提高 `cooldown_period` 和/或 `eviction_grace_period`,或提高此模型的 `priority` 使低优先级候选先被逐出。

**Mac / CPU:按需"工作"但内存未追踪** —— 符合预期。`cpu` 和 `mps` 在驻留账本中被视为无边界(准入不因内存阻塞)。空闲卸载仍然生效 —— 这正是在笔记本上有用的部分。

---

## 下一步

试试看：
- 测试来自 HuggingFace Hub 的各种模型
- 实验量化和精度设置
- 加载和合并 LoRA 适配器
- 使用批处理优化吞吐量

---

**下一章**：[第11章：模型训练](./11-model-training.md)
