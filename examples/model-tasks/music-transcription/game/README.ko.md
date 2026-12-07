# GAME 보컬 전사 예제

이 예제는 [openvpi GAME](https://github.com/openvpi/GAME) 모델을 사용해 노래 보컬을 음표 이벤트와 MIDI 파일로 변환하며, model-compose의 `music-transcription` 태스크(`game` 계열)에서 실행됩니다. GAME은 언어 인지가 가능한 범용 모노포닉 보컬 전사 모델로, 영어, 일본어, 중국어 등 여러 언어에서 안정적으로 동작합니다.

## 개요

- **계열**: `game` (custom 드라이버, ONNX Runtime 백엔드)
- **업스트림**: openvpi/GAME v1.0.3 릴리스 번들
- **번들**: `small`, `medium` (기본값), `large`
- **입력**: 보컬 녹음 (ffmpeg이 읽을 수 있는 포맷); 내부적으로 모델 네이티브 샘플레이트로 리샘플
- **출력**: MIDI 파일 + 음표 이벤트 + 길이 메타데이터
- **라이선스**: MIT

## 모델 준비 (자동)

`model:`을 `small`, `medium`, `large` 중 하나로 설정하세요. 첫 실행 시 드라이버가 openvpi GitHub 릴리스에서 `GAME-1.0.3-<size>-onnx.zip`을 받아 5개의 ONNX 모듈과 `config.json`을 추출해 model-compose의 모델 캐시에 저장합니다. 수동 다운로드는 필요 없습니다.

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- `onnxruntime` (가능 시 GPU/CUDA/CoreML extras 포함)은 첫 실행 시 자동 설치
- `numpy`, `soxr`, `pretty_midi`도 첫 실행 시 자동 설치
- 긴 녹음에서는 GPU가 유리하지만 짧은 클립은 CPU로도 충분

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

노래 클립 전사:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/vocal.wav" \
  -F 'input={"audio": "@audio", "language": "en"}' \
  --output response.json
```

또는 http://localhost:8081 의 Gradio UI에서 오디오를 업로드하고 결과 MIDI / notes / duration을 확인하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `audio` | audio (파일) | 예 | - | 전사할 보컬 녹음 |
| `language` | text | 아니오 | - | 타겟 언어 코드 (예: `en`, `ja`, `zh`); 미지정 시 모델의 범용 설정 사용 |
| `return_midi` | boolean | 아니오 | `true` | 응답에 렌더링된 MIDI 포함 |
| `return_notes` | boolean | 아니오 | `true` | 음표별 이벤트 포함 |
| `return_metadata` | boolean | 아니오 | `true` | 길이 메타데이터 포함 |

출력 필드:

| 필드 | 타입 | 설명 |
|------|------|------|
| `midi` | file (audio/midi) | 전사된 MIDI (tempo는 120 BPM 고정, 초↔틱 왕복 정합성 유지) |
| `notes` | json | `{start_time, end_time, pitch, velocity}` 리스트 |
| `duration` | number | 입력 오디오 길이(초) |

## 팁

- GAME은 **모노포닉**입니다. 분리된 보컬 트랙을 입력하세요. 반주가 섞인 노래라면 먼저 음원 분리를 실행(`music-source-separation` 예제 참고)해 보컬 스템을 추출한 뒤 전사하세요.
- GAME은 velocity를 예측하지 않습니다. 드라이버가 상수 플레이스홀더를 주입해 downstream MIDI 작성 측에서 velocity가 0이 되지 않도록 합니다.
- 번들 크기는 속도와 전사 품질의 트레이드오프입니다. `small`이 가장 빠르고 `large`가 가장 정확합니다. 먼저 `medium`을 시도하세요.
- 각 번들의 `language` 목록은 해당 번들의 `config.json`에 들어 있습니다. 지원되지 않는 코드를 넘기면 사용 가능한 코드 목록과 함께 명확한 오류가 발생합니다.
- `d3pm_steps`는 `loop=true`로 내보낸 번들에만 영향을 미치며, 그 외 번들에서는 무시됩니다.
