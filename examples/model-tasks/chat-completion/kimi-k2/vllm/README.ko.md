# Kimi K2.6를 사용한 채팅 완성 (vLLM)

이 예제는 Moonshot AI의 프론티어급 MoE 채팅 모델인 **Kimi K2.6**을 vLLM으로 실행합니다.

> **경고: 매우 큰 하드웨어가 필요합니다.** Kimi K2.6은 약 1T 파라미터의 MoE 모델입니다. 네이티브 정밀도에서 서빙하려면 일반적으로 NVLink 및 고속 인터커넥트가 장착된 **H200(또는 동급) 8장**이 필요합니다. 노트북이나 워크스테이션용 예제가 아닙니다.

## 개요

1. **vLLM 엔진**: 격리된 `.venv/vllm` 런타임에서 vLLM이 모델을 로드합니다.
2. **프론티어 MoE**: `moonshotai/Kimi-K2.6`은 Moonshot의 대표 오픈 가중치 채팅 모델입니다.
3. **비스트리밍 채팅**: 전체 응답을 한 번에 반환합니다.

## 준비 사항

### 필수 조건

- `PATH`에서 사용 가능한 model-compose 설치.
- **GPU 클러스터**: NVLink / NVSwitch가 장착된 H200 (141GB) 급 GPU 8장 강력 권장. H100 80GB x 8은 공격적인 양자화 시 가능할 수 있으나 네이티브 타겟은 아닙니다.
- 가중치 저장을 위한 수백 GB 디스크 (안전 마진 포함 약 1TB 계획).
- 초기 다운로드를 위한 고속 네트워크.
- Python 3.10+.

### 환경

1. 예제 디렉터리로 이동:
   ```bash
   cd examples/model-tasks/chat-completion/kimi-k2/vllm
   ```

2. 최초 실행 시 `.venv/vllm` 부트스트랩, vLLM 설치, (매우 큰) 가중치 다운로드가 시작됩니다. 실 서빙 전에 여기 기본값 이상의 텐서 병렬화 및 전문가 병렬화 설정이 필요할 가능성이 높습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "input": {
         "system_prompt": "당신은 유능한 AI 어시스턴트입니다.",
         "user_prompt": "양자 컴퓨팅을 쉬운 말로 설명해 주세요."
       }
     }'
   ```

   **웹 UI 사용:** http://localhost:8081.

   **CLI 사용:**
   ```bash
   model-compose run --input '{
     "system_prompt": "당신은 유능한 AI 어시스턴트입니다.",
     "user_prompt": "양자 컴퓨팅을 쉬운 말로 설명해 주세요."
   }'
   ```

## 컴포넌트 상세

### 채팅 완성 모델 컴포넌트 (vLLM)

- **패밀리**: Moonshot AI Kimi K2 시리즈.
- **저장소**: `moonshotai/Kimi-K2.6`.
- **대략적 파라미터 수**: 전체 약 1T 파라미터 (MoE), 토큰당 일부만 활성화.
- **VRAM**: 멀티 노드 또는 H200 급 8장 서버. 단일 GPU에서는 실행 불가.
- **라이선스**: Kimi K2 커뮤니티 라이선스 (상용 조건은 모델 카드 확인).
- **주요 특징**: 매우 긴 컨텍스트, 강력한 에이전트/도구 호출 성능, 다국어 지원.

### 엔진 옵션

- `max_model_len: 2048` — 보수적으로 설정. 이 규모에서는 컨텍스트 메모리가 급격히 증가하므로 주의해서 상향.
- `gpu_memory_utilization: 0.9`.

### 입력 / 출력

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `system_prompt` | text | 아니오 | 시스템 메시지 |
| `user_prompt` | text | 예 | 사용자 메시지 |

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 어시스턴트의 전체 응답 |

## 문제 해결

- **OOM / 로드 실패**: 거의 확실히 더 많은 GPU가 필요하거나, `max_model_len` 축소, 또는 FP8 양자화 체크포인트가 필요합니다.
- **다운로드가 멈춤**: 재개 가능한 전송을 사용하고 여유 디스크 공간을 확인하세요.
