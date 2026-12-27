# 第 4 章：组件配置

本章介绍 model-compose 中的各种组件类型、定义方法、输入/输出映射和可重用性模式。

---

## 4.1 组件类型

model-compose 提供了多种组件类型来执行不同的任务。

### 可用的组件类型

| 类型 | 用途 | 主要用例 |
|------|---------|---------------|
| `agent` | 自主 AI 代理 | 通过工作流作为工具的 ReAct 循环 |
| `http-client` | 外部 API 调用 | 集成 OpenAI、ElevenLabs 等 REST API |
| `http-server` | 提供 HTTP 服务 | 实现自定义 HTTP API 端点 |
| `websocket-client` | WebSocket 客户端 | 连接远程 WebSocket 服务器进行实时通信 |
| `websocket-server` | 提供 WebSocket 服务 | 为实时应用托管 WebSocket 端点 |
| `mcp-server` | 提供 MCP 服务 | 实现模型上下文协议服务器 |
| `mcp-client` | MCP 客户端 | 与 MCP 服务器通信 |
| `model` | 运行本地 AI 模型 | 本地模型推理，如文本生成、图像分析等 |
| `agent-memory` | 智能体对话记忆 | 基于会话的对话历史存储/窗口/摘要 |
| `model-tokenizer` | 模型分词器 | 使用模型分词器进行 token 编码、解码、计数 |
| `model-trainer` | 训练模型 | 微调、LoRA 训练 |
| `datasets` | 加载数据集 | 加载和处理训练/评估数据集 |
| `vector-processor` | 向量运算 | 对嵌入向量进行相似度、距离、top-k 排序、归一化、聚合等运算 |
| `vector-store` | 向量数据库集成 | 使用 Chroma、Milvus 等的 RAG 系统 |
| `graph-store` | 图数据库集成 | 使用 Neo4j、ArangoDB 的知识图谱、社交网络 |
| `search-engine` | 全文搜索 | 基于 SQLite FTS5 的 BM25 关键词搜索 |
| `key-value-store` | 键值存储 | 使用 Redis 进行缓存、会话管理 |
| `file-store` | 文件/对象存储 | 本地文件系统、AWS S3、GCP Storage、Azure Blob、SFTP 流式 I/O |
| `workflow` | 调用工作流 | 将其他工作流作为子程序执行 |
| `shell` | 执行 shell 命令 | 运行脚本、系统命令 |
| `text-splitter` | 分割文本 | 将文档分割成块 |
| `text-parser` | 解析结构化数据 | 从含噪声的自由文本中提取 JSON、YAML、XML、表格、列表或正则匹配 |
| `text-renderer` | 渲染模板 | 将模板字符串渲染为文本 —— 用于组装提示词及其他输出 |
| `image-processor` | 处理图像 | 图像转换、调整大小、滤镜等 |
| `image-drawing` | 在图像上绘制 | 通过 Pillow ImageDraw 绘制图形、文本和位图 — 边界框、标签、关键点、掩膜叠加 |
| `image-compressor` | 压缩图像 | 通过 Pillow、oxipng 或 pngquant 进行 PNG 压缩 |
| `image-analyzer` | 图像属性测量 | 通过 Pillow + numpy 测量亮度统计（亮度、对比度、曝光、暗度）、纹理/结构（清晰度、噪声、平坦区域）、颜色（调色板、色彩多样性）。通过 OpenCV 测量梯度、边缘结构、多尺度纹理、亮/墨结构 |
| `video-scene-detector` | 视频场景检测 | 使用 PySceneDetect、FFmpeg、TransNetV2 检测场景变化 |
| `video-gradual-scene-detector` | 检测渐变场景过渡 | 在帧序列中扫描硬切检测器漏掉的淡入淡出 / 溶解 / 擦除 / 滑动；通过 Farneback 光流门控剔除同一镜头内的平移/推拉（OpenCV） |
| `video-converter` | 视频转换 | 视频转码/格式转换（容器、编解码器、分辨率等） |
| `video-encoder` | 视频编码 | 将 PIL 帧编码为视频，或对现有视频进行再编码，支持可选音轨（ffmpeg） |
| `video-frame-extractor` | 视频帧提取 | 将视频解码为 PIL 图像帧，支持采样和时间范围 |
| `video-frame-analyzer` | 帧序列属性测量 | 通过 numpy 测量时间噪声、帧对差异、零像素比率。通过 OpenCV 测量运动帧对、重复帧 pulldown 周期（24→30 fps）、清晰度振荡（帧插值指纹） |
| `video-motion-estimator` | 帧对运动估计 | 通过 OpenCV 进行 Lucas-Kanade 特征点追踪 + RANSAC similarity 拟合：刚性运动（`zoom_per_s`、`pan_px_per_s`、inlier 比率）和 Ken Burns 检测（静态内容 + 相机移动分数） |
| `video-scene-transition-classifier` | 场景边界标注 | 将 `video-scene-detector` 检测到的各场景边界分类为 `cut`、`jump`、`dissolve`、`fade_in`、`fade_out`、`flash`、`wipe`、`slide`、`blur` 或 `unknown`（numpy）；`opencv` 驱动通过特征点追踪 + 仿射估计增加运动隐藏的切换（`whip`、`zoom`、`spin`、`shake`、`glitch`）标签 |
| `video-clipper` | 视频片段裁剪 | 通过 ffmpeg 流复制无损裁剪视频中一个或多个时间范围 |
| `video-processor` | 逐帧视频 DSP | 通过 ffmpeg 滤镜进行 resize、crop、pad、flip、rotate、变速（`setpts` + `atempo` 保持 A/V 同步） |
| `video-analyzer` | 视频属性测量 | 通过 ffmpeg 滤镜测量黑帧、冻结、亮度、运动 |
| `audio-extractor` | 音频提取 | 从视频/媒体中提取音频流 |
| `audio-converter` | 音频转换 | 音频转码/格式转换（编解码器、采样率、声道等） |
| `audio-feature-extractor` | 音频特征提取 | 用于可视化的每帧频谱带 / 波形点 |
| `audio-analyzer` | 音频电平测量 | 通过 ffmpeg 滤镜测量响度 (LUFS/LRA)、峰值、RMS/增益、削波、静音 |
| `audio-clipper` | 音频片段裁剪 | 通过 ffmpeg 流复制无损裁剪音频中一个或多个时间范围 |
| `audio-processor` | 音频 DSP 链 | 基于 pedalboard + librosa + soxr + pyloudnorm：时间/采样率（resample、speed、pitch-shift）、EQ（高/低通、bell、shelf）、动态（compressor、gate、limiter）、空间（chorus、delay、reverb）、电平（gain、normalize RMS/peak/LUFS）、编辑（裁剪/淡入淡出）、语音匿名化 |
| `model-3d-loader` | 3D 模型加载 | 将 3D 资产文件作为 `Model3DStreamResource` 加载到管道 —— 交换格式 (glb/gltf/obj/ply/stl/fbx) 使用 trimesh，`.blend` 场景使用无头 Blender（支持对象选择与修改器求值） |
| `model-3d-converter` | 3D 模型转换 | 通过 trimesh 在格式之间转换 3D 资产（glb/gltf/obj/stl/ply/dae/off/3mf） |
| `model-3d-analyzer` | 3D 模型属性分析 | 通过 trimesh（point-density 使用 scipy）在不变换资产的情况下测量其属性 —— 质心、AABB、体积、表面积、拓扑、连通分量、凸包、OBB、惯性、网格质量、空洞、主轴、曲率、点密度、颜色统计；对装配模型还可检查啮合、干涉、自由度、静力稳定性和连接强度 |
| `model-3d-assembler` | 由零件装配 3D 模型 | 按装配说明将目录中的零件通过端口对接放置；零件目录和连接规则以数据形式提供，输出携带装配图的 glTF 场景 |
| `camera-pose-estimator` | 从照片恢复相机位姿 | 基于 COLMAP/pycolmap 的 Structure-from-Motion 重建（SIFT + 增量式建图）；返回逐图像位姿以及可供 3DGS/NeRF/网格下游任务直接使用的 COLMAP 格式工作空间 |
| `media-inspector` | 检查媒体元数据 | 通过 ffprobe 或 exiftool 无需解码即可读取编解码器、时长、分辨率、EXIF/GPS 等 |
| `web-scraper` | 网页抓取 | 使用 CSS/XPath 提取网页数据 |
| `web-browser` | 浏览器自动化 | 通过 Chrome DevTools Protocol 控制浏览器 |
| `screen-capture` | 本地屏幕与音频采集 | 将桌面/区域/窗口/系统或麦克风音频作为连续编码流实时输出 |
| `audio-capture` | 本地音频采集 | 将麦克风或系统回环作为连续编码流实时输出 |
| `video-capture` | 本地摄像头采集 | 将网络摄像头、采集卡或虚拟摄像头作为连续编码流实时输出 |
| `rtmp-publisher` | 发布到 RTMP 端点 | 将视频、帧或音频实时推流到 YouTube Live、Twitch、Facebook Live 等（ffmpeg） |
| `video-playback` | 本地视频播放 | 通过 ffplay 打开原生窗口播放视频源，音频路由到系统默认输出 |

### 组件选择指南

**外部 API 集成**
- OpenAI、Anthropic 等 → `http-client`
- 自定义 REST API → `http-client`

**本地 AI 模型**
- 本地推理 → `model`
- 视觉任务（本地图像的人脸/姿态/手部/目标检测及图像分割）→ `model` 配合 `task: face-detection`、`task: pose-detection`、`task: hand-detection`、`task: object-detection` 或 `task: image-segmentation`（详见 [Model Component 参考](../../reference/compose/components/model.md)）
- 使用 vLLM、Ollama 等后端 → `http-server`
- 训练 → `model-trainer`

**数据处理**
- 对话记忆 → `agent-memory`
- 向量运算（相似度、top-k、归一化、聚合）→ `vector-processor`
- 向量存储 → `vector-store`
- 图存储 → `graph-store`
- 全文搜索 → `search-engine`
- 键值存储 → `key-value-store`
- 文本分割 → `text-splitter`
- 从自由文本提取结构化数据（JSON/YAML/XML/表格/列表/正则）→ `text-parser`
- 提示词 / 文本模板渲染（将模板字符串渲染为文本）→ `text-renderer`
- 图像处理（调整大小、裁剪、滤镜、叠加、区域马赛克/填充）→ `image-processor`
- 图像绘制（边界框、标签、关键点、掩膜叠加）→ `image-drawing`
- 图像压缩 (PNG) → `image-compressor`
- 图像分析（亮度、对比度、清晰度/模糊、曝光削波、暗度、噪声、平坦区域、调色板、色彩多样性、梯度、边缘结构、多尺度纹理、亮/墨结构）→ `image-analyzer`
- 视频场景检测 → `video-scene-detector`
- 渐变场景过渡（硬切检测器漏掉的淡入淡出 / 溶解 / 擦除 / 滑动） → `video-gradual-scene-detector`
- 视频帧提取 → `video-frame-extractor`
- 帧序列分析（时间噪声、帧对差异、零像素比率、运动帧对、pulldown 周期、清晰度振荡）→ `video-frame-analyzer`
- 帧对运动估计（刚性 zoom/pan 速率、Ken Burns 检测）→ `video-motion-estimator`
- 场景过渡标注（将 `video-scene-detector` 检测到的边界分类为 cut/jump/dissolve/fade/flash/wipe/slide/blur；opencv 驱动追加 whip/zoom/spin/shake/glitch）→ `video-scene-transition-classifier`
- 视频编码（帧 → 视频，或再编码）→ `video-encoder`
- 视频 / 音频裁剪（无损裁切时间范围）→ `video-clipper` / `audio-clipper`
- 逐帧视频 DSP（resize、crop、pad、flip、rotate、音视频同步变速）→ `video-processor`
- 视频分析（黑帧、冻结、亮度、运动）→ `video-analyzer`
- 音频特征提取（可视化用频谱 / 波形）→ `audio-feature-extractor`
- 音频分析（响度、峰值、增益、削波、静音检测）→ `audio-analyzer`
- 音频 DSP（变速 / 移调、EQ、压缩器、归一化、静音裁剪、淡入淡出、语音匿名化）→ `audio-processor`
- 媒体元数据检查（编解码器、时长、EXIF/GPS 等）→ `media-inspector`
- 3D 模型加载（glb/gltf/obj/ply/stl/fbx/.blend 转为标准 `Model3DStreamResource`；Blender 驱动支持场景对象/集合选择与修改器求值）→ `model-3d-loader`
- 3D 模型格式转换（glb/gltf/obj/stl/ply/dae/off/3mf）→ `model-3d-converter`
- 3D 模型属性分析（质心、AABB、体积、表面积、拓扑、连通分量、凸包、OBB、惯性、网格质量、空洞、主轴、曲率、点密度、颜色统计）→ `model-3d-analyzer`
- 通过端口装配零件，再检查啮合、碰撞、自由度、倾倒和连接强度 → `model-3d-assembler` + `model-3d-analyzer`
- 从照片恢复相机位姿（基于 COLMAP 的 Structure-from-Motion；为 3DGS/NeRF/网格管线生成 COLMAP 格式工作空间）→ `camera-pose-estimator`
- 网页抓取 → `web-scraper`

**浏览器自动化**
- 浏览器控制 (CDP) → `web-browser`

**实时采集**
- 本地屏幕 / 区域 / 窗口 / 系统音频作为实时源 → `screen-capture`
- 本地麦克风或系统音频作为实时源 → `audio-capture`
- 本地摄像头 / 采集卡 / 虚拟摄像头作为实时源 → `video-capture`

**实时直播**
- 将视频、帧或音频推送到 RTMP 端点（YouTube Live、Twitch、Facebook Live 等）→ `rtmp-publisher`

**本地播放**
- 在主机上的原生窗口中播放视频文件 / URL / 流 → `video-playback`

**AI 代理**
- 使用工具的自主代理 → `agent`

**工作流组合**
- 子工作流 → `workflow`
- 系统任务 → `shell`

---

## 4.2 定义组件

### 基本结构

所有组件都遵循以下基本结构：

```yaml
components:
  - id: unique-component-id
    type: component-type
    # 类型特定的设置...
    output:
      # 输出映射...
```

### 必需属性

- `id`: 唯一的组件标识符
- `type`: 组件类型

### 可选属性

- `output`: 输出数据映射
- `actions`: 多个动作定义（多动作组件）

### 单动作组件 vs 多动作组件

组件可以定义为单动作或多动作。

#### 单动作组件

只执行一个任务的组件，将操作相关字段包装在 `action:` 下：

```yaml
components:
  - id: send-email
    type: http-client
    action:
      endpoint: https://api.email.com/send
      method: POST
      headers:
        Authorization: Bearer ${env.EMAIL_API_KEY}
      body:
        to: ${input.to}
        subject: ${input.subject}
        body: ${input.body}
      output: ${response}
```

使用方式：
```yaml
workflow:
  jobs:
    - component: send-email
      input:
        to: "user@example.com"
        subject: "Welcome"
        body: "Hello!"
```

#### 多动作组件

在单个组件中定义多个任务：

```yaml
components:
  - id: email-service
    type: http-client
    base_url: https://api.email.com
    headers:
      Authorization: Bearer ${env.EMAIL_API_KEY}
      Content-Type: application/json
    actions:
      - id: send
        path: /send
        method: POST
        body:
          to: ${input.to}
          subject: ${input.subject}
          body: ${input.body}
        output: ${response}

      - id: get-status
        path: /status/${input.message_id}
        method: GET
        output: ${response.status}

      - id: list-templates
        path: /templates
        method: GET
        output: ${response.templates}
```

使用方式：
```yaml
workflow:
  jobs:
    - id: send
      component: email-service
      action: send
      input:
        to: "user@example.com"
        subject: "Welcome"
        body: "Hello!"
      output:
        message_id: ${output.id}

    - id: check
      component: email-service
      action: get-status
      input:
        message_id: ${jobs.send.output.message_id}
```

#### 何时使用多动作？

**适合使用多动作的情况：**
- 使用同一 API 服务的多个端点
- 共享通用的身份验证/请求头
- 逻辑上相关的任务分组

**适合使用单动作的情况：**
- 简单且独立的任务
- 特定任务的有限重用
- 快速原型开发

---

## 4.3 输入/输出映射

### 输入映射

如何将数据传递给组件：

#### 方法 1: 直接映射

```yaml
components:
  - id: translator
    type: http-client
    action:
      endpoint: https://api.translate.com/v1/translate
      body:
        text: ${input.text}
        target_lang: ${input.language}
```

在工作流中使用：
```yaml
workflow:
  jobs:
    - component: translator
      input:
        text: "Hello"
        language: "ko"
```

#### 方法 2: 传递整个输入

```yaml
components:
  - id: processor
    type: http-client
    action:
      endpoint: https://api.example.com/process
      body: ${input}  # 原样传递整个输入
```

### 输出映射

如何提取组件结果：

#### 基本输出

```yaml
components:
  - id: chatgpt
    type: http-client
    action:
      endpoint: https://api.openai.com/v1/chat/completions
      body:
        model: gpt-4o
        messages: ${input.messages}
      output:
        content: ${response.choices[0].message.content}
        tokens: ${response.usage.total_tokens}
```

在工作流中使用：
```yaml
workflow:
  jobs:
    - component: chatgpt
      output:
        answer: ${output.content}  # 组件输出的 content 字段
        usage: ${output.tokens}     # 组件输出的 tokens 字段
```

#### 完整响应输出

```yaml
components:
  - id: api-call
    type: http-client
    action:
      endpoint: https://api.example.com/data
      output: ${response}  # 完整响应
```

#### 带类型转换

```yaml
components:
  - id: image-gen
    type: http-client
    action:
      endpoint: https://api.images.com/generate
      output: ${response.image as image/png;base64}
```

### 输入/输出流示例

```yaml
components:
  - id: step1
    type: http-client
    action:
      endpoint: https://api1.com/process
      body:
        data: ${input.raw_data}
      output:
        processed: ${response.result}

  - id: step2
    type: http-client
    action:
      endpoint: https://api2.com/analyze
      body:
        data: ${input.processed_data}
      output:
        analysis: ${response.insights}

workflow:
  jobs:
    - id: process
      component: step1
      input:
        raw_data: ${input.data}
      output:
        result: ${output.processed}

    - id: analyze
      component: step2
      input:
        processed_data: ${jobs.process.output.result}
      output:
        final: ${output.analysis}
```

---

## 4.4 可重用性模式

### 模式 1: 按模型分离组件

通过按模型或服务分离组件来分配明确的职责：

```yaml
components:
  # OpenAI GPT-4o 专用
  - id: gpt4o
    type: http-client
    action:
      endpoint: https://api.openai.com/v1/chat/completions
      headers:
        Authorization: Bearer ${env.OPENAI_API_KEY}
        Content-Type: application/json
      body:
        model: gpt-4o
        messages: ${input.messages}
        temperature: ${input.temperature | 0.7}
      output:
        content: ${response.choices[0].message.content}
        tokens: ${response.usage.total_tokens}

  # Anthropic Claude 专用
  - id: claude
    type: http-client
    action:
      endpoint: https://api.anthropic.com/v1/messages
      headers:
        x-api-key: ${env.ANTHROPIC_API_KEY}
        anthropic-version: "2023-06-01"
        Content-Type: application/json
      body:
        model: claude-3-5-sonnet-20241022
        messages: ${input.messages}
        max_tokens: ${input.max_tokens | 1024}
      output:
        content: ${response.content[0].text}

  # TTS 专用
  - id: elevenlabs-tts
    type: http-client
    action:
      endpoint: https://api.elevenlabs.io/v1/text-to-speech/${input.voice_id}
      headers:
        xi-api-key: ${env.ELEVENLABS_API_KEY}
        Content-Type: application/json
      body:
        text: ${input.text}
        model_id: eleven_multilingual_v2
      output: ${response as base64}
```

### 模式 2: 多动作组件

为一个服务定义多个动作：

```yaml
components:
  - id: slack
    type: http-client
    base_url: https://slack.com/api
    headers:
      Authorization: Bearer ${env.SLACK_TOKEN}
    actions:
      - id: send-message
        path: /chat.postMessage
        method: POST
        body:
          channel: ${input.channel}
          text: ${input.text}
        output: ${response}

      - id: list-channels
        path: /conversations.list
        method: GET
        output: ${response.channels}

      - id: get-user
        path: /users.info
        method: GET
        params:
          user: ${input.user_id}
        output: ${response.user}
```

使用方式：
```yaml
workflow:
  jobs:
    - id: send
      component: slack
      action: send-message
      input:
        channel: "#general"
        text: "Hello!"

    - id: list
      component: slack
      action: list-channels
```

### 模式 3: 组件链

通过组合小组件来构建复杂逻辑：

```yaml
components:
  - id: fetch-data
    type: http-client
    action:
      endpoint: https://api.data.com/fetch
      output: ${response.data}

  - id: process-data
    type: shell
    command: [python, process.py, ${input.data}]
    output:
      result: ${stdout}

  - id: save-result
    type: http-client
    action:
      endpoint: https://api.storage.com/save
      method: POST
      body:
        data: ${input.data}
      output: ${response}

workflow:
  jobs:
    - id: fetch
      component: fetch-data
      output:
        raw: ${output}

    - id: process
      component: process-data
      input:
        data: ${jobs.fetch.output.raw}
      output:
        processed: ${output.result}

    - id: save
      component: save-result
      input:
        data: ${jobs.process.output.processed}
```

结构图：
```mermaid
graph LR
    fetch["作业: fetch"]
    process["作业: process"]
    save["作业: save"]

    fetch -->|原始数据| process
    process -->|处理后的数据| save

    fetch -.-> comp1[[组件:<br/>fetch-data]]
    process -.-> comp2[[组件:<br/>process-data]]
    save -.-> comp3[[组件:<br/>save-result]]
```

### 模式 4: 环境特定组件

根据环境使用不同的端点：

```yaml
# base.yml
components:
  - id: api-client
    type: http-client
    action:
      endpoint: ${env.API_ENDPOINT}/process
      headers:
        Authorization: Bearer ${env.API_KEY}
      body: ${input}
      output: ${response}
```

```bash
# 开发环境
export API_ENDPOINT=https://dev-api.example.com
export API_KEY=dev-key
model-compose up

# 生产环境
export API_ENDPOINT=https://api.example.com
export API_KEY=prod-key
model-compose up
```

### 模式 5: 工作流模块化

将工作流作为组件重用：

```yaml
components:
  - id: preprocess
    type: workflow
    workflow: preprocessing

workflows:
  - id: preprocessing
    jobs:
      - id: clean
        component: data-cleaner
      - id: normalize
        component: normalizer

  - id: main
    jobs:
      - id: preprocess
        component: preprocess
        input: ${input.raw_data}

      - id: analyze
        component: analyzer
        input: ${jobs.preprocess.output}
```

结构图：
```mermaid
graph LR
    subgraph main["工作流: main"]
        direction TB
        job1["作业: preprocess"]
        job2["作业: analyze"]
    end

    subgraph wf2["工作流: preprocessing"]
        direction TB
        job3["作业: clean"]
        job4["作业: normalize"]
    end

    comp1[[组件:<br/>preprocess]]

    job1 -.->|①| comp1
    comp1 -.->|②| wf2
    job3 -->|③| job4
    wf2 -.->|④| job1
    job1 -->|⑤| job2
```

---

## 4.5 运行时配置

组件可以在不同的运行时环境中执行，具体取决于您的需求。运行时决定了组件在何处以及如何运行。

### 可用的运行时

model-compose 支持四种运行时类型：

| 运行时 | 隔离级别 | 速度 | 开销 | 适用场景 |
|--------|---------|------|------|---------|
| `embedded` | 无 | 快 | 最小 | 轻量级任务，默认选择 |
| `process` | 进程级 | 中等 | 中等 | 重型模型，GPU 隔离 |
| `virtualenv` | 进程 + 依赖 | 中等（首次较慢） | 中等 | 各组件独立的 Python 版本或依赖冲突 |
| `docker` | 容器级 | 慢 | 高 | 生产部署 |

### Embedded 运行时（默认）

在与控制器相同的进程中运行组件。

```yaml
components:
  - id: text-generator
    type: model
    runtime: embedded  # 或省略（embedded 是默认值）
    task: text-generation
    model: gpt2
```

**使用场景：**
- 简单的 API 调用
- 轻量级模型
- 需要快速响应
- 开发和测试

### Process 运行时

在独立的 Python 进程中运行组件，具有隔离的内存。

```yaml
components:
  - id: heavy-model
    type: model
    runtime: process
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**使用场景：**
- 大型模型（70B+ 参数）
- 多 GPU 利用
- 阻塞操作
- 需要崩溃隔离

**高级配置：**

```yaml
components:
  - id: model-gpu-0
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "0"
      start_timeout: 120
      stop_timeout: 30
    task: image-generation
    model: stabilityai/stable-diffusion-xl-base-1.0
```

**多 GPU 示例：**

```yaml
components:
  - id: model-gpu-0
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "0"
    model: gpt2-large

  - id: model-gpu-1
    type: model
    runtime:
      type: process
      env:
        CUDA_VISIBLE_DEVICES: "1"
    model: stabilityai/stable-diffusion-v1-5

workflows:
  - id: multi-gpu-workflow
    jobs:
      - id: text
        component: model-gpu-0
        action: generate
      - id: image
        component: model-gpu-1
        action: generate
```

### Virtualenv 运行时

在隔离的 Python 虚拟环境中运行组件，使每个组件可以拥有独立的依赖栈，而无需使用 Docker。

```yaml
components:
  - id: training-job
    type: shell
    runtime: virtualenv
    command: [python, train.py]
```

**使用场景：**
- 需要固定特定 Python 版本的组件
- pip 依赖与主机或其他组件冲突
- 需要比 Docker 更轻量但比普通子进程更强的隔离

**工作原理：**
- 在 `.runtime/components/<id>/venv` 路径下创建 venv（可通过 `path` 配置）
- model-compose 会复制主机的 `mindor` 源码，并将 `requirements.txt` 安装到 venv 中
- 工作进程在 venv 的 Python 上运行，并通过管道通道与控制器通信
- 首次启动较慢（pip install），后续启动在主机 `mindor` 版本未变化时跳过重新注入

**高级配置：**

```yaml
components:
  - id: training-job
    type: shell
    runtime:
      type: virtualenv
      driver: pyenv          # 'python'（当前解释器）或 'pyenv'（指定版本）
      python: "3.12.0"       # 当 driver 为 'pyenv' 时必填
      path: .venv/training   # 默认值：.runtime/components/<id>/venv
      env:
        CUDA_VISIBLE_DEVICES: "0"
      start_timeout: 300s
      stop_timeout: 30s
    command: [python, train.py]
```

如需强制重新安装，请删除 `.runtime/components/<id>/`（或 `path` 指定路径）下的 venv 目录。

### Docker 运行时

在隔离的 Docker 容器中运行组件。

```yaml
components:
  - id: isolated-model
    type: model
    runtime: docker
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**使用场景：**
- 生产部署
- 安全关键型工作负载
- 可重现的环境
- 多租户场景

### 运行时选择指南

**Embedded** → 大多数用例从这里开始
**Process** → 当需要隔离或重型工作负载时升级
**Virtualenv** → 当组件需要独立的 Python 版本或 pip 依赖时选择
**Docker** → 用于生产和安全要求

---

## 4.6 组件最佳实践

### 1. 清晰的命名

```yaml
# 好的示例
- id: openai-gpt4o-chat
- id: elevenlabs-tts-multilingual
- id: slack-send-message

# 不好的示例
- id: comp1
- id: api
- id: process
```

### 2. 记录输入/输出

```yaml
components:
  - id: translator
    type: http-client
    # 输入: { text: string, target_lang: string }
    # 输出: { translated: string, detected_lang: string }
    action:
      endpoint: https://api.translate.com/v1/translate
      body:
        text: ${input.text}
        target: ${input.target_lang}
      output:
        translated: ${response.translation}
        detected_lang: ${response.source_language}
```

### 3. 使用环境变量

```yaml
# 好的示例 - 使用环境变量
components:
  - id: api-client
    type: http-client
    action:
      endpoint: ${env.API_ENDPOINT}
      headers:
        Authorization: Bearer ${env.API_KEY}

# 不好的示例 - 硬编码
components:
  - id: api-client
    type: http-client
    action:
      endpoint: https://api.example.com
      headers:
        Authorization: Bearer sk-hardcoded-key
```

---

## 下一步

尝试以下内容：
- 实验不同的组件类型
- 构建可重用的组件库
- 将复杂的工作流分解为小组件

---

**下一章**: [5. 编写工作流](./05-writing-workflows.md)
