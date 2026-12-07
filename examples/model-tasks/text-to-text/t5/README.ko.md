# FLAN-T5 Text-to-Text 예제

이 예제는 `google/flan-t5-base`를 `text-to-text` 모델 태스크로 실행하여 임의의 자연어 지시(instruction)에 응답합니다. FLAN-T5는 인스트럭션 튜닝된 T5 변형이므로 하나의 체크포인트로 요약, 번역, 질의응답, 그 외 짧은 텍스트 변환을 모두 처리할 수 있으며, 수행할 작업은 프롬프트 안에 문구로 지정합니다.

## 개요

- **아키텍처**: `t5` (encoder-decoder seq2seq)
- **모델**: [`google/flan-t5-base`](https://huggingface.co/google/flan-t5-base) (~2억 5천만 파라미터)
- **라이선스**: Apache-2.0
- **강점**: 작은 모델 크기로 범용 인스트럭션 수행; 완전 오프라인, CPU에서도 실행 가능
- **한계**: 본 설정에서는 입력 512 토큰 / 출력 256 토큰 제한; 채팅 모델 아님 (system prompt, 대화 히스토리 없음)

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- 체크포인트에 약 1GB 디스크, 4GB 이상 RAM
- 첫 실행 시 HuggingFace Hub에서 모델이 다운로드됨

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

워크플로우 호출:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -H "Content-Type: application/json" \
  -d '{"input": {"prompt": "Translate English to German: The weather is nice today."}}'
```

또는 http://localhost:8081 의 Gradio UI를 열어 프롬프트를 입력하세요.

### 프롬프트 예시

- `summarize: <단락>`
- `translate English to French: <문장>`
- `answer the question: What is the capital of Australia?`
- `classify the sentiment of this review: <리뷰 텍스트>`

## 워크플로우

| 파라미터 | 타입 | 필수 | 설명 |
|---------|------|------|------|
| `prompt` | text | 예 | FLAN-T5가 응답할 지시 + 내용 |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `response` | text | 모델이 생성한 답변 |

## 팁

- 이 예제는 결정적 디코딩(`do_sample: false`, beam 4)입니다. 더 다양한 출력이 필요하면 `params:` 아래에서 `do_sample: true`로 전환하고 `temperature` / `top_p`를 조정하세요.
- 더 긴 입력이 필요하면 `max_input_length`를 512(이 체크포인트의 T5 위치 임베딩 상한)까지 올리거나 `flan-t5-large` / `flan-t5-xl`로 변경하세요.
- FLAN-T5는 T5 구현을 공유하므로 `architecture` 필드는 `t5`로 두거나 `auto`로 두어도 동일하게 작동합니다.
- 번역 전용 파이프라인에는 자매 예제인 Marian 또는 mBART가 더 빠르고 가볍습니다.
