# 텍스트 생성 예제 (Qwen3-0.6B)

이 예제는 Alibaba의 Qwen3-0.6B를 사용해 로컬에서 텍스트를 생성합니다. Qwen3 계열의 소형 밀집 인과 언어 모델로, 온디바이스 생성, 프롬프트 완성, 경량 지시 수행에 적합합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 0.6B 모델 실행에 충분한 자원 (권장: 4GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~1.2GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "Once upon a time in a distant galaxy"}}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 프롬프트 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"prompt": "Once upon a time in a distant galaxy"}'
   ```

## 컴포넌트 설명

- **모델**: [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B)
- **패밀리**: Qwen3 (디코더 전용 밀집 트랜스포머)
- **파라미터**: ~0.6B
- **컨텍스트 길이**: 최대 32,768 토큰
- **언어**: 다국어 지원 (영어, 중국어 등)
- **활용**: 프롬프트 완성, 초안 작성, 온디바이스 어시스턴트, 경량 지시 수행
- **라이선스**: Apache-2.0

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 입력 프롬프트를 포함한 완성된 텍스트 |

## 팁

- **왜 0.6B인가**: Qwen3-0.6B는 Qwen3 밀집 변형 중 가장 작으며 CPU나 소형 GPU로 실행 가능합니다. 더 강한 추론이 필요하면 `Qwen/Qwen3-1.7B`, `Qwen/Qwen3-4B`, `Qwen/Qwen3-8B`로 확장하세요.
- **샘플링 vs 그리디**: 더 창의적인 출력을 원하면 `params.do_sample: true`와 함께 `temperature` / `top_p`를 설정하세요. 기본값은 그리디 디코딩으로 재현성과 속도가 뛰어납니다.
- **컨텍스트 창**: Qwen3-0.6B는 최대 32k 토큰을 허용합니다. 긴 프롬프트는 메모리와 지연 시간을 선형으로 늘리므로 가능하면 잘라서 사용하세요.
- **대체 모델**:
  - `Qwen/Qwen3-1.7B` — 더 유능하면서도 CPU 실행 가능
  - `Qwen/Qwen3-4B` — 품질 / 비용 균형
  - `Qwen/Qwen3-8B` — 최상의 범용 Qwen3 밀집 모델

## 문제 해결

- **반복적 출력**: 샘플링 활성화(`do_sample: true`) 또는 가벼운 `repetition_penalty`(예: 1.1) 추가.
- **메모리 부족**: `max_output_length`를 줄이거나 CPU로 전환하세요. 0.6B 모델은 4GB RAM에 쉽게 들어갑니다.
- **첫 요청이 느림**: 최초 가중치 다운로드(~1.2GB)와 로드에 1분 미만. 이후 실행은 캐시를 재사용합니다.
