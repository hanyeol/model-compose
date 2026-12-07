# 제로샷 텍스트 분류 예제 (DeBERTa-v3)

이 예제는 MoritzLaurer의 DeBERTa-v3-base 제로샷 v2.0 체크포인트를 사용해 호출자가 지정한 레이블로 텍스트를 분류합니다. 이 모델은 자연어 추론(NLI) 데이터로 학습되었기 때문에, 추가 파인튜닝 없이 하나의 체크포인트를 임의의 레이블 집합에 그대로 적용할 수 있습니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- DeBERTa-v3 base 실행에 충분한 시스템 자원 (권장: 4GB 이상 RAM)
- 최초 모델 다운로드를 위한 인터넷 연결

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
     -d '{"input": {"text": "음식은 식었고 직원은 무례했습니다."}}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 분류할 텍스트 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "음식은 식었고 직원은 무례했습니다."}'
   ```

## 컴포넌트 설명

- **모델**: [MoritzLaurer/deberta-v3-base-zeroshot-v2.0](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v2.0)
- **기반 아키텍처**: DeBERTa-v3 base (~184M 파라미터)
- **접근 방식**: NLI 기반 제로샷 — 각 레이블을 가설로 두고 입력 문장(전제)에 대해 점수화
- **레이블**: `model-compose.yml`의 `labels`에서 설정 — 이 목록을 바꾸면 분류기를 재지정할 수 있습니다
- **라이선스**: MIT (모델), Apache-2.0 (학습 데이터 조합)

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `predicted` | object | `{ "label": "...", "score": 0.0-1.0, "scores": [...] }` 형태로 각 레이블의 점수가 포함됩니다 |

## 레이블 커스터마이징

가중치는 그대로 두고 `model-compose.yml`의 `labels`만 교체하면 분류기를 재지정할 수 있습니다:

```yaml
component:
  labels: [ billing, shipping, returns, technical-support, other ]
```

제로샷 방식은 임의의 영어 레이블명을 받습니다. 결과가 가장 안정적이려면 레이블을 짧고 의미적으로 뚜렷하게 유지하세요.

## 팁

- **가설 템플릿**: v2.0 체크포인트는 내부적으로 `"This example is {label}."`을 사용합니다. 그 템플릿에 자연스럽게 들어가도록 레이블을 작성하세요.
- **멀티 레이블 시나리오**: `return_probabilities: true`와 함께 각 점수에 임계값(예: 0.5)을 적용하면 입력 하나에 여러 레이블이 동시에 매칭되는 경우를 감지할 수 있습니다.
- **언어**: 기본 모델은 영어 중심입니다. 다국어 제로샷이 필요하면 `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`로 교체하세요.

## 문제 해결

- **점수가 거의 균일함**: 레이블이 의미적으로 너무 비슷하거나 지나치게 추상적일 수 있습니다. 더 구체적이고 사용자 지향적인 레이블을 사용해 보세요.
- **메모리 부족**: 더 작은 NLI 백본(예: `MoritzLaurer/deberta-v3-xsmall-zeroshot-v1.1-all-33`)으로 전환하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~750MB)와 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
