# 4장: 컴포넌트 구성

이 장에서는 model-compose의 다양한 컴포넌트 타입과 정의 방법, 입력/출력 매핑, 재사용 패턴을 다룹니다.

---

## 4.1 컴포넌트 타입

model-compose는 다양한 작업을 수행할 수 있는 여러 컴포넌트 타입을 제공합니다.

### 사용 가능한 컴포넌트 타입

| 타입 | 용도 | 주요 사용 사례 |
|------|------|---------------|
| `agent` | 자율 AI 에이전트 | 워크플로우를 도구로 활용하는 ReAct 루프 |
| `http-client` | 외부 API 호출 | OpenAI, ElevenLabs 등 REST API 통합 |
| `http-server` | HTTP 서비스 제공 | 커스텀 HTTP API 엔드포인트 구현 |
| `websocket-client` | WebSocket 클라이언트 | 원격 WebSocket 서버로 실시간 스트리밍 |
| `websocket-server` | WebSocket 서비스 제공 | 실시간 앱용 WebSocket 엔드포인트 호스팅 |
| `mcp-server` | MCP 서비스 제공 | Model Context Protocol 서버 구현 |
| `mcp-client` | MCP 클라이언트 | MCP 서버와 통신 |
| `model` | 로컬 AI 모델 실행 | 텍스트 생성, 이미지 분석 등 로컬 모델 추론 |
| `agent-memory` | 에이전트 대화 메모리 | 세션 기반 대화 히스토리 저장/윈도우/요약 |
| `model-tokenizer` | 모델 토크나이저 | 모델 토크나이저를 사용한 토큰 인코딩, 디코딩, 카운팅 |
| `model-trainer` | 모델 훈련 | 파인튜닝, LoRA 훈련 |
| `datasets` | 데이터셋 로드 | 훈련/평가 데이터셋 로드 및 처리 |
| `vector-processor` | 벡터 연산 | 임베딩 벡터에 대한 유사도·거리·top-k 랭킹·정규화·집계 연산 |
| `vector-store` | 벡터 DB 연동 | Chroma, Milvus 등 RAG 시스템 |
| `graph-store` | 그래프 DB 연동 | Neo4j, ArangoDB를 사용한 지식 그래프, 소셜 네트워크 |
| `search-engine` | 풀텍스트 검색 | SQLite FTS5 기반 BM25 키워드 검색 |
| `key-value-store` | 키-값 저장소 | Redis를 사용한 캐싱, 세션 관리 |
| `file-store` | 파일/객체 저장소 | 로컬 파일시스템, AWS S3, GCP Storage, Azure Blob, SFTP 스트리밍 I/O |
| `workflow` | 워크플로우 호출 | 다른 워크플로우를 서브루틴으로 실행 |
| `shell` | 셸 명령 실행 | 스크립트 실행, 시스템 명령 |
| `text-splitter` | 텍스트 분할 | 문서를 청크로 분할 |
| `text-parser` | 구조화 데이터 파싱 | 노이즈가 섞인 자유 형식 텍스트에서 JSON, YAML, XML, 표, 목록, 정규식 매치 추출 |
| `text-renderer` | 템플릿 렌더링 | 템플릿 문자열을 텍스트로 렌더링 — 프롬프트 및 기타 출력 조립 |
| `image-processor` | 이미지 처리 | 이미지 변환, 리사이즈, 필터 등 |
| `image-drawing` | 이미지에 그리기 | Pillow ImageDraw로 도형·텍스트·비트맵 그리기 — 바운딩 박스, 라벨, 키포인트, 마스크 오버레이 |
| `image-compressor` | 이미지 압축 | Pillow, oxipng, pngquant를 통한 PNG 압축 |
| `image-analyzer` | 이미지 속성 측정 | Pillow + numpy로 루마 통계(밝기, 대비, 노출, 어둠), 질감/구조(선명도, 노이즈, 평탄 영역), 색상(팔레트, 색상 다양성) 측정. OpenCV로 그래디언트, 엣지 구조, 다중 스케일 질감, 조명/잉크 구조 측정 |
| `video-scene-detector` | 비디오 장면 감지 | PySceneDetect, FFmpeg, TransNetV2를 사용한 장면 전환 감지 |
| `video-gradual-scene-detector` | 점진적 장면 전환 감지 | 하드 컷 디텍터가 못 보는 페이드 / 디졸브 / 와이프 / 슬라이드를 프레임 시퀀스에서 스캔; Farneback 옵티컬 플로우 게이팅으로 한 테이크 안의 팬·줌 제외 (OpenCV) |
| `video-converter` | 비디오 변환 | 비디오 트랜스코딩/포맷 변환 (컨테이너, 코덱, 해상도 등) |
| `video-encoder` | 비디오 인코딩 | PIL 프레임을 비디오로 인코딩하거나 기존 비디오를 재인코딩, 선택적 오디오 트랙 결합 (ffmpeg) |
| `video-frame-extractor` | 비디오 프레임 추출 | 비디오를 PIL 이미지 프레임으로 디코딩하며 샘플링과 시간 범위 지원 |
| `video-frame-analyzer` | 프레임 시퀀스 속성 측정 | numpy로 시간 노이즈, 쌍 차이, 제로 픽셀 비율 측정. OpenCV로 움직임 쌍, 중복 프레임 pulldown 주기(24→30 fps), 선명도 진동(프레임 보간 지문) 측정 |
| `video-motion-estimator` | 프레임 쌍 운동 추정 | OpenCV로 Lucas-Kanade 특징점 추적 + RANSAC similarity 피팅: 리짓드 운동(`zoom_per_s`, `pan_px_per_s`, inlier 비율)과 Ken Burns 검출(정지 이미지 + 카메라 이동 스코어) |
| `video-scene-transition-classifier` | 씬 경계 라벨링 | `video-scene-detector`가 찾은 각 씬 경계를 `cut`, `jump`, `dissolve`, `fade_in`, `fade_out`, `flash`, `wipe`, `slide`, `blur`, `unknown` 중 하나로 분류 (numpy); `opencv` 드라이버는 특징점 추적 + 어파인 추정으로 모션에 숨겨진 컷(`whip`, `zoom`, `spin`, `shake`, `glitch`) 라벨을 추가 |
| `video-clipper` | 비디오 구간 클리핑 | ffmpeg 스트림 카피로 비디오에서 하나 이상의 시간 범위를 무손실로 잘라내기 |
| `video-processor` | 프레임 단위 비디오 DSP | ffmpeg 필터로 리사이즈, 크롭, 패딩, 반전, 회전, 배속 (`setpts` + `atempo`로 A/V 동기화) |
| `video-analyzer` | 비디오 속성 측정 | ffmpeg 필터로 블랙 프레임·프리즈·밝기·움직임 측정 |
| `audio-extractor` | 오디오 추출 | 비디오/미디어에서 오디오 스트림 추출 |
| `audio-converter` | 오디오 변환 | 오디오 트랜스코딩/포맷 변환 (코덱, 샘플레이트, 채널 등) |
| `audio-feature-extractor` | 오디오 특징 추출 | 시각화용 프레임별 스펙트럼 밴드 / 파형 포인트 |
| `audio-analyzer` | 오디오 레벨 측정 | ffmpeg 필터로 라우드니스(LUFS/LRA), 피크, RMS/게인, 클리핑, 무음 측정 |
| `audio-clipper` | 오디오 구간 클리핑 | ffmpeg 스트림 카피로 오디오에서 하나 이상의 시간 범위를 무손실로 잘라내기 |
| `audio-processor` | 오디오 DSP 체인 | pedalboard + librosa + soxr + pyloudnorm 기반: 시간/샘플레이트(resample, speed, pitch-shift), EQ(하이/로우패스, bell, shelf), 다이나믹스(compressor, gate, limiter), 공간(chorus, delay, reverb), 레벨(gain, normalize RMS/peak/LUFS), 편집(트림/페이드), 음성 익명화 |
| `model-3d-loader` | 3D 모델 로드 | 3D 자산 파일을 파이프라인에 `Model3DStreamResource`로 수집 — 교환 포맷(glb/gltf/obj/ply/stl/fbx)은 trimesh, `.blend` 씬은 헤드리스 Blender(오브젝트 선택, 모디파이어 평가 지원) |
| `model-3d-converter` | 3D 모델 변환 | trimesh를 통해 3D 자산을 포맷 간 변환 (glb/gltf/obj/stl/ply/dae/off/3mf) |
| `model-3d-analyzer` | 3D 모델 속성 분석 | trimesh(+ point-density에 scipy)로 3D 자산을 변형하지 않고 속성 측정 — 질량 중심, AABB, 부피, 표면적, 토폴로지, 연결 성분, 볼록 껍질, OBB, 관성, 메쉬 품질, 홀, 주축, 곡률, 포인트 밀도, 색상 통계. 조립된 모델은 결합 물림, 간섭, 자유도, 정적 안정성, 결합 세기도 검사 |
| `model-3d-assembler` | 부품으로 3D 모델 조립 | 조립 명세에 따라 카탈로그 부품을 포트끼리 맞물려 배치. 부품 카탈로그와 결합 규칙은 데이터로 받고, 조립 그래프를 담은 glTF 장면을 출력 |
| `camera-pose-estimator` | 사진에서 카메라 포즈 복원 | COLMAP/pycolmap 기반 Structure-from-Motion 재구성(SIFT + 점진적 매핑); 이미지별 포즈와 3DGS/NeRF/메쉬 다운스트림에 바로 소비 가능한 COLMAP 포맷 워크스페이스 반환 |
| `media-inspector` | 미디어 메타데이터 조회 | ffprobe 또는 exiftool로 디코딩 없이 코덱·재생시간·해상도·EXIF/GPS 등 조회 |
| `web-scraper` | 웹 스크래핑 | CSS/XPath를 사용한 웹 데이터 추출 |
| `web-browser` | 브라우저 자동화 | Chrome DevTools Protocol을 통한 브라우저 제어 |
| `screen-capture` | 로컬 화면·오디오 캡처 | 데스크탑/영역/창/시스템·마이크 오디오를 연속 인코딩 스트림으로 방출 |
| `audio-capture` | 로컬 오디오 캡처 | 마이크 또는 시스템 루프백을 연속 인코딩 스트림으로 방출 |
| `video-capture` | 로컬 카메라 캡처 | 웹캠, 캡처 카드, 가상 카메라를 연속 인코딩 스트림으로 방출 |
| `rtmp-publisher` | RTMP 엔드포인트 발행 | YouTube Live, Twitch, Facebook Live 등으로 비디오·프레임·오디오 라이브 스트리밍 (ffmpeg) |
| `video-playback` | 로컬 비디오 재생 | ffplay로 네이티브 창을 열어 비디오 소스를 재생하며, 오디오는 시스템 기본 출력으로 라우팅 |

### 컴포넌트 선택 가이드

**외부 API 통합**
- OpenAI, Anthropic 등 → `http-client`
- 커스텀 REST API → `http-client`

**로컬 AI 모델**
- 로컬 추론 → `model`
- 비전 태스크 (로컬 이미지의 얼굴/포즈/손/객체 검출 및 이미지 세그멘테이션) → `model` + `task: face-detection`, `task: pose-detection`, `task: hand-detection`, `task: object-detection`, `task: image-segmentation` ([Model Component 레퍼런스](../../reference/compose/components/model.md) 참고)
- vLLM, Ollama 등 백엔드 사용 → `http-server`
- 훈련 → `model-trainer`

**데이터 처리**
- 대화 메모리 → `agent-memory`
- 벡터 연산 (유사도, top-k, 정규화, 집계) → `vector-processor`
- 벡터 저장 → `vector-store`
- 그래프 저장 → `graph-store`
- 풀텍스트 검색 → `search-engine`
- 키-값 저장 → `key-value-store`
- 텍스트 분할 → `text-splitter`
- 자유 형식 텍스트에서 구조화 데이터 추출 (JSON/YAML/XML/표/목록/정규식) → `text-parser`
- 프롬프트 / 텍스트 템플릿 렌더링 (템플릿 문자열을 텍스트로 렌더링) → `text-renderer`
- 이미지 처리 (리사이즈, 크롭, 필터, 오버레이, 영역 모자이크/채우기) → `image-processor`
- 이미지 그리기 (바운딩 박스, 라벨, 키포인트, 마스크 오버레이) → `image-drawing`
- 이미지 압축 (PNG) → `image-compressor`
- 이미지 분석 (밝기, 대비, 선명도/블러, 노출 클리핑, 어둠, 노이즈, 평탄 영역, 팔레트, 색상 다양성, 그래디언트, 엣지 구조, 다중 스케일 질감, 조명/잉크 구조) → `image-analyzer`
- 비디오 장면 감지 → `video-scene-detector`
- 점진적 장면 전환 (하드 컷 디텍터가 못 보는 페이드 / 디졸브 / 와이프 / 슬라이드) → `video-gradual-scene-detector`
- 비디오 프레임 추출 → `video-frame-extractor`
- 프레임 시퀀스 분석 (시간 노이즈, 쌍 차이, 제로 픽셀 비율, 움직임 쌍, pulldown 주기, 선명도 진동) → `video-frame-analyzer`
- 프레임 쌍 운동 추정 (리짓드 zoom/pan 속도, Ken Burns 검출) → `video-motion-estimator`
- 씬 전환 라벨링 (`video-scene-detector`가 찾은 경계를 cut/jump/dissolve/fade/flash/wipe/slide/blur로 분류, opencv 드라이버는 whip/zoom/spin/shake/glitch 추가) → `video-scene-transition-classifier`
- 비디오 인코딩 (프레임 → 비디오, 또는 재인코딩) → `video-encoder`
- 비디오 / 오디오 클리핑 (무손실 시간 범위 잘라내기) → `video-clipper` / `audio-clipper`
- 프레임 단위 비디오 DSP (리사이즈, 크롭, 패딩, 반전, 회전, 오디오 동기화 배속) → `video-processor`
- 비디오 분석 (블랙 프레임, 프리즈, 밝기, 움직임) → `video-analyzer`
- 오디오 특징 추출 (시각화용 스펙트럼 / 파형) → `audio-feature-extractor`
- 오디오 분석 (라우드니스, 피크, 게인, 클리핑, 무음 감지) → `audio-analyzer`
- 오디오 DSP (배속 / 피치 시프트, EQ, 컴프레서, 정규화, 무음 트림, 페이드 인/아웃, 음성 익명화) → `audio-processor`
- 미디어 메타데이터 조회 (코덱, 재생시간, EXIF/GPS 등) → `media-inspector`
- 3D 모델 로드 (glb/gltf/obj/ply/stl/fbx/.blend를 표준 `Model3DStreamResource`로; Blender 드라이버는 씬 오브젝트/컬렉션 선택과 모디파이어 평가 지원) → `model-3d-loader`
- 3D 모델 포맷 변환 (glb/gltf/obj/stl/ply/dae/off/3mf) → `model-3d-converter`
- 3D 모델 속성 분석 (질량 중심, AABB, 부피, 표면적, 토폴로지, 연결 성분, 볼록 껍질, OBB, 관성, 메쉬 품질, 홀, 주축, 곡률, 포인트 밀도, 색상 통계) → `model-3d-analyzer`
- 부품을 포트로 조립한 뒤 결합 물림·충돌·자유도·넘어짐·결합 세기 검사 → `model-3d-assembler` + `model-3d-analyzer`
- 사진에서 카메라 포즈 복원 (COLMAP 기반 Structure-from-Motion; 3DGS/NeRF/메쉬 파이프라인용 COLMAP 포맷 워크스페이스 생성) → `camera-pose-estimator`
- 웹 스크래핑 → `web-scraper`

**브라우저 자동화**
- 브라우저 제어 (CDP) → `web-browser`

**라이브 캡처**
- 로컬 화면 / 영역 / 창 / 시스템 오디오를 라이브 소스로 → `screen-capture`
- 로컬 마이크 또는 시스템 오디오를 라이브 소스로 → `audio-capture`
- 로컬 카메라 / 캡처 카드 / 가상 카메라를 라이브 소스로 → `video-capture`

**라이브 방송**
- RTMP 엔드포인트(YouTube Live, Twitch, Facebook Live 등)로 비디오·프레임·오디오 발행 → `rtmp-publisher`

**로컬 재생**
- 호스트 머신의 네이티브 창에서 비디오 파일 / URL / 스트림 재생 → `video-playback`

**AI 에이전트**
- 도구를 활용하는 자율 에이전트 → `agent`

**워크플로우 조합**
- 서브 워크플로우 → `workflow`
- 시스템 작업 → `shell`

---

## 4.2 컴포넌트 정의 방법

### 기본 구조

모든 컴포넌트는 다음 기본 구조를 따릅니다:

```yaml
components:
  - id: unique-component-id
    type: component-type
    # 타입별 설정...
    output:
      # 출력 매핑...
```

### 필수 속성

- `id`: 컴포넌트의 고유 식별자
- `type`: 컴포넌트 타입

### 선택 속성

- `output`: 출력 데이터 매핑
- `actions`: 여러 액션 정의 (다중 액션 컴포넌트)

### 단일 액션 vs 다중 액션 컴포넌트

컴포넌트는 단일 액션 또는 다중 액션으로 정의할 수 있습니다.

#### 단일 액션 컴포넌트

하나의 작업만 수행하는 컴포넌트는 액션 관련 필드를 `action:` 아래에 감쌉니다:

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

사용:
```yaml
workflow:
  jobs:
    - component: send-email
      input:
        to: "user@example.com"
        subject: "Welcome"
        body: "Hello!"
```

#### 다중 액션 컴포넌트

하나의 컴포넌트에 여러 작업을 정의:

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

사용:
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

#### 언제 다중 액션을 사용할까?

**다중 액션 사용이 적합한 경우:**
- 동일한 API 서비스의 여러 엔드포인트를 사용
- 공통 인증/헤더를 공유
- 관련된 작업들을 논리적으로 그룹화

**단일 액션 사용이 적합한 경우:**
- 단순하고 독립적인 작업
- 재사용이 제한적인 특정 작업
- 빠른 프로토타이핑

---

## 4.3 입력/출력 매핑

### 입력 매핑

컴포넌트에 데이터를 전달하는 방법:

#### 방법 1: 직접 매핑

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

워크플로우에서 사용:
```yaml
workflow:
  jobs:
    - component: translator
      input:
        text: "Hello"
        language: "ko"
```

#### 방법 2: 전체 입력 전달

```yaml
components:
  - id: processor
    type: http-client
    action:
      endpoint: https://api.example.com/process
      body: ${input}  # 전체 입력을 그대로 전달
```

### 출력 매핑

컴포넌트의 결과를 추출하는 방법:

#### 기본 출력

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

워크플로우에서 사용:
```yaml
workflow:
  jobs:
    - component: chatgpt
      output:
        answer: ${output.content}  # 컴포넌트 출력의 content 필드
        usage: ${output.tokens}     # 컴포넌트 출력의 tokens 필드
```

#### 전체 응답 출력

```yaml
components:
  - id: api-call
    type: http-client
    action:
      endpoint: https://api.example.com/data
      output: ${response}  # 전체 응답
```

#### 타입 변환과 함께

```yaml
components:
  - id: image-gen
    type: http-client
    action:
      endpoint: https://api.images.com/generate
      output: ${response.image as base64}
```

### 입출력 흐름 예제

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

## 4.4 재사용 패턴

### 패턴 1: 모델별 컴포넌트 분리

모델이나 서비스별로 컴포넌트를 분리하여 명확한 책임 부여:

```yaml
components:
  # OpenAI GPT-4o 전용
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

  # Anthropic Claude 전용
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

  # 음성 합성 전용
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

### 패턴 2: 다중 액션 컴포넌트

하나의 서비스에 여러 액션을 정의:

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

사용:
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

### 패턴 3: 컴포넌트 체이닝

작은 컴포넌트를 조합하여 복잡한 로직 구성:

```yaml
components:
  - id: fetch-data
    type: http-client
    action:
      endpoint: https://api.data.com/fetch
      output: ${response.data}

  - id: process-data
    type: shell
    command: [ python, process.py, "${input.data}" ]
    output:
      result: ${result.stdout}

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

구조 다이어그램:
```mermaid
graph LR
    fetch["Job: fetch"]
    process["Job: process"]
    save["Job: save"]

    fetch -->|raw data| process
    process -->|processed data| save

    fetch -.-> comp1[[Component:<br/>fetch-data]]
    process -.-> comp2[[Component:<br/>process-data]]
    save -.-> comp3[[Component:<br/>save-result]]
```

### 패턴 4: 환경별 컴포넌트

환경에 따라 다른 엔드포인트 사용:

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
# 개발 환경
export API_ENDPOINT=https://dev-api.example.com
export API_KEY=dev-key
model-compose up

# 프로덕션 환경
export API_ENDPOINT=https://api.example.com
export API_KEY=prod-key
model-compose up
```

### 패턴 5: 워크플로우 모듈화

워크플로우를 컴포넌트로 재사용:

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

구조 다이어그램:
```mermaid
graph LR
    subgraph main["Workflow: main"]
        direction TB
        job1["Job: preprocess"]
        job2["Job: analyze"]
    end

    subgraph wf2["Workflow: preprocessing"]
        direction TB
        job3["Job: clean"]
        job4["Job: normalize"]
    end

    comp1[[Component:<br/>preprocess]]

    job1 -.->|①| comp1
    comp1 -.->|②| wf2
    job3 -->|③| job4
    wf2 -.->|④| job1
    job1 -->|⑤| job2
```

---

## 4.5 런타임 구성

컴포넌트는 필요에 따라 다른 런타임 환경에서 실행할 수 있습니다. 런타임은 컴포넌트가 어디서 어떻게 실행되는지를 결정합니다.

### 사용 가능한 런타임

model-compose는 네 가지 런타임 타입을 지원합니다:

| 런타임 | 격리 수준 | 속도 | 오버헤드 | 적합한 용도 |
|--------|----------|------|----------|------------|
| `embedded` | 없음 | 빠름 | 최소 | 가벼운 작업, 기본 선택 |
| `process` | 프로세스 수준 | 중간 | 중간 | 무거운 모델, GPU 격리 |
| `virtualenv` | 프로세스 + 의존성 | 중간 (최초 실행은 느림) | 중간 | 컴포넌트별 Python 버전이나 의존성 충돌 분리 |
| `docker` | 컨테이너 수준 | 느림 | 높음 | 프로덕션 배포 |

### Embedded 런타임 (기본값)

컨트롤러와 같은 프로세스에서 컴포넌트를 실행합니다.

```yaml
components:
  - id: text-generator
    type: model
    runtime: embedded  # 또는 생략 가능 (embedded가 기본값)
    task: text-generation
    model: gpt2
```

**사용 시기:**
- 간단한 API 호출
- 가벼운 모델
- 빠른 응답 필요
- 개발 및 테스트

### Process 런타임

별도의 Python 프로세스에서 컴포넌트를 실행하여 메모리를 격리합니다.

```yaml
components:
  - id: heavy-model
    type: model
    runtime: process
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**사용 시기:**
- 대형 모델 (70B+ 파라미터)
- 다중 GPU 활용
- 블로킹 작업
- 크래시 격리 필요

**고급 설정:**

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

**다중 GPU 예시:**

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

### Virtualenv 런타임

격리된 Python 가상환경 안에서 컴포넌트를 실행하여, 컴포넌트마다 독자적인 의존성 스택을 가질 수 있게 합니다. Docker 없이도 의존성 격리가 가능합니다.

```yaml
components:
  - id: training-job
    type: shell
    runtime: virtualenv
    command: [python, train.py]
```

**사용 시기:**
- 특정 Python 버전이 필요한 컴포넌트
- pip 의존성이 호스트나 다른 컴포넌트와 충돌하는 경우
- Docker보다 가볍지만 단순 서브프로세스보다 강한 격리가 필요할 때

**동작 방식:**
- `.runtime/components/<id>/venv` 경로에 venv 생성 (`path`로 변경 가능)
- 호스트의 `mindor` 소스를 복사하고 `requirements.txt`를 venv에 설치
- 워커 서브프로세스는 venv의 Python으로 실행되며, 컨트롤러와는 파이프 기반 채널로 통신
- 최초 실행은 pip install로 인해 느리지만, 호스트 `mindor` 버전이 같으면 다음 실행부터는 재주입을 건너뜀

**고급 설정:**

```yaml
components:
  - id: training-job
    type: shell
    runtime:
      type: virtualenv
      driver: pyenv          # 'python' (현재 인터프리터) 또는 'pyenv' (지정 버전)
      python: "3.12.0"       # driver가 'pyenv'일 때 필수
      path: .venv/training   # 기본값: .runtime/components/<id>/venv
      env:
        CUDA_VISIBLE_DEVICES: "0"
      start_timeout: 300s
      stop_timeout: 30s
    command: [python, train.py]
```

깨끗하게 재설치하려면 `.runtime/components/<id>/` 아래(또는 `path`에 지정한 경로의) venv 디렉토리를 삭제하면 됩니다.

### Docker 런타임

격리된 Docker 컨테이너에서 컴포넌트를 실행합니다.

```yaml
components:
  - id: isolated-model
    type: model
    runtime: docker
    task: text-generation
    model: meta-llama/Llama-3.1-70B
```

**사용 시기:**
- 프로덕션 배포
- 보안이 중요한 워크로드
- 재현 가능한 환경
- 멀티 테넌트 시나리오

### 런타임 선택 가이드

**Embedded** → 대부분의 사용 사례에서 시작
**Process** → 격리 또는 무거운 워크로드가 필요할 때 업그레이드
**Virtualenv** → 컴포넌트마다 고유한 Python 버전이나 pip 의존성이 필요할 때 선택
**Docker** → 프로덕션 및 보안 요구사항에 사용

---

## 4.6 컴포넌트 모범 사례

### 1. 명확한 네이밍

```yaml
# Good
- id: openai-gpt4o-chat
- id: elevenlabs-tts-multilingual
- id: slack-send-message

# Bad
- id: comp1
- id: api
- id: process
```

### 2. 입출력 문서화

```yaml
components:
  - id: translator
    type: http-client
    # Input: { text: string, target_lang: string }
    # Output: { translated: string, detected_lang: string }
    action:
      endpoint: https://api.translate.com/v1/translate
      body:
        text: ${input.text}
        target: ${input.target_lang}
      output:
        translated: ${response.translation}
        detected_lang: ${response.source_language}
```

### 3. 환경 변수 사용

```yaml
# Good - 환경 변수 사용
components:
  - id: api-client
    type: http-client
    action:
      endpoint: ${env.API_ENDPOINT}
      headers:
        Authorization: Bearer ${env.API_KEY}

# Bad - 하드코딩
components:
  - id: api-client
    type: http-client
    action:
      endpoint: https://api.example.com
      headers:
        Authorization: Bearer sk-hardcoded-key
```

---

## 다음 단계

실습해보세요:
- 다양한 컴포넌트 타입 실험하기
- 재사용 가능한 컴포넌트 라이브러리 구축하기
- 복잡한 워크플로우를 작은 컴포넌트로 분해하기

---

**다음 장**: [5. 워크플로우 작성](./05-writing-workflows.md)
