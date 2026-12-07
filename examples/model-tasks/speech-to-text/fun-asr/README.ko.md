# Fun-ASR 음성 인식 예제

이 예제는 알리바바 통의연구소(Tongyi Lab)의 [FunAudioLLM](https://github.com/FunAudioLLM) Fun-ASR 스택으로 음성을 전사하며, model-compose의 `speech-to-text` 태스크(`fun-asr` 계열)에서 실행됩니다. Fun-ASR은 다국어 ASR 모델과 함께 VAD(`fsmn-vad`) 및 문장 부호(`ct-punc`) 보조 모델을 번들로 제공하여, 활성화 시 문장 단위 타임스탬프까지 반환할 수 있습니다.

## 개요

- **계열**: `fun-asr` (custom 드라이버)
- **기본 모델**: `FunAudioLLM/Fun-ASR-MLT-Nano-2512` (다국어 "Nano"; 중국어, 영어 외 30개 이상 언어 지원)
- **보조 모델**: `fsmn-vad` (음성 활동 감지), `ct-punc` (문장 부호 + 문장 분할)
- **라이선스**: Apache-2.0 (체크포인트는 HuggingFace FunAudioLLM 조직에서 호스팅)

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- `funasr>=1.3.26`, `torch`, `torchaudio`, `numpy`, `soxr`는 첫 실행 시 자동 설치
- 장시간 오디오는 GPU 권장; 짧은 클립은 CPU로도 충분
- 첫 실행 시 Fun-ASR 체크포인트 외에 VAD/문장 부호 서브 모델도 HuggingFace Hub에서 다운로드

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

오디오 파일 전사 (언어 자동 감지):

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio"}'
```

ISO 언어 코드와 문장 단위 타임스탬프 활성화:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/speech.wav" \
  -F 'input={"audio": "@audio", "language": "en", "return_timestamps": true}'
```

또는 http://localhost:8081 의 Gradio UI에서 오디오를 업로드하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `audio` | audio (파일) | 예 | - | 전사할 오디오 |
| `language` | text | 아니오 | auto | ISO 언어 코드 (`en`, `ko`, `ja`, `zh`, ...); 드라이버가 Fun-ASR 내부의 중국어 언어명으로 매핑 |
| `return_timestamps` | boolean | 아니오 | `false` | 단일 텍스트 대신 문장별 타임스탬프를 반환 |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `transcription` | text | 전사 텍스트, 또는 `return_timestamps=true`일 때 문장 세그먼트 리스트 |

## 팁

- 워크플로우에 전달하는 언어 코드는 ISO-639-1 (`en`, `ko`, `ja`, `zh`, `vi`, `th` 등) 입니다. 드라이버가 Fun-ASR 내부에서 기대하는 중국어 언어명으로 변환합니다 (예: `en` -> `英文`). 언어를 추가하려면 Fun-ASR 드라이버 소스의 매핑 표를 확장하세요.
- 문장 단위 타임스탬프는 문장 부호 모델이 활성화되어 있을 때만 채워집니다 (`model-compose.yml`의 `punctuation: true`). 비활성화 시에는 전체 발화를 덮는 단일 세그먼트만 반환됩니다.
- 역정규화(`inverse_text_normalization: true`)는 구어 숫자/날짜를 문자 표기로 변환합니다 (예: "twenty five" -> "25"). 원문 발화 그대로를 원하면 비활성화하세요.
- `span` (디코딩 시간 범위 제한)은 이 드라이버에서 **지원하지 않습니다**. 필요 시 사전에 오디오를 자르거나 트랜스코딩하세요.
- 토큰 단위 스트리밍/실시간 출력이 필요하면 자매 예제 `faster-whisper` 또는 `crisper-whisper`를 사용하세요. Fun-ASR은 발화 단위로 완성된 전사를 한 번에 반환합니다.
