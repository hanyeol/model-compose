# 15. 系统集成

本章介绍用于与外部系统集成的监听器和网关。

---

## 15.1 监听器概述

监听器是用于与外部系统通信的 HTTP 服务器。有两种类型：

### 监听器类型

**1. HTTP 回调 (http-callback)**
- 接收来自外部服务的**异步回调**，并将结果传递给**等待中的工作流**
- 使用场景：异步 API 集成（图像生成、视频处理、支付处理等）
- 行为：工作流在等待回调时暂停

**2. HTTP 触发器 (http-trigger)**
- 接收来自外部来源的 HTTP 请求，并**立即启动工作流**
- 使用场景：接收 Webhook、提供 REST API 端点
- 行为：每个请求启动一个新的工作流实例

### 对比

| 功能 | HTTP 回调 | HTTP 触发器 |
|---------|--------------|--------------|
| **用途** | 接收异步任务结果 | 启动工作流 |
| **工作流** | 已在运行（等待状态） | 新启动 |
| **响应** | 传递给等待中的工作流 | 立即启动工作流 |
| **示例** | 外部 API 回调、支付完成 | Webhook 接收、REST API |
| **标识符** | 通过 `identify_by` 匹配等待中的工作流 | 总是启动新工作流 |

---

## 15.2 HTTP 回调监听器

HTTP 回调监听器接收来自外部服务的异步回调。当与在任务完成后将结果发送到回调 URL 的服务集成时很有用。

### 15.2.1 HTTP 回调概述

许多外部服务不会立即返回结果，而是将任务排队并稍后将结果发送到回调 URL：

1. 客户端向外部服务发送任务请求（包括回调 URL）
2. 外部服务立即返回任务 ID
3. 外部服务在后台处理任务
4. 完成后，向回调 URL 发送结果
5. 监听器接收回调并将结果传递给等待中的工作流

### 15.2.2 基本 HTTP 回调配置

**简单回调监听器：**

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /callback
  method: POST
```

这将在 `http://0.0.0.0:8090/callback` 创建一个接受 POST 请求的端点。

### 15.2.3 回调端点配置

**单个回调端点：**

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /webhook/completed      # 回调路径
  method: POST                  # HTTP 方法
  identify_by: ${body.task_id}  # 任务标识符
  status: ${body.status}        # 状态字段
  success_when:                 # 成功状态值
    - "completed"
    - "success"
  fail_when:                    # 失败状态值
    - "failed"
    - "error"
  result: ${body.result}        # 结果提取路径
```

**多个回调端点：**

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  base_path: /webhooks  # 通用基础路径
  callbacks:
    # 图像生成完成回调
    - path: /image/completed
      method: POST
      identify_by: ${body.request_id}
      status: ${body.status}
      success_when: ["completed"]
      fail_when: ["failed"]
      result: ${body.image_url}

    # 视频处理完成回调
    - path: /video/completed
      method: POST
      identify_by: ${body.task_id}
      status: ${body.state}
      success_when: ["done"]
      fail_when: ["error", "timeout"]
      result: ${body.output}

    # 通用任务完成回调
    - path: /task/callback
      method: POST
      identify_by: ${body.id}
      result: ${body.data}
```

### 15.2.4 回调字段说明

| 字段 | 说明 | 必需 | 默认值 |
|-------|-------------|----------|---------|
| `path` | 回调端点路径 | 是 | - |
| `method` | HTTP 方法 | 否 | `POST` |
| `identify_by` | 任务标识字段路径 | 否 | `__callback__` |
| `status` | 状态检查字段路径 | 否 | - |
| `success_when` | 成功状态值列表 | 否 | - |
| `fail_when` | 失败状态值列表 | 否 | - |
| `result` | 结果提取字段路径 | 否 | 整个 body |
| `bulk` | 在单个请求中处理多个项目 | 否 | `false` |
| `item` | 批量模式下的项目提取路径 | 否 | - |

### 15.2.5 批量回调处理

当在单个回调请求中接收多个任务的结果时：

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /batch/completed
  method: POST
  bulk: true                    # 启用批量模式
  item: ${body.results}         # 结果数组路径
  identify_by: ${item.task_id}  # 每个项目的标识符
  status: ${item.status}
  success_when: ["completed"]
  result: ${item.data}
```

回调请求示例：
```json
{
  "results": [
    {
      "task_id": "task-1",
      "status": "completed",
      "data": {"url": "https://example.com/result1.png"}
    },
    {
      "task_id": "task-2",
      "status": "completed",
      "data": {"url": "https://example.com/result2.png"}
    }
  ]
}
```

### 15.2.6 高级 HTTP 回调配置

**并发控制：**

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  max_concurrent_count: 10  # 最大并发回调处理数
  path: /callback
  method: POST
```

**运行时配置：**

```yaml
listener:
  type: http-callback
  runtime: native  # 或 docker
  host: 0.0.0.0
  port: 8090
  path: /callback
```

### 15.2.7 HTTP 回调工作原理

监听器接收来自外部服务的回调并将结果传递给等待中的工作流。

**基本结构：**

```yaml
listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /callback
  identify_by: ${body.task_id}  # 识别哪个工作流
  result: ${body.result}        # 提取结果
```

**工作流执行流程：**

```mermaid
sequenceDiagram
    participant W as 工作流
    participant L as 监听器<br/>(端口 8090)
    participant E as 外部服务

    Note over W,E: 1. 任务请求
    W->>E: POST /api/process<br/>{data, callback_url: "http://localhost:8090/callback"}
    E-->>W: 202 已接受<br/>{task_id: "task-123"}

    Note over W: 2. 等待回调<br/>(工作流暂停)

    Note over E: 3. 后台处理<br/>(异步任务执行)

    Note over E,L: 4. 完成后回调
    E->>L: POST http://localhost:8090/callback<br/>{task_id: "task-123", status: "completed", result: {...}}

    Note over L: 5. 回调处理
    L->>L: 通过 identify_by<br/>搜索等待中的工作流<br/>(task_id: "task-123")

    Note over L,W: 6. 结果传递
    L->>W: 传递结果

    Note over W: 7. 工作流恢复<br/>(执行下一步)
```

**分步说明：**

1. **工作流启动**：向外部服务发送请求（包括回调 URL）
2. **立即响应**：外部服务返回任务 ID
3. **等待状态**：工作流暂停等待回调
4. **后台处理**：外部服务执行异步任务
5. **发送回调**：完成后，向回调 URL 发送结果
6. **监听器接收**：监听器接收回调并使用 `identify_by` 查找工作流
7. **工作流恢复**：将结果传递给工作流并执行下一步

**重要提示**：监听器仅在本地端口上运行。要从外部来源访问，您需要一个**网关**（第 15.4 节）。第 **15.5 节**涵盖了使用网关的完整示例。

### 15.2.8 回调数据映射

监听器可以从回调请求中提取和映射各种字段。

**单字段提取：**

```yaml
listener:
  path: /webhook
  identify_by: ${body.task_id}
  result: ${body.output.url}  # 嵌套字段访问
```

**多字段提取：**

```yaml
listener:
  path: /webhook
  identify_by: ${body.task_id}
  result:
    url: ${body.output.url}
    width: ${body.output.width}
    height: ${body.output.height}
    size: ${body.output.file_size}
```

**使用查询参数：**

```yaml
listener:
  path: /webhook
  identify_by: ${query.task_id}  # 从 URL 查询提取
  result: ${body}
```

回调请求示例：
```
POST http://localhost:8090/webhook?task_id=task-123
Content-Type: application/json

{
  "status": "completed",
  "output": {
    "url": "https://example.com/result.png"
  }
}
```

---

## 15.3 HTTP 触发器监听器

HTTP 触发器监听器接收来自外部来源的 HTTP 请求并立即启动工作流。可用作 REST API 端点或 Webhook 接收器。

### 15.3.1 HTTP 触发器概述

HTTP 触发器在以下情况下很有用：

- 从外部系统接收 Webhook（GitHub、Slack、Discord 等）
- 提供 REST API 端点
- 手动触发工作流
- 事件驱动的自动化需求

**与 HTTP 回调的区别：**
- HTTP 回调：将结果传递给已在运行的工作流
- HTTP 触发器：启动新的工作流实例

### 15.3.2 基本 HTTP 触发器配置

**简单触发器监听器：**

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  path: /trigger/my-workflow
  method: POST
  workflow: my-workflow
  input:
    data: ${body.data}
```

这将在 `http://0.0.0.0:8091/trigger/my-workflow` 创建一个端点，在接收到 POST 请求时启动 `my-workflow`。

### 15.3.3 触发器端点配置

**单个触发器端点：**

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  path: /webhooks/deploy
  method: POST
  workflow: deployment-workflow
  input:
    repository: ${body.repository.name}
    branch: ${body.ref}
    commit: ${body.head_commit.id}
```

**多个触发器端点：**

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  base_path: /api
  triggers:
    # GitHub 推送事件
    - path: /github/push
      method: POST
      workflow: ci-build
      input:
        repository: ${body.repository.name}
        branch: ${body.ref}
        pusher: ${body.pusher.name}

    # Slack 斜杠命令
    - path: /slack/command
      method: POST
      workflow: slack-handler
      input:
        command: ${body.command}
        text: ${body.text}
        user: ${body.user_name}
        channel: ${body.channel_id}

    # 手动触发
    - path: /manual/process
      method: POST
      workflow: data-processing
      input:
        file_url: ${body.file_url}
        options: ${body.options}
```

### 15.3.4 触发器字段说明

| 字段 | 说明 | 必需 | 默认值 |
|-------|-------------|----------|---------|
| `path` | 触发器端点路径 | 是 | - |
| `method` | HTTP 方法 | 否 | `POST` |
| `workflow` | 要执行的工作流 ID | 是 | - |
| `input` | 工作流输入映射 | 否 | 整个 body |
| `bulk` | 在单个请求中执行多个工作流 | 否 | `false` |
| `item` | 批量模式下的项目提取路径 | 否 | - |

### 15.3.5 批量触发器处理

一次处理多个项目，为每个项目执行工作流：

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  path: /batch/process
  method: POST
  bulk: true
  item: ${body.items}
  workflow: item-processor
  input:
    item_id: ${item.id}
    data: ${item.data}
```

请求示例：
```json
{
  "items": [
    {"id": "item-1", "data": {"name": "Product A"}},
    {"id": "item-2", "data": {"name": "Product B"}},
    {"id": "item-3", "data": {"name": "Product C"}}
  ]
}
```

此请求启动 3 个独立的工作流实例。

### 15.3.6 HTTP 触发器工作原理

**基本结构：**

```yaml
listener:
  type: http-trigger
  port: 8091
  path: /webhook
  workflow: my-workflow
  input:
    data: ${body.data}
```

**执行流程：**

```mermaid
sequenceDiagram
    participant E as 外部系统
    participant T as HTTP 触发器<br/>(端口 8091)
    participant W as 工作流引擎

    Note over E,W: 1. 接收 HTTP 请求
    E->>T: POST http://localhost:8091/webhook<br/>{data: "example"}

    Note over T: 2. 输入映射
    T->>T: input.data = body.data

    Note over T,W: 3. 启动工作流
    T->>W: run_workflow("my-workflow", {data: "example"})

    Note over W: 4. 执行工作流<br/>(异步，后台)

    Note over T,E: 5. 立即响应
    T-->>E: 200 OK<br/>{status: "triggered"}

    Note over W: 6. 工作流完成<br/>(独立于触发器运行)
```

**分步说明：**

1. **接收请求**：外部系统向触发器端点发送 HTTP 请求
2. **输入映射**：根据 `input` 配置将请求数据转换为工作流输入
3. **启动工作流**：异步启动新的工作流实例
4. **立即响应**：立即返回响应而不等待工作流完成
5. **后台执行**：工作流独立运行至完成

**重要提示**：HTTP 触发器仅启动工作流并立即返回。要接收工作流结果，您需要单独的机制（HTTP 回调、数据库查询等）。

### 15.3.7 输入数据映射

您可以将 HTTP 请求中的各种字段映射到工作流输入。

**Body 字段提取：**

```yaml
listener:
  type: http-trigger
  path: /webhook
  workflow: my-workflow
  input:
    name: ${body.user.name}
    email: ${body.user.email}
    action: ${body.action}
```

**使用查询参数：**

```yaml
listener:
  type: http-trigger
  path: /webhook
  workflow: my-workflow
  input:
    token: ${query.token}
    mode: ${query.mode}
    data: ${body}
```

请求示例：
```
POST http://localhost:8091/webhook?token=abc123&mode=test
Content-Type: application/json

{
  "user": "john",
  "action": "process"
}
```

**复杂映射：**

```yaml
listener:
  type: http-trigger
  path: /webhook
  workflow: my-workflow
  input:
    auth:
      token: ${query.token}
      user: ${body.user}
    payload:
      data: ${body.data}
      timestamp: ${body.timestamp}
```

### 15.3.8 实际示例

**GitHub Webhook 处理：**

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  path: /github/webhook
  method: POST
  workflow: github-ci
  input:
    event: ${body.action}
    repository: ${body.repository.full_name}
    branch: ${body.pull_request.head.ref}
    author: ${body.pull_request.user.login}

workflow:
  id: github-ci
  title: GitHub CI Pipeline
  jobs:
    - id: checkout
      component: git-clone
      input:
        repository: ${input.repository}
        branch: ${input.branch}

    - id: test
      component: run-tests
      depends_on: [checkout]

    - id: notify
      component: github-status
      depends_on: [test]
      input:
        status: ${jobs.test.output.success}
```

**Slack Webhook 处理：**

```yaml
listener:
  type: http-trigger
  host: 0.0.0.0
  port: 8091
  path: /slack/events
  method: POST
  workflow: slack-bot
  input:
    event_type: ${body.event.type}
    user: ${body.event.user}
    channel: ${body.event.channel}
    text: ${body.event.text}

workflow:
  id: slack-bot
  title: Slack Bot Handler
  jobs:
    - id: process-message
      component: nlp-analyzer
      input:
        text: ${input.text}

    - id: reply
      component: slack-client
      depends_on: [process-message]
      input:
        channel: ${input.channel}
        text: "Processing complete: ${jobs.process-message.output.result}"
```

---

## 15.3-1 VoIP 触发器监听器

`voip-trigger` 监听器为每一个来电运行一个工作流。Asterisk 负责电话通信，并通过 WebSocket 将通话音频流式传输到监听器；工作流则通过 `voip-channel` 组件与呼叫方进行通信。

```yaml
listeners:
  - type: voip-trigger
    driver: asterisk
    port: 8092
    path: /calls
    workflow: echo-call
    input:
      call_id: ${call.id}

components:
  - id: phone
    type: voip-channel
    driver: asterisk
    actions:
      - id: listen
        method: receive
        call: ${input.call_id}
      - id: speak
        method: send
        call: ${input.call_id}
        audio: ${input.audio}
```

| 监听器字段 | 默认值 | 说明 |
|---|---|---|
| `host`、`port`、`path` | `127.0.0.1`、`8092`、`/` | Asterisk 连接的位置 |
| `username`、`password` | 无 | Asterisk 必须提供的凭据 |
| `auto_answer` | `true` | 来电时自动接听；为 `false` 时则持续响铃，直到执行 `answer` 动作 |
| `hangup_on_finish` | `true` | 工作流结束时挂断通话 |
| `max_concurrent_count` | `0` | 拒接超过此数量的通话；`0` 表示不限制 |

在 `input` 中可以使用 `${call.id}`、`${call.caller}`、`${call.callee}`、`${call.channel_id}` 和 `${call.sample_rate}`。

| `voip-channel` 方法 | 结果 |
|---|---|
| `dial` | `id` 和 `status`：`answered`、`no-answer`、`busy`、`declined`、`unavailable` 或 `failed` |
| `answer` | 通话详情 |
| `receive` | 呼叫方语音的 PCM 流，直到通话结束 |
| `send` | `status`：`completed`、`interrupted`（已刷新）或 `ended`（已挂断） |
| `flush` | 停止当前的 `send` 并丢弃尚未播出的音频 |
| `hangup` | 无 |

要发起外呼，请为组件添加 `manager` 连接并使用 `dial`。监听器仍然是必需的，因为它同时负责外呼通话的音频；省略其 `workflow` 即可拒接来电。

```yaml
components:
  - id: phone
    type: voip-channel
    driver: asterisk
    manager:
      username: model-compose
      password: ${env.ASTERISK_MANAGER_PASSWORD}
    actions:
      - id: dial
        method: dial
        to: PJSIP/${input.number}@trunk
        caller_id: ${input.caller_id}
        timeout: 30s
```

未被接听是一种结果，而不是错误，因此请通过 `if` 或 `switch` 作业根据 `status` 进行分支处理。发起通话的工作流结束时会挂断通话，除非 `hangup_on_finish` 为 `false`；当一个工作流需要发起多次通话时，请显式地挂断。

有关 Asterisk 侧的配置，请参阅 `examples/integrations/voip`。

---

## 15.4 网关 - HTTP 隧道

网关是用于将本地运行的服务暴露到互联网的隧道服务。在开发中测试 Webhook 或需要外部访问本地服务时很有用。

### 15.4.1 网关概述

在以下场景中需要网关：

- 在本地开发中测试外部 Webhook
- 暴露防火墙后的服务
- 需要临时公共 URL
- 外部服务需要回调 URL

**支持的网关：**

| 类型 | 特点 | 使用场景 |
|------|------|----------|
| **HTTP 隧道 (ngrok)** | 设置简单，临时 URL | 本地开发，快速测试 |
| **HTTP 隧道 (Cloudflare)** | 免费无限制，高可靠性 | 本地开发，持续测试 |
| **SSH 隧道** | 自有服务器，固定地址 | 企业环境，生产就绪 |

### 15.4.2 HTTP 隧道 - ngrok

ngrok 是一个隧道服务，通过公共 URL 暴露本地服务器。

**基本配置（单端口）：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port: 8080  # 要隧道的本地端口
```

这将通过 ngrok 公共 URL 暴露本地端口 8080。

**多端口配置：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port:
    - 8080  # 第一个本地端口
    - 8090  # 第二个本地端口
    - 3000  # 第三个本地端口
```

每个端口获得自己唯一的公共 URL（例如 `https://abc123.ngrok.io`、`https://def456.ngrok.io`、`https://ghi789.ngrok.io`）。

**单端口完整示例：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port: 8090  # 与监听器端口相同

listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /callback
  identify_by: ${body.task_id}
  result: ${body.result}

components:
  external-service:
    type: http-client
    base_url: https://api.external-service.com
    action:
      path: /process
      method: POST
      body:
        data: ${input.data}
        # 使用 gateway:8090.public_url 访问公共 URL
        callback_url: ${gateway:8090.public_url}/callback
        callback_id: ${context.run_id}
      output: ${response}

workflow:
  title: External Service with Gateway
  jobs:
    - id: process
      component: external-service
      input: ${input}
      output: ${output}
```

**多端口使用示例：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port:
    - 8090  # 回调监听器
    - 8091  # 状态 Webhook
    - 8092  # 管理界面

components:
  external-service:
    type: http-client
    base_url: https://api.external-service.com
    action:
      path: /process
      method: POST
      body:
        data: ${input.data}
        callback_url: ${gateway:8090.public_url}/callback
        status_url: ${gateway:8091.public_url}/status
        admin_url: ${gateway:8092.public_url}/admin
      output: ${response}
```

**访问网关 URL：**

格式 `${gateway:PORT.public_url}` 为每个暴露的端口提供公共 URL：
- `${gateway:8090.public_url}` → `https://abc123.ngrok.io`
- `${gateway:8091.public_url}` → `https://def456.ngrok.io`
- `${gateway:8092.public_url}` → `https://ghi789.ngrok.io`

**执行流程：**
1. 网关启动：ngrok 使用公共 URL 暴露本地端口
2. 监听器启动：在配置的端口上等待回调
3. 工作流执行：`${gateway:PORT.public_url}` 被替换为实际公共 URL
4. 回调 URL 发送到外部服务
5. 外部服务完成后向公共 URL 发送回调
6. ngrok 将请求转发到相应的本地端口
7. 监听器接收回调并将结果传递给工作流

### 15.4.3 HTTP 隧道 - Cloudflare

Cloudflare Tunnel（以前称为 Argo Tunnel）是一个稳定的隧道服务，可免费使用且带宽无限制。

**基本配置（单端口）：**

```yaml
gateway:
  type: http-tunnel
  driver: cloudflare
  port: 8080  # 要隧道的本地端口
```

这将通过 Cloudflare Tunnel 公共 URL 暴露本地端口 8080。

**多端口配置：**

```yaml
gateway:
  type: http-tunnel
  driver: cloudflare
  port:
    - 8080  # 第一个本地端口
    - 8090  # 第二个本地端口
    - 3000  # 第三个本地端口
```

每个端口获得自己唯一的公共 URL（例如 `https://abc-def.trycloudflare.com`、`https://ghi-jkl.trycloudflare.com`、`https://mno-pqr.trycloudflare.com`）。

**带回调的完整示例：**

```yaml
gateway:
  type: http-tunnel
  driver: cloudflare
  port: 8090

listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /callback
  identify_by: ${body.task_id}
  result: ${body.result}

components:
  external-service:
    type: http-client
    base_url: https://api.external-service.com
    action:
      path: /process
      method: POST
      body:
        data: ${input.data}
        # 使用 gateway:8090.public_url 访问公共 URL
        callback_url: ${gateway:8090.public_url}/callback
        callback_id: ${context.run_id}
      output: ${response}
```

**多端口使用示例：**

```yaml
gateway:
  type: http-tunnel
  driver: cloudflare
  port:
    - 8090  # 回调监听器
    - 8091  # 状态 Webhook
    - 3000  # 前端应用

components:
  external-service:
    type: http-client
    base_url: https://api.external-service.com
    action:
      path: /process
      method: POST
      body:
        data: ${input.data}
        callback_url: ${gateway:8090.public_url}/callback
        status_url: ${gateway:8091.public_url}/status
        app_url: ${gateway:3000.public_url}
      output: ${response}
```

**访问网关 URL：**

格式 `${gateway:PORT.public_url}` 为每个暴露的端口提供公共 URL：
- `${gateway:8090.public_url}` → `https://abc-def.trycloudflare.com`
- `${gateway:8091.public_url}` → `https://ghi-jkl.trycloudflare.com`
- `${gateway:3000.public_url}` → `https://mno-pqr.trycloudflare.com`

**ngrok vs Cloudflare 对比：**

| 功能 | ngrok | Cloudflare |
|---------|-------|------------|
| 免费套餐 | 有限（每小时请求限制） | 无限制 |
| 设置难度 | 简单 | 中等（需要账户） |
| URL 格式 | `https://random.ngrok.io` | `https://random.trycloudflare.com` |
| 稳定性 | 高 | 非常高 |
| 速度 | 快 | 非常快 |
| URL 生命周期 | 基于会话 | 基于会话 |

### 15.4.4 SSH 隧道

使用 SSH 反向隧道通过远程服务器暴露本地服务。

**SSH 密钥认证：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "9834:8090"  # 远程端口 9834 -> 本地端口 8090
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: keyfile
      username: user
      keyfile: ~/.ssh/id_rsa
```

**SSH 密码认证：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "9834:8090"  # 远程端口 9834 -> 本地端口 8090
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: password
      username: user
      password: ${env.SSH_PASSWORD}
```

**端口转发格式：**

`port` 字段支持多种灵活格式：

1. **整数**: `8090` → 将远程端口 8090 转发到 localhost:8090
2. **端口:端口**: `"9834:8090"` → 将远程端口 9834 转发到 localhost:8090
3. **端口:主机**: `"8090:192.168.1.107"` → 将远程端口 8090 转发到 192.168.1.107:8090
4. **端口:主机:端口**: `"9834:192.168.1.107:3000"` → 将远程端口 9834 转发到 192.168.1.107:3000

**多端口转发：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "9834:8090"  # 远程 9834 -> localhost:8090
    - "9835:8091"  # 远程 9835 -> localhost:8091
    - "9836:8092"  # 远程 9836 -> localhost:8092
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: keyfile
      username: user
      keyfile: ~/.ssh/id_rsa
```

**转发到本地网络中的其他主机：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "8080:192.168.1.107"       # 远程 8080 -> 192.168.1.107:8080
    - "9834:192.168.1.107:3000"  # 远程 9834 -> 192.168.1.107:3000
    - "9835:example.local:8090"  # 远程 9835 -> example.local:8090
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: keyfile
      username: user
      keyfile: ~/.ssh/id_rsa
```

这对于暴露在本地网络中其他机器上运行的服务很有用。

**简单端口设置（本地和远程端口相同）：**

```yaml
gateway:
  type: ssh-tunnel
  port: 8090  # 远程端口 8090 -> 本地端口 8090
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: keyfile
      username: user
      keyfile: ~/.ssh/id_rsa
```

SSH 隧道在以下情况下很有用：
- 使用自定义域名
- 防火墙阻止 ngrok/Cloudflare
- 企业环境仅允许批准的服务器
- 需要固定 IP 地址或端口
- 暴露本地网络中其他机器上的服务

### 15.4.5 高级网关配置

**运行时配置：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  runtime: native  # 或 docker
  port: 8080
```

**使用网关变量：**

当配置网关时，这些变量可用：

**HTTP 隧道（ngrok、Cloudflare）：**

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port: 8080

components:
  service:
    type: http-client
    action:
      body:
        # 使用公共 URL（gateway:port.public_url 格式）
        webhook_url: ${gateway:8080.public_url}/webhook
        # 示例：https://abc123.ngrok.io/webhook

        # 端口信息
        local_port: ${gateway:8080.port}
```

**SSH 隧道：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "9834:8090"
  connection:
    host: remote-server.com
    port: 22
    auth:
      type: keyfile
      username: user
      keyfile: ~/.ssh/id_rsa

components:
  service:
    type: http-client
    action:
      body:
        # 使用公共地址（gateway:local_port.public_address 格式）
        webhook_url: http://${gateway:8090.public_address}/webhook
        # 示例：http://remote-server.com:9834/webhook
```

### 15.4.6 真实示例：SSH 隧道

**通过 SSH 隧道接收回调：**

```yaml
gateway:
  type: ssh-tunnel
  port:
    - "9834:8090"  # 远程端口 9834 -> 本地端口 8090
  connection:
    host: ${env.SSH_TUNNEL_HOST}
    port: ${env.SSH_TUNNEL_PORT | 22}
    auth:
      type: keyfile
      username: ${env.SSH_USERNAME}
      keyfile: ${env.SSH_KEYFILE | ~/.ssh/id_rsa}

listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  path: /callback
  identify_by: ${body.task_id}
  result: ${body.result}

component:
  type: http-client
  base_url: https://api.external-service.com
  action:
    path: /process
    method: POST
    headers:
      Content-Type: application/json
    body:
      data: ${input.data}
      # 使用 SSH 隧道的公共地址
      callback_url: http://${gateway:8090.public_address}/callback
      task_id: ${context.run_id}
    output:
      task_id: ${response.task_id}
      result: ${result as json}
  completion:
    type: callback
    wait_for: ${context.run_id}

workflow:
  title: SSH Tunnel Gateway Example
  description: 使用 SSH 隧道将本地回调监听器暴露给外部服务
  input: ${input}
  output: ${output}
```

**环境变量设置：**

```bash
export SSH_TUNNEL_HOST="remote-server.com"
export SSH_TUNNEL_PORT=22
export SSH_USERNAME="user"
export SSH_KEYFILE="~/.ssh/id_rsa"

model-compose up
```

此设置的工作流程如下：
1. 监听器在本地端口 8090 上运行
2. SSH 隧道将远程服务器的端口 9834 转发到本地端口 8090
3. 外部服务向 `http://remote-server.com:9834/callback` 发送回调
4. SSH 隧道将请求转发到本地端口 8090
5. 监听器接收回调并将结果传递给工作流

### 15.4.7 真实示例：Slack Bot Webhook

```yaml
gateway:
  type: http-tunnel
  driver: cloudflare
  port: 8090  # 与监听器端口相同

listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  base_path: /slack
  callbacks:
    - path: /events
      method: POST
      identify_by: ${body.event.client_msg_id}
      result: ${body.event}

components:
  slack-responder:
    type: http-client
    base_url: https://slack.com/api
    action:
      path: /chat.postMessage
      method: POST
      headers:
        Authorization: Bearer ${env.SLACK_BOT_TOKEN}
        Content-Type: application/json
      body:
        channel: ${input.channel}
        text: ${input.text}
      output: ${response}

workflow:
  title: Slack Event Handler
  jobs:
    - id: respond
      component: slack-responder
      input:
        channel: ${input.event.channel}
        text: "Processing complete: ${input.event.text}"
      output: ${output}
```

Slack 应用设置：
1. 创建 Slack 应用（https://api.slack.com/apps）
2. 运行 `model-compose up` 并检查网关日志中的公共 URL
3. 启用事件订阅
4. 在请求 URL 中输入网关公共 URL + 监听器路径（例如 `https://abc123.trycloudflare.com/slack/events`）
5. 颁发 bot token 并设置 `SLACK_BOT_TOKEN` 环境变量

---

## 15.5 同时使用监听器和网关

同时使用监听器和网关可以在本地环境中安全测试外部 Webhook。

### 15.5.1 集成示例：异步图像处理

```yaml
gateway:
  type: http-tunnel
  driver: ngrok
  port: 8090  # 与监听器端口相同

listener:
  type: http-callback
  host: 0.0.0.0
  port: 8090
  base_path: /webhooks
  max_concurrent_count: 5
  callbacks:
    - path: /image/completed
      method: POST
      identify_by: ${body.task_id}
      status: ${body.status}
      success_when: ["completed", "success"]
      fail_when: ["failed", "error"]
      result:
        url: ${body.output.url}
        width: ${body.output.width}
        height: ${body.output.height}

components:
  image-generator:
    type: http-client
    base_url: https://api.image-ai.com/v1
    action:
      path: /generate
      method: POST
      headers:
        Authorization: Bearer ${env.IMAGE_AI_KEY}
      body:
        prompt: ${input.prompt}
        size: ${input.size | "1024x1024"}
        # 网关公共 URL + 监听器路径
        callback_url: ${gateway:8090.public_url}/webhooks/image/completed
        task_id: ${context.run_id}
      output:
        task_id: ${response.task_id}
        status: ${response.status}

  image-optimizer:
    type: http-client
    base_url: https://api.imageoptim.com
    action:
      path: /optimize
      method: POST
      headers:
        Authorization: Bearer ${env.IMAGEOPTIM_KEY}
      body:
        url: ${input.url}
        quality: 85
      output:
        optimized_url: ${response.url}
        original_size: ${response.original_size}
        compressed_size: ${response.compressed_size}

workflow:
  title: Image Generation and Optimization
  description: Generate image with AI and optimize it
  jobs:
    # 步骤 1：AI 图像生成（异步）
    - id: generate
      component: image-generator
      input:
        prompt: ${input.prompt}
        size: ${input.size}
      output:
        task_id: ${output.task_id}
        image_url: ${output.url}  # 来自回调的 URL
        width: ${output.width}
        height: ${output.height}

    # 步骤 2：图像优化（同步）
    - id: optimize
      component: image-optimizer
      input:
        url: ${jobs.generate.output.image_url}
      output:
        final_url: ${output.optimized_url}
        original_size: ${output.original_size}
        compressed_size: ${output.compressed_size}
        savings: ${output.original_size - output.compressed_size}
```

### 15.5.2 架构图

```mermaid
sequenceDiagram
    participant User as 用户/工作流
    participant Gateway as 网关<br/>(ngrok, 端口 8090)
    participant Listener as 监听器<br/>(端口 8090)
    participant External as 外部 AI 服务<br/>(api.image-ai.com)

    Note over User,External: 1. 图像生成请求
    User->>External: POST /generate<br/>callback_url: https://abc123.ngrok.io/webhooks/image/completed
    External-->>User: 202 已接受<br/>task_id: task-123

    Note over User: 2. 等待回调

    Note over External: 3. 后台处理（AI 图像生成）

    Note over External,Listener: 4. 完成后回调
    External->>Gateway: POST https://abc123.ngrok.io/webhooks/image/completed<br/>{task_id, status, image_url}
    Gateway->>Listener: 转发到本地端口 8090

    Note over Listener: 5. 回调处理
    Listener->>Listener: 通过 task_id 查找等待中的工作流
    Listener->>User: 传递结果（image_url）

    Note over User: 6. 工作流继续
```

**流程说明：**

1. **请求阶段**：工作流向外部 AI 服务发送图像生成请求（网关公共 URL 作为回调 URL）
2. **等待阶段**：工作流等待直到收到回调
3. **处理阶段**：外部服务在后台生成图像
4. **回调阶段**：完成后，向网关公共 URL 发送回调 → 网关转发到本地监听器
5. **匹配阶段**：监听器通过 task_id 查找等待中的工作流
6. **完成阶段**：将结果传递给工作流并继续下一步

### 15.5.3 生产环境注意事项

**本地开发：**
```yaml
gateway:
  type: http-tunnel
  driver: ngrok  # 开发期间使用 ngrok
  port: 8080

listener:
  host: 0.0.0.0
  port: 8090
```

**生产环境：**
```yaml
# 移除网关配置（使用公共 IP/域名）

controller:
  adapter:
    type: http-server
    host: 0.0.0.0
    port: 443  # HTTPS
  # 添加 SSL 配置
listener:
  host: 0.0.0.0
  port: 8090

components:
  service:
    action:
      body:
        # 使用生产域名
        callback_url: https://api.yourdomain.com/webhooks/callback
        callback_id: ${context.run_id}
```

---

## 15.6 系统集成最佳实践

### 1. 监听器安全

**超时配置：**

设置超时，使异步任务不会无限期等待：

```yaml
components:
  service:
    type: http-client
    timeout: 300000  # 5 分钟超时
    action:
      body:
        callback_url: ${gateway:8090.public_url}/callback
```

**签名验证：**

验证签名以确认回调请求的真实性：

```yaml
listener:
  callbacks:
    - path: /webhook
      # 签名验证需要自定义逻辑
      identify_by: ${body.id}
      # 验证 header 中的签名：${header.X-Signature}
```

### 2. 网关使用

**仅在开发中使用：**

主要在开发/测试环境中使用网关。在生产中使用公共 IP/域名。

**免费套餐限制：**

- ngrok 免费套餐：连接限制、每小时请求限制
- Cloudflare：免费套餐无限制

### 3. 错误处理

**回调失败处理：**

```yaml
workflow:
  jobs:
    - id: async-task
      component: async-service
      input: ${input}
      on_error:
        - id: retry
          component: async-service
          input: ${input}
          retry:
            max_retry_count: 3
            delay: 5000
```

**重试逻辑：**

实现重试逻辑，因为外部服务可能无法发送回调。

### 4. 日志和监控

**回调日志记录：**

存储所有回调请求信息以便调试和故障排除：

```yaml
listener:
  callbacks:
    - path: /webhook
      identify_by: ${body.task_id}
      result:
        task_id: ${body.task_id}      # 任务 ID
        status: ${body.status}        # 任务状态
        timestamp: ${body.timestamp}  # 回调接收时间
        data: ${body}                 # 存储完整负载（用于调试）
```

这些存储的信息用于：
- 回调失败时的根本原因分析
- 监控外部服务响应时间
- 数据完整性验证
- 审计日志生成

**工作流执行跟踪：**

跟踪每个工作流执行的整个流程：

```yaml
workflow:
  jobs:
    - id: request
      component: external-api
      input: ${input}
      output:
        request_time: ${context.timestamp}
        task_id: ${output.task_id}

    - id: log-request
      component: logger
      input:
        level: info
        message: "Task requested: task_id=${jobs.request.output.task_id}"
        data: ${jobs.request.output}

    # 等待回调并接收结果

    - id: log-result
      component: logger
      input:
        level: info
        message: "Task completed: task_id=${jobs.request.output.task_id}"
        data: ${output}
```

**网关 URL 验证：**

在网关启动后验证并记录公共 URL：

```bash
model-compose up
# 检查日志中的网关 URL
# [Gateway] Public URL: https://abc123.ngrok.io

# 向外部服务注册公共 URL
# 例如：Slack 事件订阅、GitHub Webhooks 等
```

由于网关可能在每次启动时生成新的 URL，建议从自动化部署脚本中提取 URL 并自动向外部服务注册。

**性能指标收集：**

```yaml
listener:
  callbacks:
    - path: /webhook
      identify_by: ${body.task_id}
      result:
        task_id: ${body.task_id}  # 任务 ID
        result: ${body.result}    # 实际结果数据
        metrics:
          processing_time: ${body.processing_time_ms}  # 实际处理时间（毫秒）
          queue_time: ${body.queue_time_ms}            # 队列等待时间（毫秒）
          total_time: ${body.processing_time_ms + body.queue_time_ms}  # 总时间
```

使用这些指标来：
- 计算外部服务的平均处理时间
- 检测性能下降并发送警报
- 监控 SLA（服务水平协议）合规性

---

## 15.7 系统 - 基础设施管理

系统提供对组件所依赖的基础设施服务（如 Docker Compose 栈）的声明式管理。运行 `model-compose up` 时，系统会在组件之前自动启动；运行 `model-compose down` 时，系统会在组件之后自动停止。

### 15.7.1 系统概述

当组件需要外部基础设施时，系统非常有用：

- 数据库服务器（PostgreSQL、Redis 等）
- 浏览器自动化（Chromium + noVNC）
- 消息队列（RabbitMQ、Kafka 等）
- Docker Compose 文件中定义的任何服务

没有系统功能时，您需要在启动 model-compose 之前手动运行 `docker compose up -d`。使用系统后，这一过程将自动处理。

### 15.7.2 Docker Compose 系统

`docker-compose` 系统类型管理 Docker Compose 文件中定义的服务。

**基本配置：**

```yaml
system:
  type: docker-compose
  file: docker-compose.yml
  wait: true
  wait_timeout: 60s
```

启动时执行 `docker compose -f docker-compose.yml up -d --wait`，关闭时执行 `docker compose -f docker-compose.yml down`。

**配置选项：**

| 字段 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `type` | string | **必需** | 必须为 `docker-compose` |
| `file` | string | - | docker-compose 文件路径（单个） |
| `files` | array | `[]` | docker-compose 文件路径（多个） |
| `project_name` | string | - | Docker Compose 项目名称（`-p` 标志） |
| `profiles` | array | - | 要激活的 Docker Compose 配置文件 |
| `env_file` | string | - | 环境变量文件路径 |
| `build` | boolean | `false` | 启动前构建镜像（`--build`） |
| `wait` | boolean | `true` | 等待服务健康检查通过（`--wait`） |
| `wait_timeout` | string | `60s` | 健康检查等待超时时间 |

### 15.7.3 多个系统

当需要不同的基础设施栈时，可以定义多个系统：

```yaml
systems:
  - id: database
    type: docker-compose
    file: docker-compose.db.yml
    wait: true

  - id: browser-infra
    type: docker-compose
    file: docker-compose.browser.yml
    wait: true
    wait_timeout: 120s
```

### 15.7.4 完整示例：浏览器自动化

此示例展示了系统如何与组件集成以自动化浏览器任务：

```yaml
systems:
  - id: browser-infra
    type: docker-compose
    file: docker-compose.yml
    wait: true
    wait_timeout: 60s

components:
  - id: browser
    type: web-browser
    host: localhost
    port: 9222
    actions:
      - id: navigate
        method: navigate
        url: "${input.url}"
        wait_until: networkidle

      - id: extract-text
        method: extract
        selector: "${input.selector}"
        extract_mode: text

workflows:
  - id: scrape
    title: 网页抓取器
    input:
      - id: url
        type: string
      - id: selector
        type: string
    jobs:
      - id: navigate
        component: browser
        action: navigate
        input:
          url: ${input.url}

      - id: extract
        component: browser
        action: extract-text
        input:
          selector: ${input.selector}
        depends_on: [navigate]
```

**运行 `model-compose up` 时：**

1. 系统 `browser-infra` 启动：`docker compose up -d --wait`
2. Docker Compose 启动 Chromium 和 noVNC 容器
3. model-compose 等待容器健康检查通过
4. 组件 `browser` 连接到端口 9222 上的 Chromium
5. 控制器开始接受工作流请求

**运行 `model-compose down` 时：**

1. 控制器停止
2. 组件 `browser` 断开连接
3. 系统 `browser-infra` 停止：`docker compose down`

### 15.7.5 生命周期顺序

系统与其他部分遵循特定的生命周期顺序：

```
启动：系统 → 网关 → 监听器 → 组件 → 控制器
关闭：控制器 → 组件 → 监听器 → 网关 → 系统
```

系统最先启动，因为它们提供其他部分所依赖的基础设施；最后停止以确保安全关闭。

### 15.7.6 前提条件

- **Docker** 必须已安装并在 PATH 中可用
- **Docker Compose** 插件必须可用（`docker compose` 子命令）

---

## 下一步

尝试这些场景：
- 外部异步 API 集成
- 在本地环境中测试 Webhook
- Slack/Discord bot 开发
- 支付网关 Webhook 处理
- 使用 Docker Compose 系统的浏览器自动化

---

**下一章**：[第16章：部署](./16-deployment.md)
