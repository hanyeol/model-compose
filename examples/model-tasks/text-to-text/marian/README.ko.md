# Marian 번역 예제

이 예제는 Helsinki-NLP MarianMT 체크포인트 `Helsinki-NLP/opus-mt-en-fr`로 영어 텍스트를 프랑스어로 번역하며, model-compose의 `text-to-text` 태스크 위에서 실행됩니다. Marian 체크포인트는 언어 쌍당 하나씩 존재하는 엄격한 단방향 번역기이지만, 각 체크포인트가 약 300 MB로 매우 작고 CPU에서도 빠르게 동작하여 오프라인 번역 파이프라인에 적합합니다.

## 개요

- **아키텍처**: `marian` (Marian seq2seq transformer)
- **모델**: [`Helsinki-NLP/opus-mt-en-fr`](https://huggingface.co/Helsinki-NLP/opus-mt-en-fr)
- **방향**: 영어 -> 프랑스어 (체크포인트에 고정)
- **라이선스**: Apache-2.0 (OPUS 데이터로 학습된 체크포인트)
- **강점**: 작고 빠르며 CPU 친화적; `Helsinki-NLP/opus-mt-*` 네임스페이스 아래 수백 개 언어 쌍 제공

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- 체크포인트에 약 400 MB 디스크, 2 GB 이상 RAM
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
  -d '{"input": {"text": "The weather is nice today."}}'
```

또는 http://localhost:8081 의 Gradio UI를 열고 영어 텍스트를 입력하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `text` | text | 예 | 번역할 영어 문장 또는 단락 |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `translated` | text | 프랑스어 번역 결과 |

## 팁

- Marian은 언어 쌍별로 전용 모델이므로, 다른 방향을 번역하려면 `model:`을 `Helsinki-NLP/opus-mt-<src>-<tgt>` 중 다른 레포로 교체하세요 (예: `opus-mt-en-de`, `opus-mt-ko-en`, `opus-mt-fr-en`). `architecture: marian` 라인은 그대로 유지합니다.
- Marian은 약 512 토큰까지의 단락은 잘 처리합니다. 그보다 긴 문서는 문장 단위로 쪼개 호출한 뒤 결과를 이어 붙이세요.
- 빔 서치(`num_beams: 4`)는 그리디 디코딩보다 자연스러운 결과를 주지만 지연이 약간 증가합니다. 최대 처리량이 목표라면 `num_beams: 1`로 변경하세요.
- 단일 체크포인트로 50개 언어를 양방향 번역하고 싶다면 자매 예제인 mBART를 참고하세요.
