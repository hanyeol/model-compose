# Vast.ai 기반 Chat Completion 스트리밍 (vLLM, Qwen3.6-35B-A3B)

내장 **vLLM** 드라이버를 통해 원격 [Vast.ai](https://vast.ai/)의
**RTX PRO 6000** (Blackwell, 96 GB) 인스턴스 위에서 **Qwen3.6-35B-A3B** —
총 35B / 활성 3B MoE(Mixture-of-Experts) 모델 — 의 토큰을 스트리밍합니다.
Job 출력이 텍스트 스트림이므로 클라이언트는 전체 응답을 기다리지 않고
토큰이 생성되는 대로 바로 받아볼 수 있습니다.

## 개요

이 예제는 세 가지 조각을 결합합니다:

1. **`driver: vllm`** — 원격 GPU에서 vLLM의 paged-attention 엔진으로 Qwen3.6을
   로드. 일반 HuggingFace 드라이버 대비 처리량이 훨씬 높고, continuous
   batching과 KV prefix caching을 지원합니다.
2. **`runtime: vastai`** — 컴포넌트는 첫 요청 시 생성되고 `idle_timeout` 뒤
   중지되는 Vast.ai 인스턴스에서 실행됩니다.
3. **`streaming: true` + `${output as stream/text}`** — 토큰이 모델에서
   나오는 대로 WebSocket을 통해 방출됩니다.

`reasoning_parser`가 Qwen3.6의 `<think>…</think>` 구간을 제거해 사용자에게는
답변 본문만 스트리밍됩니다. 원본 추론 흔적까지 받고 싶다면 그 블록을
제거하세요.

## 준비사항

1. 결제 수단이 등록된 [Vast.ai](https://vast.ai/) 계정.
2. Vast.ai 대시보드에서 생성한 **네트워크 볼륨** — **120 GB 이상**.
   Qwen3.6-35B-A3B bf16 가중치가 ~70 GB이고, 나머지는 pip 캐시, vLLM의
   torch inductor 캐시, 토크나이저 자산 몫입니다. 볼륨 ID를 메모해 두세요.
3. [Vast.ai API 키](https://cloud.vast.ai/account/).

## 환경 설정

이 디렉터리에 `.env` 파일을 만들거나 셸에서 변수를 export 하세요:

```bash
VASTAI_API_KEY=your-vastai-api-key
VASTAI_VOLUME_ID=your-volume-id
```

선택적 오버라이드:

```bash
VASTAI_GPU_TYPE="RTX PRO 6000 WS"  # 기본값; cloud.vast.ai/create/의 카탈로그 이름과 정확히 일치해야 함
VASTAI_GPU_COUNT=1
VASTAI_CLOUD_TYPE=VERIFIED         # VERIFIED | DATACENTER | UNVERIFIED | ALL
```

## 실행 방법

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

`curl -N`은 클라이언트 측 버퍼링을 비활성화해 토큰이 도착하는 대로
표시되도록 합니다. http://localhost:8081 의 웹 UI도 토큰이 들어오는 대로
점진적으로 렌더링됩니다.

첫 요청 시 수행되는 작업:

1. 이전 세션에서 남은 `mindor-<component>` 레이블의 고아 인스턴스가 있으면
   삭제합니다.
2. Vast.ai에서 `cloud_type`에 맞는 가장 저렴한 RTX PRO 6000 오퍼를 찾아
   임대합니다. `running` 상태까지 보통 ~30–90초 걸립니다.
3. 인스턴스가 볼륨의 pip 캐시로 model-compose를 설치하고 Vast가 매핑해준
   호스트 포트에서 IPC 워커를 시작합니다.
4. model-compose가 `ws://<public_ip>:<mapped_port>`로 연결합니다. 최초
   실행에서는 vLLM이 ~70 GB 가중치를 볼륨에 다운로드한 뒤 엔진 워밍업(CUDA
   graph capture, kernel autotune)에 1–2분이 추가로 걸립니다 — 첫 요청까지
   엔드투엔드로 ~5–10분 정도 예산을 잡으세요. 이후 실행에서는 캐시된
   가중치와 워밍업된 엔진을 재사용해 수 초 안에 시작됩니다.
5. 모델이 생성하는 토큰이 WS 연결을 통해 스트리밍됩니다.

마지막 요청 뒤 10분이 지나면 인스턴스가 자동으로 중지되어 GPU 과금이
멈춥니다. 볼륨(과 캐시된 가중치)은 유지되고, 다음 요청에서는 동일한
인스턴스가 수 초 안에 재개됩니다.

## 입력 / 출력

| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| `system_prompt` | text | 아니오 | 어시스턴트 행동을 지정하는 system 메시지 |
| `user_prompt` | text | 예 | 어시스턴트가 응답할 user 턴 |

Job 출력은 텍스트 스트림(`${output as stream/text}`)이며, HTTP 응답이 청크를
점진적으로 전달합니다.

## vLLM 전용 옵션

`options:` 블록은 요청별 샘플링이 아니라 **엔진 자체**를 튜닝합니다:

| 옵션 | 이 값이 선택된 이유 |
|------|---------------------|
| `dtype: bfloat16` | Qwen3.6 권장 정밀도; 96 GB에 여유 있게 들어감. |
| `max_model_len: 32768` | 네이티브 컨텍스트는 262K지만 1K 추가당 KV 캐시가 ~0.6 GB씩 소모되어, 단일 96 GB GPU에서는 32K가 실용적 상한. 더 늘리려면 `gpu_memory_utilization`을 낮추거나 멀티 GPU로 가야 함. |
| `gpu_memory_utilization: 0.90` | vLLM이 KV 캐시용으로 VRAM의 일정 비율을 선할당. 0.90은 OS/드라이버 여유를 남김; 더 많은 동시 시퀀스를 원하면 0.95까지. |
| `language_model_only: true` | Qwen3.6은 비전 인코더까지 포함한 멀티모달인데, 이 예제는 텍스트 전용이므로 비전 타워를 끄면 ~10 GB VRAM 절약. |
| `enable_expert_parallel: true` | vLLM의 MoE 전용 스케줄링 경로를 사용. 단일 GPU에서는 expert parallelism 자체가 큰 의미는 없지만 전용 코드 경로가 범용 경로보다 빠름. |
| `enable_prefix_caching: true` | 공통 프롬프트 프리픽스(동일한 system 프롬프트 등)를 공유하는 요청들 간에 KV 블록을 재사용. 멀티턴/템플릿 워크로드에서 큰 이득. |

## 커스터마이징

### 추론 흔적까지 받기

`reasoning_parser` 블록을 제거하면 `<think>…</think>` 구간을 포함한 원본
출력이 그대로 스트리밍됩니다. Qwen3.6은 기본이 thinking 모드이며, 더
짧고 빠른 응답을 원하면 커스텀 `chat_template`을 지정하거나 user 메시지
끝에 `/no_think` 지시어를 붙이세요.

### 샘플링

```yaml
action:
  params:
    temperature: 0.9
    top_p: 0.95
    do_sample: true
```

### 더 긴 컨텍스트

Qwen3.6-35B-A3B는 네이티브 262K 토큰까지 지원합니다 (YaRN 스케일링으로 더
확장 가능). `max_model_len`을 늘리면 Vast.ai 스펙도 함께 올려야 합니다 —
`gpu_memory_utilization`을 낮추고 동시 시퀀스 수를 희생하거나, 적절한
Vast.ai GPU 등급으로 `gpu_count: 2+`로 확장하고 `options:`에
`tensor_parallel_size: 2`를 추가하세요.

### 다른 GPU

`VASTAI_GPU_TYPE`을 https://cloud.vast.ai/create/ 의 아무 이름(`H100 SXM`,
`H200` 등)으로 바꾸면 됩니다. 이름은 공백으로 구분되며 카탈로그와 정확히
일치해야 합니다.

## 정리

- `model-compose down`은 인스턴스를 삭제합니다.
- `model-compose stop`은 인스턴스를 프로비저닝된 상태(일시정지)로 유지하므로
  다음 `start`에서 수 초 안에 재개됩니다.
- 네트워크 볼륨은 model-compose가 전혀 건드리지 않으므로 더 이상 필요
  없을 때 Vast.ai 대시보드에서 직접 삭제하세요.

## 비용 예시

- RTX PRO 6000 verified 호스트: 실행 중 시간당 대략 ~$0.70–1.20 (가용성에
  따라 변동이 큼; 스팟 마켓은 변동폭이 큽니다).
- 120 GB 네트워크 볼륨: 호스트별로 다름, 보통 월 몇 달러 수준.
- 요청당 GPU 시간은 vLLM(continuous batching + paged attention + prefix
  caching)이 일반 HuggingFace 드라이버보다 눈에 띄게 짧으므로 QPS가 높은
  워크로드에서 vLLM이 금방 본전을 뽑습니다. 콜드 상태의 비용 대부분은 여전히
  ~30–90초의 인스턴스 기동과 최초 ~70 GB 가중치 다운로드 + ~1–2분의 엔진
  워밍업입니다.

## 참고

- `../huggingface-stream-vastai/` — 동일 모델을 일반 HuggingFace 드라이버로;
  디버깅은 더 쉽지만 고처리량 워크로드에서는 더 느림.
- `../vllm-stream/` — 동일한 vLLM 스트리밍 워크플로우를 로컬에서(Vast.ai 없이).
- `../../../runtime/vastai-whisper/` — 작은(~1.6 GB) 모델로 Vast.ai 런타임
  파이프라인을 엔드투엔드로 검증하는 최소 예제.
