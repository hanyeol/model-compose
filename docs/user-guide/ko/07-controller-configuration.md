# 7장: 컨트롤러 구성

이 장에서는 model-compose의 컨트롤러를 구성하는 방법을 다룹니다. HTTP 서버, MCP 서버 설정과 동시 실행 제어, 포트 및 경로 관리를 학습합니다.

---

## 7.1 HTTP 서버

HTTP 서버 컨트롤러는 워크플로우를 REST API로 노출합니다.

### 기본 구조

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
```

### 예제: 간단한 챗봇 API

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api

workflow:
  title: Chat with AI
  description: Generate text responses using AI
  input: ${input}
  output: ${output}

component:
  type: http-client
  base_url: https://api.openai.com/v1
  path: /chat/completions
  method: POST
  headers:
    Authorization: Bearer ${env.OPENAI_API_KEY}
    Content-Type: application/json
  body:
    model: gpt-4o
    messages:
      - role: user
        content: ${input.prompt}
  output:
    message: ${response.choices[0].message.content}
```

### API 엔드포인트

HTTP 서버 컨트롤러는 다음 엔드포인트를 자동으로 생성합니다:

#### 워크플로우 목록 조회
```
GET /api/workflows
GET /api/workflows?include_schema=true
```

워크플로우 목록을 조회합니다. `include_schema=true` 파라미터를 추가하면 각 워크플로우의 입출력 스키마도 함께 반환됩니다.

요청 예시:
```bash
curl http://localhost:8080/api/workflows
```

응답 예시:
```json
[
  {
    "workflow_id": "chat",
    "title": "Chat with AI",
    "default": true
  }
]
```

스키마 포함 요청 예시:
```bash
curl http://localhost:8080/api/workflows?include_schema=true
```

응답 예시:
```json
[
  {
    "workflow_id": "chat",
    "title": "Chat with AI",
    "description": "Generate text responses using AI",
    "input": [
      {
        "name": "prompt",
        "type": "string"
      }
    ],
    "output": [
      {
        "name": "message",
        "type": "string"
      }
    ],
    "default": true
  }
]
```

#### 워크플로우 스키마 조회
```
GET /api/workflows/{workflow_id}/schema
```

특정 워크플로우의 입출력 스키마를 조회합니다.

요청 예시:
```bash
curl http://localhost:8080/api/workflows/chat/schema
```

응답 예시:
```json
{
  "workflow_id": "chat",
  "title": "Chat with AI",
  "description": "Generate text responses using AI",
  "input": [
    {
      "name": "prompt",
      "type": "string"
    }
  ],
  "output": [
    {
      "name": "message",
      "type": "string"
    }
  ],
  "default": true
}
```

#### 워크플로우 실행
```
POST /api/workflows/runs
```

워크플로우를 실행합니다. `wait_for_completion` 파라미터로 동기/비동기 실행을 제어할 수 있습니다.

요청 본문 파라미터:
- `workflow_id` (string, optional): 실행할 워크플로우 ID. 생략하면 default 워크플로우 실행
- `input` (object, optional): 워크플로우 입력 데이터
- `wait_for_completion` (boolean, default: true): true면 완료될 때까지 대기, false면 즉시 task_id 반환
- `output_only` (boolean, default: false): true면 출력 데이터만 반환 (wait_for_completion=true 필요)
- `callback_url` (string, optional): 완료 이벤트를 HTTP POST로 받을 URL. `wait_for_completion=false` 필요, `subscribe_task`와 상호 배타
- `callback_headers` (object, optional): 콜백 요청에 추가할 HTTP 헤더 (예: `Authorization`)

##### 동기 실행 (기본)

완료될 때까지 대기하고 결과를 반환합니다.

요청 예시:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": true
  }'
```

응답 예시:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  }
}
```

##### output_only 모드

`output_only: true`를 설정하면 task 메타데이터 없이 출력 데이터만 반환합니다.

요청 예시:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": true,
    "output_only": true
  }'
```

응답 예시:
```json
{
  "message": "Hello! How can I help you today?"
}
```

##### 비동기 실행

`wait_for_completion: false`로 설정하면 즉시 task_id를 반환하고 백그라운드에서 실행됩니다.

요청 예시:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": false
  }'
```

응답 예시:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "pending"
}
```

##### 콜백 (Webhook) 모드

`GET /api/tasks/{task_id}` 폴링 대신, `callback_url`을 지정하면 완료 알림을 push로 받을 수 있습니다. Task가 terminal 상태(`completed`, `failed`, `cancelled`)에 도달하면 서버가 해당 URL로 task 이벤트 payload를 HTTP `POST`로 전송합니다.

콜백 모드는 `wait_for_completion: false`를 요구하며, `subscribe_task`(WebSocket 구독)와 상호 배타적입니다. 전송은 best-effort로 수행되며 실패해도 워크플로우에 영향을 주지 않고 서버 로그에만 기록됩니다. 자동 재시도는 없습니다.

요청 예시:
```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "chat",
    "input": {
      "prompt": "Hello, AI!"
    },
    "wait_for_completion": false,
    "callback_url": "https://client.example.com/webhooks/model-compose",
    "callback_headers": {
      "Authorization": "Bearer YOUR_TOKEN"
    }
  }'
```

콜백 payload (`callback_url`로 POST 전송됨):
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "workflow_id": "chat",
  "event": "completed",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  },
  "elapsed": 1.42
}
```

`event` 필드는 `completed`, `failed`, `cancelled` 중 하나입니다. 그 외의 이벤트(예: `started`, `interrupted`)는 콜백 URL로 전송되지 않습니다.

#### Task 상태 조회
```
GET /api/tasks/{task_id}
GET /api/tasks/{task_id}?output_only=true
```

비동기로 실행한 워크플로우의 상태와 결과를 조회합니다.

Task 상태:
- `pending`: 대기 중 (아직 실행되지 않음)
- `processing`: 실행 중
- `interrupted`: 사용자 입력 대기 중 ([Task 재개](#task-재개) 참조)
- `completed`: 성공적으로 완료됨
- `failed`: 실행 중 오류 발생

요청 예시:
```bash
curl http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T
```

실행 중인 경우 응답:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "processing"
}
```

완료된 경우 응답:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "completed",
  "output": {
    "message": "Hello! How can I help you today?"
  }
}
```

인터럽트된 경우 응답:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "interrupted",
  "interrupt": {
    "job_id": "review-step",
    "run_id": null,
    "phase": "before",
    "message": "Please review the generated content before proceeding.",
    "metadata": { "draft": "..." }
  }
}
```

실패한 경우 응답:
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "failed",
  "error": "Connection timeout"
}
```

output_only 모드:
```bash
curl http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T?output_only=true
```

완료되지 않은 경우 HTTP 202 반환:
```
HTTP/1.1 202 Accepted
{"detail": "Task is still in progress."}
```

완료된 경우 출력만 반환:
```json
{
  "message": "Hello! How can I help you today?"
}
```

실패한 경우 HTTP 500 반환:
```
HTTP/1.1 500 Internal Server Error
{"detail": "Connection timeout"}
```

#### Task 재개
```
POST /api/tasks/{task_id}/resume
```

인터럽트된 워크플로우를 재개합니다. Task가 `interrupted` 상태일 때, 이 요청을 보내 하나 이상의 pending 인터럽트 포인트에 응답하고 실행을 계속합니다.

`state.interrupt`는 pending 포인트들의 리스트이며, 각 포인트에는 안정적인 `id`가 있습니다. 재개 본문은 각 포인트의 `id`를 answer 값에 매핑하는 단일 `answer` 객체를 담습니다. **pending 포인트 전체에 한 번에 응답**하거나 **일부만** 응답할 수도 있으며, 응답되지 않은 포인트는 pending 상태를 유지하고 Task는 모든 포인트가 응답될 때까지 `interrupted` 상태로 남습니다.

요청 본문 파라미터:
- `answer` (object, 선택): `{ "<point_id>": <answer_value> }` 매핑. 생략하면 (또는 `null`을 전달하면) 모든 pending 포인트를 null answer로 해소합니다. 알 수 없는 id는 조용히 무시됩니다.

요청 예시 (두 pending 포인트에 응답):
```bash
curl -X POST http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T/resume \
  -H "Content-Type: application/json" \
  -d '{
    "answer": {
      "01HZA...": "approved",
      "01HZB...": {"edited": true}
    }
  }'
```

요청 예시 (모든 pending 포인트를 null answer로 승인):
```bash
curl -X POST http://localhost:8080/api/tasks/01JBQR5KSXM8HNXF7N9VYW3K2T/resume \
  -H "Content-Type: application/json" \
  -d '{}'
```

응답 예시 (재개됨):
```json
{
  "task_id": "01JBQR5KSXM8HNXF7N9VYW3K2T",
  "status": "processing"
}
```

재개 후, `GET /api/tasks/{task_id}`로 폴링하여 완료, 다른 인터럽트, 또는 실패 여부를 확인합니다.

#### Health Check
```
GET /api/health
```

서버 상태를 확인합니다.

응답 예시:
```json
{
  "status": "ok"
}
```

### 비동기 실행과 Task 큐

#### Task 생성과 추적

워크플로우를 실행하면 내부적으로 Task가 생성됩니다:

1. **Task 생성**: 워크플로우 실행 시 ULID 기반의 고유한 `task_id`가 생성됩니다
2. **Task 상태 추적**: Task는 5가지 상태(`pending`, `processing`, `interrupted`, `completed`, `failed`)를 가집니다
3. **Task 캐싱**: 완료된 Task는 1시간 동안 메모리에 캐시되어 `/api/tasks/{task_id}` 엔드포인트로 조회 가능합니다

#### 동기 vs 비동기 실행

**동기 실행** (`wait_for_completion: true`, 기본값):
- 워크플로우가 완료될 때까지 HTTP 요청이 대기합니다
- 완료 즉시 결과를 반환합니다
- 간단한 워크플로우나 즉시 결과가 필요한 경우 사용

**비동기 실행** (`wait_for_completion: false`):
- 즉시 `task_id`를 반환하고 연결을 종료합니다
- 백그라운드에서 워크플로우가 실행됩니다
- 이후 `/api/tasks/{task_id}` 엔드포인트로 상태와 결과를 조회합니다
- 긴 실행 시간이 예상되는 워크플로우에 적합합니다

### CORS 설정

HTTP 서버의 CORS는 `origins` 필드로 제어합니다.

```yaml
controller:
  adapter:
    type: http-server
    origins: "https://example.com,https://app.example.com"  # 특정 도메인만 허용
  # origins: "*"  # 모든 도메인 허용 (기본값, 개발 환경용)
```

### 정적 마운트

디스크의 디렉토리를 워크플로우 API와 같은 포트에서 HTTP 경로로 노출할 수 있습니다. 각 항목은 URL `path`를 디스크의 `base_dir`에 매핑합니다. 워크플로우 산출물을 공개하거나, API와 같은 origin에서 단일 페이지 프론트엔드를 제공하여 CORS를 피할 때 사용합니다.

워크플로우 출력 디렉토리의 파일을 공개:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
    static:
      - path: /outputs
        base_dir: ./outputs
```

이 설정에서는 `./outputs/image.png`에 저장된 파일이 `http://localhost:8080/outputs/image.png`로 공개됩니다. 워크플로우 API는 그대로 `/api/*` 하위에 유지됩니다.

클라이언트 사이드 라우팅을 사용하는 SPA 호스팅:

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
    static:
      - path: /app
        base_dir: ./dist
        index: index.html
```

`index`를 지정하면 디렉토리 요청(`GET /app/`)과 마운트 하위의 존재하지 않는 경로(`GET /app/some/route`) 모두 해당 파일로 응답하여, 새로고침 시에도 클라이언트 라우트가 정상 작동합니다.

마운트가 하나뿐이라면 리스트 대신 매핑 형태로도 작성할 수 있습니다:

```yaml
controller:
  adapter:
    type: http-server
    static:
      path: /outputs
      base_dir: ./outputs
```

**필드 레퍼런스:**

| 필드 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `path` | string | **필수** | 디렉토리가 노출될 URL 경로 prefix. `/`로 시작해야 하며 `base_path` 하위에 있을 수 없습니다. |
| `base_dir` | string | **필수** | 해당 URL prefix 아래에 서빙할 디스크 디렉토리. 디렉토리가 존재하지 않으면 컨트롤러가 기동되지 않습니다. |
| `index` | string | `null` | 디렉토리 요청과 마운트 하위의 존재하지 않는 경로에서 서빙할 파일(`base_dir` 기준 상대 경로). 생략하면 일반적인 파일 서빙만 수행하며, 존재하지 않는 경로는 `404`를 반환합니다. 파일이 존재하지 않으면 컨트롤러가 기동되지 않습니다. |

**참고:**

- 정적 마운트는 API 라우터 뒤에 부착되므로, 경로가 겹치는 경우 API 라우트가 항상 우선합니다.
- `index`가 없으면 존재하지 않는 경로는 `404`를 반환합니다 — 산출물 공개 유스케이스의 안전한 기본값입니다.
- 정적 마운트는 `http-server` 어댑터 전용 기능입니다.

---

## 7.2 MCP 서버

MCP (Model Context Protocol) 서버 컨트롤러는 Streamable HTTP 방식으로 Claude Desktop 및 다른 MCP 클라이언트와 통합할 수 있습니다.

### 기본 구조

```yaml
controller:
  adapter:
    type: mcp-server
    port: 8080
    base_path: /mcp  # Streamable HTTP 엔드포인트 경로
```

### 예제: 콘텐츠 모더레이션 도구

```yaml
controller:
  adapter:
    type: mcp-server
    base_path: /mcp
    port: 8080

workflows:
  - id: moderate-text
    title: Moderate Text Content
    description: Check if text content violates content policies
    action: text-moderation
    input:
      text: ${input.text}
    output: ${output}

  - id: moderate-image
    title: Moderate Image Content
    description: Check if image content is safe and appropriate
    action: image-moderation
    input:
      image_url: ${input.image_url}
    output: ${output}

components:
  - id: openai-moderation
    type: http-client
    base_url: https://api.openai.com/v1
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    actions:
      - id: text-moderation
        path: /moderations
        method: POST
        body:
          input: ${input.text}
        output:
          flagged: ${response.results[0].flagged}
          categories: ${response.results[0].categories}
          scores: ${response.results[0].category_scores}

      - id: image-moderation
        path: /moderations
        method: POST
        body:
          input: ${input.image_url}
          model: omni-moderation-latest
        output:
          flagged: ${response.results[0].flagged}
          categories: ${response.results[0].categories}
```

### 전송 계층 보안

MCP 서버는 DNS 리바인딩 공격을 막기 위해 모든 요청의 `Host` 및 `Origin` 헤더를 검증합니다. 기본값은 localhost만 허용이며 로컬 Claude Desktop 사용에는 그대로 적합합니다. 서버가 터널(ngrok, Cloudflare Tunnel) 또는 외부 `Host` 헤더를 그대로 전달하는 리버스 프록시 뒤에 있을 경우, 허용할 호스트명을 명시적으로 선언해야 합니다:

```yaml
controller:
  adapter:
    type: mcp-server
    port: 8080
    base_path: /mcp
    allowed_hosts:
      - mcp.example.com
      - '*.example.com'
    allowed_origins:
      - https://mcp.example.com
```

허용 값을 미리 열거할 수 없는 상황이라면 `disable_dns_rebinding_protection: true`로 검사를 완전히 끌 수 있지만, 보호를 유지하는 쪽인 allow-list를 가능한 한 우선 사용하세요. 두 설정은 상호 배타적입니다.

### MCP 워크플로우 특징

MCP 서버에서 워크플로우는 다음과 같은 특징이 있습니다:

- **title**: MCP 클라이언트에 표시되는 도구 이름
- **description**: 도구 설명 (MCP 클라이언트에서 표시)
- **action**: 연결할 컴포넌트 액션 ID
- **input**: 도구의 입력 파라미터 정의

### MCP 클라이언트 연동

model-compose의 MCP 서버는 **Streamable HTTP** 프로토콜(MCP 사양 2025-03-26)을 사용합니다.

**Streamable HTTP의 특징**:
- **단일 엔드포인트**: 하나의 HTTP 엔드포인트로 모든 MCP 통신 처리
- **양방향 통신**: 서버가 클라이언트에게 알림과 요청을 보낼 수 있음
- **SSE 지원**: 선택적으로 Server-Sent Events를 사용하여 스트리밍 응답 가능
- **세션 관리**: `Mcp-Session-Id` 헤더를 통한 세션 추적

> **참고**: Streamable HTTP는 이전의 HTTP+SSE 방식(2024-11-05 사양)을 대체합니다. 단일 엔드포인트와 향상된 양방향 통신을 제공합니다.

#### 서버 시작

```bash
model-compose up -f model-compose.yml
```

서버가 시작되면 다음 URL로 MCP 서버에 접근할 수 있습니다:
```
http://localhost:8080/mcp
```

#### 클라이언트 연결

Streamable HTTP를 지원하는 MCP 클라이언트에서 위 URL로 연결할 수 있습니다.

**연결 정보**:
- URL: `http://localhost:8080/mcp` (또는 설정한 host:port와 base_path)
- Transport: Streamable HTTP
- Protocol Version: 2025-03-26

**프로덕션 환경**:

프로덕션 환경에서 MCP 서버를 외부에 노출할 때는 HTTPS를 사용하는 것이 권장됩니다. Nginx나 Caddy 같은 리버스 프록시를 통해 SSL/TLS를 적용할 수 있습니다.

```yaml
# model-compose는 로컬에서 HTTP로 실행
controller:
  adapter:
    type: mcp-server
    host: 127.0.0.1
    port: 8080
    base_path: /mcp
```

Nginx 리버스 프록시 설정 예시:
```nginx
server {
    listen 443 ssl;
    server_name mcp.example.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location /mcp {
        proxy_pass http://127.0.0.1:8080/mcp;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # SSE 스트리밍 지원
        proxy_buffering off;
        proxy_cache off;
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        chunked_transfer_encoding off;
    }
}
```

MCP 클라이언트는 다음 URL로 연결합니다:
```
https://mcp.example.com/mcp
```

---

## 7.3 큐 구독자 (Queue Subscriber)

큐 구독자 컨트롤러는 메시지 큐(예: Redis)에서 작업을 가져와 워크플로우를 실행합니다. 여러 model-compose 인스턴스가 공유 큐에서 작업을 분산 처리하는 분산 워커 패턴에 사용됩니다.

### 기본 구조

```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
```

### 예제: 분산 이미지 처리 워커

```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
  workflow: image-processing
  max_concurrent_count: 2

workflow:
  title: Image Processing
  input: ${input}
  output: ${output}

component:
  type: http-client
  base_url: https://api.openai.com/v1
  path: /images/generations
  method: POST
  headers:
    Authorization: Bearer ${env.OPENAI_API_KEY}
    Content-Type: application/json
  body:
    model: dall-e-3
    prompt: ${input.prompt}
  output:
    image_url: ${response.data[0].url}
```

### 동작 방식

1. **Producer**가 `LPUSH`로 Redis 리스트에 작업 메시지를 푸시합니다
2. **Worker** (queue-subscriber)가 `BRPOP`으로 작업을 가져옵니다
3. **Worker**가 해당 워크플로우를 실행합니다
4. **Worker**가 결과를 Redis에 저장(`SET`)하고 pub/sub으로 브로드캐스트(`PUBLISH`)합니다
5. **Producer**가 `GET` 또는 `SUBSCRIBE`로 결과를 수신합니다

### Task 메시지 포맷

Producer가 큐에 푸시하는 JSON 메시지:

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "input": { "prompt": "산 위의 일몰" }
}
```

- `task_id`: 논리적 작업 식별자 (재시도해도 동일)
- `run_id`: 실행 인스턴스 고유 식별자
- `input`: 워크플로우 입력 데이터

### 결과 포맷

워크플로우 실행 후, 워커가 결과를 저장하고 발행합니다:

```json
{
  "task_id": "user-task-123",
  "run_id": "01JXYZ...",
  "status": "completed",
  "output": { "image_url": "https://..." },
  "worker_id": "01JXY..."
}
```

결과 상태 값: `completed`, `failed`, `interrupted`

### 큐 및 키 네이밍

각 워크플로우는 `{name}:{workflow_id}` 패턴으로 자체 큐를 갖습니다:

```
model-compose:tasks:image-processing              ← 작업 큐 (Redis List)
model-compose:tasks:image-processing:01JXYZ...    ← 결과 저장 (Redis String, TTL 적용)
model-compose:tasks:image-processing:01JXYZ...    ← 결과 알림 (Redis Pub/Sub 채널)
```

### 설정 옵션

#### 공통 설정

| 필드 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `driver` | string | **필수** | 큐 백엔드 드라이버 (`redis`) |
| `name` | string | `controller-queue` | 작업 큐의 기본 이름. 큐 키: `{name}:{workflow_id}`. 결과 키: `{name}:{workflow_id}:{run_id}` |
| `result_ttl` | string | `1h` | 결과 항목 TTL (예: `"1h"`, `"30m"`). `"0s"` = 만료 없음 |
| `max_concurrent_count` | integer | `1` | 최대 동시 처리 작업 수 (>= 1) |
| `worker_id` | string | 자동 | 워커 고유 식별자 (자동 ULID 생성) |
| `workflows` | list | `null` | 워커가 처리할 워크플로우 ID. 미지정 시 모든 비공개(private) 아닌 워크플로우 사용. 단일 ID는 `workflow:` 축약형 사용. |

#### Redis 드라이버 설정

연결은 `url` 또는 `host`/`port`/`secure`로 설정할 수 있습니다. 둘을 동시에 사용할 수 없습니다.

| 필드 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `url` | string | `null` | Redis 연결 URL (예: `redis://localhost:6379`, TLS는 `rediss://...`) |
| `host` | string | `localhost` | Redis 서버 호스트명 또는 IP 주소 |
| `port` | integer | `6379` | Redis 서버 포트 번호 |
| `secure` | boolean | `false` | TLS/SSL 연결 사용 |
| `database` | integer | `0` | Redis 데이터베이스 번호 (0-15) |
| `password` | string | `null` | Redis 비밀번호 |
| `pop_timeout` | string/number | `1s` | BRPOP 타임아웃 (예: `"1s"`, `"500ms"`) |

### 분산 워커 시나리오

#### 시나리오 1: 단일 워크플로우 워커

가장 간단한 구성 — 하나의 워커가 하나의 워크플로우를 처리:

```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
  workflow: text-summary
  max_concurrent_count: 3
```

작업 푸시:
```bash
redis-cli LPUSH model-compose:tasks:text-summary \
  '{"task_id":"t1","run_id":"r1","input":{"text":"..."}}'
```

#### 시나리오 2: 멀티 워크플로우 워커

하나의 워커가 여러 워크플로우를 처리:

```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
  workflows:
    - text-summary
    - translation
  max_concurrent_count: 5
```

#### 시나리오 3: 특화 워커

작업 부하에 따라 다른 워커를 배포:

```yaml
# GPU 서버 — 이미지 생성만 처리
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://shared-redis:6379
  workflow: image-generation
  max_concurrent_count: 2

# CPU 서버 — 텍스트 처리
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://shared-redis:6379
  workflows:
    - text-summary
    - translation
  max_concurrent_count: 10
```

### 결과 수신

#### Pub/Sub 사용 (실시간)

작업 푸시 전에 결과 채널을 구독:

```bash
# 터미널 1: 구독
redis-cli SUBSCRIBE model-compose:tasks:my-workflow:run-001

# 터미널 2: 작업 푸시
redis-cli LPUSH model-compose:tasks:my-workflow \
  '{"task_id":"t1","run_id":"run-001","input":{}}'
```

#### GET 사용 (폴링)

작업 푸시 후 결과 키를 폴링:

```bash
redis-cli GET model-compose:tasks:my-workflow:run-001
```

### 프로덕션 설정

host/port 사용:
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    host: redis.internal
    port: 6379
  password: ${env.REDIS_PASSWORD}
  database: 2
  name: myapp:tasks
  result_ttl: 7200
  worker_id: gpu-worker-01
  workflows:
    - image-generation
  max_concurrent_count: 2
```

URL 사용 (TLS 포함):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: rediss://:${env.REDIS_PASSWORD}@redis.internal:6380/2
  workflows:
    - image-generation
  max_concurrent_count: 2
```

> **참고**: `redis` Python 패키지(`redis>=5.0.0`)가 필요합니다. model-compose의 의존성으로 포함되어 있습니다.

---

## 7.4 큐 디스패치 (분산 배포)

큐 디스패치는 HTTP/MCP 진입점 서버가 워크플로우를 로컬에서 실행하는 대신 메시지 큐를 통해 원격 워커에게 위임하는 분산 배포 패턴입니다.

### 아키텍처

```
클라이언트 → [HTTP 서버] → Redis LPUSH → [워커 A 또는 B] → Redis PUBLISH → [HTTP 서버] → 클라이언트
              (진입점)                     (queue-subscriber)                 (결과)
```

### 기본 설정

**진입점 서버** (요청 수신, 큐로 디스패치):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://localhost:6379
```

**워커 서버** (큐에서 소비, 워크플로우 실행):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://localhost:6379
```

### 동작 방식

1. 클라이언트가 진입점 서버에 HTTP 요청을 전송
2. `ControllerService.run_workflow()`가 `LPUSH`로 Redis 큐에 작업 전송
3. 진입점이 `SUBSCRIBE`로 결과 채널 구독
4. queue-subscriber 워커가 `BRPOP`으로 작업을 가져와 워크플로우 실행
5. 워커가 결과를 저장(`SET`)하고 발행(`PUBLISH`)
6. 진입점이 결과를 수신하여 클라이언트에 반환

큐 디스패치는 어댑터에 **투명**합니다 — HTTP, MCP 서버 어댑터 코드 변경이 필요 없습니다.

### 설정 옵션

| 필드 | 타입 | 기본값 | 설명 |
|------|------|--------|------|
| `driver` | string | **필수** | 큐 백엔드 드라이버 (`redis`) |
| `name` | string | `controller-queue` | 작업 큐 기본 이름. 큐 키: `{name}:{workflow_id}`. 결과 키: `{name}:{workflow_id}:{run_id}` |
| `timeout` | string/number | `0s` | 결과 대기 최대 시간 (예: `"30s"`). `"0s"` = 제한 없음 |
| `max_blob_size` | string/number | `50M` | 큐에 저장할 개별 블롭 최대 크기 (예: `"512K"`, `"2G"`) |

Redis 드라이버 설정(`url` 또는 `host`/`port`/`secure`)은 [큐 구독자](#73-큐-구독자)와 동일합니다.

### 예제: 분산 배포

3대 서버: 진입점 1대 + 워커 2대, Redis 공유.

**진입점** (`server-a/model-compose.yml`):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  queue:
    driver: redis
    url: redis://redis.internal:6379
```

**워커 1** (`server-b/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://redis.internal:6379
    workflow: image-generation
    max_concurrent_count: 2

workflow:
  id: image-generation
  # ... 워크플로우 정의
```

**워커 2** (`server-c/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    url: redis://redis.internal:6379
    workflow: image-generation
    max_concurrent_count: 2

workflow:
  id: image-generation
  # ... 워크플로우 정의
```

워커들은 같은 큐에서 경쟁적으로 작업을 가져갑니다 — 먼저 pop한 쪽이 처리합니다.

---

## 7.5 큐 스트리밍 (Queue Streaming)

워크플로우가 스트리밍 출력(예: LLM 토큰 단위 생성)을 반환하는 경우, 큐 디스패치 시스템은 Redis Streams를 사용하여 워커에서 디스패처로 실시간으로 chunk를 전달합니다. 클라이언트는 워크플로우가 로컬에서 실행되는 것처럼 SSE 이벤트를 수신합니다.

### 동작 방식

```
Client ← SSE ← [Dispatcher] ← XREAD ← Redis Stream ← XADD ← [Worker] ← LLM 스트리밍
```

1. 워커가 스트리밍 출력(AsyncIterator)을 반환하는 워크플로우를 실행
2. 워커가 Pub/Sub을 통해 `status: "streaming"` 메시지와 `stream_key`를 발행
3. 워커가 `XADD`로 각 chunk를 Redis Stream에 기록
4. 디스패처가 메타데이터를 수신하고 `RedisStreamIterator`를 생성하여 워크플로우 출력으로 반환
5. HTTP 서버 어댑터가 AsyncIterator를 감지하고 SSE 응답으로 렌더링
6. 워커가 완료 시 `done` (또는 `error`) sentinel 이벤트를 기록

### 별도 설정 불필요

큐 스트리밍은 자동으로 동작합니다 — 추가 설정이 필요 없습니다. 워커의 워크플로우가 스트리밍 출력을 생성하면 Redis Streams를 통해 chunk가 전달되고, 스트리밍이 아닌 출력은 기존 JSON 결과 경로를 사용합니다.

기존 `name` 필드에 `:stream` 접미사를 추가하여 스트림 키가 생성됩니다:

| 키 | 패턴 | Redis 타입 |
|----|------|-----------|
| 큐 | `{name}:{workflow_id}` | LIST |
| 결과 | `{name}:{workflow_id}:{run_id}` | STRING |
| 결과 채널 | `{name}:{workflow_id}:{run_id}` | Pub/Sub |
| **스트림** | `{name}:{workflow_id}:{run_id}:stream` | **STREAM** |

### 예제: 큐를 통한 스트리밍 채팅

**디스패처** (`dispatcher/model-compose.yml`):
```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
  queue:
    driver: redis
    host: localhost
    port: 6379
    name: my-queue
  webui:
    driver: gradio
    port: 8081

workflow:
  title: Chat with OpenAI GPT-4o (Streaming via Queue)
  job:
    type: component

component:
  type: workflow
  action:
    workflow: chat
    input:
      prompt: ${input.prompt as text}
    output: ${output as stream/text}
```

**워커** (`subscriber/model-compose.yml`):
```yaml
controller:
  adapter:
    type: queue-subscriber
    driver: redis
    host: localhost
    port: 6379
    name: my-queue
    workflows:
      - chat

workflow:
  id: chat
  title: Chat with OpenAI GPT-4o (Streaming)
  job:
    component: openai
    input:
      prompt: ${input.prompt}
    output: ${output as stream/text}

component:
  id: openai
  type: http-client
  base_url: https://api.openai.com/v1
  action:
    path: /chat/completions
    method: POST
    headers:
      Authorization: Bearer ${env.OPENAI_API_KEY}
      Content-Type: application/json
    body:
      model: gpt-4o
      messages:
        - role: user
          content: ${input.prompt as text}
      stream: true
    stream_format: json
    output: ${response[].choices[0].delta.content}
```

**클라이언트 요청:**
```bash
curl -N -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{
    "input": { "prompt": "바다에 대한 짧은 시를 써줘." },
    "output_only": true,
    "wait_for_completion": true
  }'
```

응답은 SSE로 스트리밍됩니다:
```
data: 파도가
data:  해변에
data:  부딪히며
data:  노래하네
...
```

### 스트림 메시지 형식

Redis Stream의 각 엔트리에는 `event` 필드가 포함됩니다:

| 이벤트 | 필드 | 설명 |
|--------|------|------|
| `chunk` | `event`, `data` | 스트리밍 chunk (JSON 또는 텍스트) |
| `done` | `event` | 스트림 정상 완료 |
| `error` | `event`, `data` | 에러 발생, `data`에 에러 메시지 포함 |

### 엣지 케이스

**워커 중단**: 워커가 chunk 기록 도중 종료되어 sentinel 이벤트를 기록하지 못한 경우, 디스패처의 `RedisStreamIterator`가 큐의 `timeout` 설정에 따라 타임아웃됩니다. 스트림 키는 Redis TTL(`result_ttl`)에 의해 자동 정리됩니다.

**클라이언트 연결 끊김**: 클라이언트가 SSE 연결을 끊으면 HTTP 서버가 `RedisStreamIterator`의 반복을 중단합니다. 워커 측에서는 관계없이 Redis Stream에 기록을 완료합니다(fire-and-forget). 스트림은 TTL에 의해 만료됩니다.

**비스트리밍 출력**: 워크플로우가 일반 결과(AsyncIterator가 아닌)를 반환하면 기존 JSON 결과 경로(`SETEX` + `PUBLISH`)가 사용됩니다. 스트리밍 키는 생성되지 않습니다.

---

## 7.6 동시 실행 제어

`max_concurrent_count` 설정은 HTTP 서버와 MCP 서버 모두에서 사용 가능하며, 컨트롤러 레벨에서 동시에 실행할 수 있는 워크플로우 수를 제한합니다.

### 기본 설정

```yaml
controller:
  adapter:
    type: http-server  # 또는 mcp-server
  max_concurrent_count: 5  # 최대 5개 동시 실행으로 제한
```

### 동작 방식

- `max_concurrent_count: 0` (기본값): 무제한 동시 실행, Task 큐 비활성화
- `max_concurrent_count: 1`: 한 번에 하나의 워크플로우만 실행 (순차 실행)
- `max_concurrent_count: N` (N > 1): 최대 N개까지 동시 실행, 초과 시 큐에서 대기

Task 큐가 활성화되면 (`max_concurrent_count > 0`):
1. 새 워크플로우 실행 요청이 큐에 추가됩니다
2. 최대 `max_concurrent_count`개의 Worker가 큐에서 Task를 가져와 실행합니다
3. `wait_for_completion: true`인 경우에도 큐에서 대기하다가 실행됩니다

### 사용 사례

```yaml
# 기본 설정: 무제한
controller:
  adapter:
    type: http-server
  max_concurrent_count: 0

# GPU 리소스 제한이 필요한 경우
controller:
  adapter:
    type: http-server
  max_concurrent_count: 3  # 전체 워크플로우 실행을 3개로 제한
```

### 컨트롤러 vs 컴포넌트 레벨 제어

동시 실행 제어는 두 가지 레벨에서 가능합니다:

**컨트롤러 레벨** (`controller.max_concurrent_count`):
- 전체 워크플로우 실행 수를 제한합니다
- 모든 워크플로우에 공통으로 적용됩니다
- 전체 시스템 리소스(CPU, 메모리)를 보호할 때 사용합니다

**컴포넌트 레벨** (`component.max_concurrent_count`):
- 특정 컴포넌트의 동시 호출 수를 제한합니다
- 스트리밍 액션은 스트림이 끝날 때까지, 또는 30초 동안 아무도 읽지 않을 때까지 호출 수에 포함됩니다
- 컴포넌트별로 독립적으로 설정 가능합니다
- GPU, 외부 API rate limit 등 특정 리소스를 보호할 때 사용합니다

예시:
```yaml
controller:
  adapter:
    type: http-server
  max_concurrent_count: 0  # 워크플로우 실행은 무제한

components:
  - id: image-model
    type: model
    max_concurrent_count: 2  # GPU 메모리 제한으로 2개만 동시 실행
    model: stabilityai/stable-diffusion-2-1
    task: image-generation

  - id: openai-api
    type: http-client
    max_concurrent_count: 10  # API rate limit 고려하여 10개로 제한
    base_url: https://api.openai.com/v1
```

**권장 사항**:
- 일반적으로 컴포넌트 레벨에서만 제어하는 것이 더 세밀한 리소스 관리가 가능합니다
- 컨트롤러 레벨 제어는 전체 시스템 과부하를 방지해야 할 때만 사용합니다
- 두 레벨 모두 설정된 경우, 양쪽 제한이 모두 적용됩니다

---

## 7.7 포트 및 호스트 설정

### 호스트 (host)

컨트롤러가 바인딩할 네트워크 인터페이스를 지정합니다.

#### 로컬호스트에서만 접근 허용 (기본값)

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1  # 기본값
    port: 8080       # 기본값
```

- 같은 머신에서만 접근 가능
- 리버스 프록시 뒤에서 실행하거나 보안이 중요한 경우 사용

#### 모든 인터페이스에서 접근 허용

```yaml
controller:
  adapter:
    type: http-server
    host: 0.0.0.0
    port: 8080
```

- 외부에서 접근 가능
- 개발 환경 또는 네트워크에 노출할 때 사용

### 포트 (port)

컨트롤러 API 서버가 사용할 포트를 지정합니다.

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
```

### 기본 경로 (base_path)

모든 API 엔드포인트의 접두사를 설정합니다.

#### 기본 경로 없음 (기본값)

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
  # base_path 없음
```

엔드포인트:
- `POST /workflows/runs`
- `GET /workflows`
- `GET /tasks/{task_id}`

#### 기본 경로 지정

```yaml
controller:
  adapter:
    type: http-server
    port: 8080
    base_path: /api
```

엔드포인트:
- `POST /api/workflows/runs`
- `GET /api/workflows`
- `GET /api/tasks/{task_id}`

### 리버스 프록시 설정

Nginx나 Caddy 같은 리버스 프록시 뒤에서 실행하는 경우입니다.

#### model-compose 설정

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1  # 프록시에서만 접근
    port: 8080
    base_path: /ai   # 프록시 경로와 일치
```

#### Nginx 설정 예시

```nginx
server {
    listen 80;
    server_name example.com;

    location /ai/ {
        proxy_pass http://127.0.0.1:8080/ai/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

이제 외부에서 `http://example.com/ai/workflows/runs`로 접속하면, Nginx가 이를 내부의 `http://127.0.0.1:8080/ai/workflows/runs`로 전달합니다.

---

## 7.8 그레이스풀 셧다운 (Graceful Shutdown)

컨트롤러가 종료 신호(`Ctrl+C`, `model-compose down`, 컨테이너 SIGTERM, K8s 파드 종료)를 받으면, in-flight 요청을 유실하거나 클라이언트에 오류를 노출하지 않고 깨끗하게 정지해야 합니다. 컨트롤러는 상위 로드 밸런서 및 리버스 프록시와 협조하는 2단계 셧다운을 지원합니다.

### 셧다운 단계

```
[정상]                                       → /health: 200 ok
                                             → 워크플로 요청: 수락

  (종료 신호 수신)
      ↓
[shutdown_pending, shutdown_pending_period 동안]
                                             → /health: 503 shutdown_pending
                                             → 워크플로 요청: 계속 수락
                                             ← 로드 밸런서가 unhealthy 감지, 트래픽 드레인

      ↓ (shutdown_pending_period 경과 후)
[shutting_down]                              → /health: 503 shutting_down
                                             → 워크플로 요청: 거절 (503)
                                             → in-flight 태스크 드레인 (최대 shutdown_timeout)
                                             → components/gateways/listeners 정지
```

`shutdown_pending` 단계는 트래픽 라우터(로드 밸런서, 서비스 메시, K8s readiness probe)가 실패한 헬스체크를 관측하고 이 인스턴스를 풀에서 제거할 시간을 확보하기 위해 존재합니다. 이 단계가 없으면 종료 신호와 라우터의 다음 프로브 사이의 짧은 시간 동안 도착하거나 이미 진행 중인 요청이 `503`으로 실패할 수 있습니다.

### 설정

| 필드 | 기본값 | 설명 |
|------|--------|------|
| `shutdown_pending_period` | `0s` | `shutdown_pending` 단계의 지속 시간. 로드 밸런서의 장애 감지 시간보다 약간 길게 설정하세요. |
| `shutdown_timeout` | `30s` | `shutting_down` 단계에서 in-flight 태스크를 강제 취소하기 전까지 대기할 최대 시간. |

**기본값 (`shutdown_pending_period: 0s`)**: `shutdown_pending` 단계를 건너뛰고 곧바로 `shutting_down`으로 진입합니다. 로컬 개발 환경이나 컨트롤러 앞에 로드 밸런서가 없는 경우에 적합합니다.

### 기본 예시

```yaml
controller:
  type: http-server
  port: 8080
  shutdown_pending_period: 15s   # 로드 밸런서가 트래픽을 드레인할 시간 확보
  shutdown_timeout: 30s           # in-flight 태스크를 최대 30초 대기
```

### Kubernetes 예시

파드의 readiness probe 및 `terminationGracePeriodSeconds`와 함께 `shutdown_pending_period`를 사용하면, 컨트롤러가 요청 수신을 중단하기 전에 K8s가 Service 엔드포인트 목록에서 파드를 제거합니다.

```yaml
# model-compose.yml
controller:
  type: http-server
  port: 8080
  shutdown_pending_period: 15s
  shutdown_timeout: 30s
```

```yaml
# k8s deployment
spec:
  template:
    spec:
      # 15s (pending) + 30s (in-flight drain) + 여유
      terminationGracePeriodSeconds: 60
      containers:
        - name: model-compose
          readinessProbe:
            httpGet:
              path: /health
              port: 8080
            periodSeconds: 5
            failureThreshold: 2   # ~10초 안에 unhealthy 감지
```

타임라인은 다음과 같습니다:

1. K8s가 `SIGTERM` 전송 → 컨트롤러가 `shutdown_pending`에 진입하고 `/health`가 `503` 반환 시작.
2. ~10초 안에 kubelet readiness probe가 두 번 실패하고 K8s가 Service 엔드포인트에서 파드 제거.
3. 15초 pending 기간 중 남은 ~5초는 kube-proxy / 인그레스 컨트롤러로의 전파 시간 커버.
4. 컨트롤러가 `shutting_down`에 진입, in-flight 태스크를 최대 30초 드레인, 그 후 파드 종료.

### 헬스체크 응답

`/health` 엔드포인트는 현재 셧다운 상태를 반영합니다:

| 단계 | 상태 코드 | 본문 |
|------|-----------|------|
| 정상 | `200` | `{ "status": "ok" }` |
| 셧다운 대기 | `503` | `{ "status": "shutdown_pending" }` |
| 셧다운 진행 | `503` | `{ "status": "shutting_down" }` |

대부분의 로드 밸런서는 상태 코드만 확인하지만, 본문은 디버깅 및 모니터링 대시보드에서 유용합니다.

### 워크플로 요청 동작

- **shutdown_pending 중**: `POST /workflow` 및 기타 워크플로 엔드포인트는 정상적으로 동작합니다. 이 단계의 존재 이유입니다.
- **shutting_down 중**: 워크플로 요청은 `503 Service Unavailable`로 거절됩니다 (내부적으로 `ShutdownError`). 클라이언트는 다른 인스턴스로 재시도해야 합니다.

### `shutdown_pending_period` 값 선택

적절한 값은 사용하는 트래픽 라우터에 따라 다릅니다:

- **AWS ALB / NLB 타깃 그룹**: unhealthy threshold × interval, 보통 15–30초.
- **K8s readinessProbe**: `periodSeconds × failureThreshold` + 엔드포인트 전파 시간 (~5–10초).
- **HAProxy / Nginx 액티브 헬스체크**: check interval × failure threshold.
- **로드 밸런서 없음** (로컬 개발, 단일 인스턴스 배포): `0s`로 충분.

관측된 감지 시간보다 **약간 크게** 설정하세요. 너무 작으면 인스턴스가 요청을 거절하기 시작한 뒤에도 트래픽이 계속 들어오고, 너무 크면 셧다운만 지연될 뿐 문제는 없습니다.

---

## 7.9 컨트롤러 모범 사례

### 1. 환경별 포트 설정

개발, 스테이징, 프로덕션 환경에 따라 다른 포트 사용:

```yaml
controller:
  adapter:
    type: http-server
    port: ${env.PORT | 8080}  # 환경 변수 또는 기본값 8080
    base_path: /api
```

### 2. CORS 적절히 설정

프로덕션에서는 특정 도메인만 허용:

```yaml
# 개발 환경
controller:
  adapter:
    type: http-server
    origins: "*"

# 프로덕션 환경
controller:
  adapter:
    type: http-server
    origins: "https://app.example.com,https://admin.example.com"
```

### 3. 동시 실행 제한 설정

리소스 사용량에 맞게 적절한 `max_concurrent_count` 설정:

```yaml
# GPU 사용 워크플로우 - 제한적 동시 실행
controller:
  adapter:
    type: http-server
    port: 8080
  max_concurrent_count: 2  # GPU 메모리 제한 고려

# 가벼운 API 호출 워크플로우 - 많은 동시 실행
controller:
  adapter:
    type: http-server
    port: 8080
  max_concurrent_count: 20
```

### 4. 비동기 실행 활용

긴 실행 시간이 예상되는 워크플로우는 비동기로 실행:

```javascript
// 클라이언트 코드 예시
async function runLongWorkflow(input) {
  // 1. 비동기로 워크플로우 시작
  const response = await fetch('/api/workflows/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      workflow_id: 'long-task',
      input: input,
      wait_for_completion: false
    })
  });

  const { task_id } = await response.json();

  // 2. 폴링으로 상태 확인
  while (true) {
    const taskResponse = await fetch(`/api/tasks/${task_id}`);
    const task = await taskResponse.json();

    if (task.status === 'completed') {
      return task.output;
    } else if (task.status === 'failed') {
      throw new Error(task.error);
    }

    await new Promise(resolve => setTimeout(resolve, 2000)); // 2초 대기
  }
}
```

### 5. 적절한 base_path 사용

리버스 프록시 뒤에서 실행할 때 base_path를 일관되게 설정:

```yaml
controller:
  adapter:
    type: http-server
    host: 127.0.0.1
    port: 8080
    base_path: /ai-service  # 프록시 경로와 정확히 일치
```

### 6. output_only 활용

API 응답 크기를 줄이고 싶을 때 `output_only` 사용:

```yaml
# 클라이언트에서 task_id가 불필요한 경우
POST /api/workflows/runs
{
  "workflow_id": "simple-chat",
  "input": { "prompt": "Hello" },
  "wait_for_completion": true,
  "output_only": true
}

# 응답: task_id, status 없이 출력만 반환
{ "message": "Hello! How can I help?" }
```

---

## 다음 단계

실습해보세요:
- HTTP 서버로 REST API 구축
- MCP 서버로 Streamable HTTP 서버 구축
- 비동기 실행과 Task 상태 조회 활용
- 리버스 프록시 뒤에서 실행

---

**다음 장**: [8장: WebSocket 인터페이스](./08-websocket-interface.md)
