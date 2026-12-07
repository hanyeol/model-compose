# mBART-50 다대다 번역 예제

이 예제는 하나의 체크포인트 `facebook/mbart-large-50-many-to-many-mmt`로 50개 지원 언어 사이의 임의 방향 번역을 수행하며, model-compose의 `text-to-text` 태스크 위에서 실행됩니다. Marian(언어 쌍당 체크포인트 1개)과 달리 mBART-50은 추론 시 생성 첫 토큰을 강제(forcing)하여 타겟 언어를 선택합니다.

## 개요

- **아키텍처**: `mbart` (multilingual seq2seq transformer)
- **모델**: [`facebook/mbart-large-50-many-to-many-mmt`](https://huggingface.co/facebook/mbart-large-50-many-to-many-mmt) (약 6억 1천만 파라미터)
- **언어**: 50개, 임의 방향 (`en_XX`, `ko_KR`, `fr_XX`, `zh_CN`, `ja_XX`, `de_DE`, `es_XX`, `ru_RU`, `ar_AR`, ...)
- **라이선스**: MIT
- **강점**: 하나의 모델로 많은 방향을 커버 — 요청마다 타겟 언어가 바뀌는 경우에 특히 유용

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- 체크포인트에 약 2.5 GB 디스크, 8 GB 이상 RAM 권장 (처리량을 위해 GPU 강력 권장)
- 첫 실행 시 HuggingFace Hub에서 모델 다운로드

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

워크플로우 호출 (영어 -> 프랑스어, 이어서 영어 -> 한국어):

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "fr_XX"}}'

curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"text": "The weather is nice today.", "target_lang": "ko_KR"}}'
```

또는 http://localhost:8081 의 Gradio UI에서 텍스트와 타겟 언어 코드를 입력하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `text` | text | 예 | - | 번역할 텍스트 |
| `target_lang` | text | 아니오 | `fr_XX` | 타겟 언어의 mBART-50 코드 (예: `ko_KR`, `zh_CN`, `ja_XX`) |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `translated` | text | 요청한 타겟 언어로 번역된 텍스트 |

## 팁

- mBART-50은 ISO-639-1이 아닌 `<lang>_<REGION>` 코드를 사용합니다: `en_XX`, `fr_XX`, `de_DE`, `ko_KR`, `zh_CN`, `ja_XX` 등. 전체 50개 언어 목록은 모델 카드를 참고하세요.
- 이 설정에서는 토크나이저가 소스 언어를 자동 감지하며 대부분의 입력에서 잘 동작합니다. 엄격히 제어해야 한다면 커스텀 설정에서 토크나이저의 `src_lang`을 직접 지정할 수 있습니다.
- 자원이 풍부한 언어 쌍에서는 품질이 매우 좋지만, 저자원 언어에서는 품질이 떨어질 수 있으니 필요 시 Marian 전용 쌍 모델과 비교해 보세요.
- 지연이 품질보다 중요하다면 `num_beams`를 `1`로 내려 추론 속도를 높이세요.
