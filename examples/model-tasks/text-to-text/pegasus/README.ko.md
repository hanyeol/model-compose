# PEGASUS 요약 예제

이 예제는 `google/pegasus-xsum`을 사용해 뉴스 스타일의 기사를 한 문장짜리 추상 요약으로 변환하며, model-compose의 `text-to-text` 태스크 위에서 실행됩니다. PEGASUS는 gap-sentences 사전학습 목적이 추상 요약과 밀접하게 맞물려 있으며, XSum 파인튜닝은 모델을 매우 짧고 극단적인 요약 방향으로 유도합니다.

## 개요

- **아키텍처**: `pegasus` (seq2seq transformer)
- **모델**: [`google/pegasus-xsum`](https://huggingface.co/google/pegasus-xsum) (약 5억 6천만 파라미터)
- **라이선스**: Apache-2.0
- **강점**: 간결한 한 문장 요약; 뉴스 기사 입력에 특화
- **한계**: 입력 512 토큰 (더 긴 기사는 잘림); 인스트럭션 튜닝이 안 되어 요약 외 작업(번역, Q&A)은 불가

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- 체크포인트에 약 2 GB 디스크, 8 GB 이상 RAM 권장
- 첫 실행 시 HuggingFace Hub에서 모델 다운로드

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

워크플로우 호출:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "<여기에 뉴스 기사 본문>"}}'
```

또는 http://localhost:8081 의 Gradio UI를 열고 기사 본문을 붙여넣으세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `text` | text | 예 | 요약할 기사 또는 지문 (최대 512 토큰) |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `summary` | text | 한 문장 추상 요약 |

## 팁

- PEGASUS-XSum은 BBC XSum 데이터셋 특유의 극단 요약 스타일에 맞춰져 있으므로 보통 한 문장만 반환됩니다. 다문장 요약이 필요하면 `google/pegasus-cnn_dailymail`이나 BART 예제(`facebook/bart-large-cnn`)로 전환하세요.
- 이 설정에서는 입력이 512 토큰으로 제한됩니다. 더 긴 문서는 논리 단위로 쪼개 각각 요약하거나 계층적 요약을 적용하세요.
- `num_beams: 8`과 `length_penalty: 0.8` 조합은 PEGASUS 저자들이 XSum에 공개한 레시피로, 짧고 품질 좋은 출력에 유리합니다.
- `architecture: pegasus` 라인은 PEGASUS 전용 토크나이저와 디코딩 디폴트를 활성화합니다. 다른 `google/pegasus-*` 체크포인트로 바꿔도 그대로 유지하세요.
