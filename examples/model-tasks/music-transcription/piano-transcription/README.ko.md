# Piano Transcription 예제

이 예제는 ByteDance의 "High-resolution Piano Transcription" 모델(ICASSP 2021)을 사용해 피아노 녹음을 음표 이벤트와 MIDI 파일로 변환하며, model-compose의 `music-transcription` 태스크(`piano-transcription` 계열)에서 실행됩니다. 모델은 솔로 피아노 오디오에 특화되어 있으며, 음표 onset/offset 감지와 서스테인 페달 인식까지 포함합니다.

## 개요

- **계열**: `piano-transcription` (custom 드라이버)
- **모델**: ByteDance high-resolution piano transcription (`note_F1=0.9677_pedal_F1=0.9186.pth`)
- **업스트림**: PyPI의 [`piano_transcription_inference`](https://github.com/bytedance/piano_transcription)
- **입력**: 피아노 오디오 (ffmpeg이 읽을 수 있는 포맷); 내부적으로 16 kHz 모노로 리샘플
- **출력**: MIDI 파일 + 음표 이벤트 + 길이 메타데이터
- **라이선스**: Apache-2.0

## 모델 준비 (자동)

`piano_transcription_inference` 패키지는 기본적으로 `wget`을 호출해 체크포인트를 받으므로 `wget`이 없는 플랫폼(macOS 기본값)이나 Zenodo가 User-Agent를 거부하는 경우 실패합니다. 드라이버가 이를 우회합니다. 첫 실행 시 `note_F1=0.9677_pedal_F1=0.9186.pth`를 Zenodo에서 직접 받아 model-compose의 모델 캐시에 저장합니다. 수동 다운로드는 필요 없습니다.

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- GPU 강력 권장 (CUDA 또는 Apple Silicon MPS); CPU도 가능하지만 한 곡 처리에 10~30배 느립니다
- 4 GB 이상 RAM / VRAM 여유
- `piano_transcription_inference`, `torch`, `audioread`, `numpy`, `soxr`는 첫 실행 시 자동 설치

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

피아노 녹음 전사:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "audio=@/path/to/piano.wav" \
  -F 'input={"audio": "@audio"}' \
  --output transcription-response.json
```

또는 http://localhost:8081 의 Gradio UI에서 오디오를 업로드하고 결과 MIDI / notes / duration을 확인하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `audio` | audio (파일) | 예 | - | 전사할 피아노 녹음 |
| `return_midi` | boolean | 아니오 | `true` | 응답에 렌더링된 MIDI 포함 |
| `return_notes` | boolean | 아니오 | `true` | 음표별 이벤트 (onset, offset, pitch, velocity) 포함 |
| `return_metadata` | boolean | 아니오 | `true` | 처리 메타데이터 (duration) 포함 |

출력 필드:

| 필드 | 타입 | 설명 |
|------|------|------|
| `midi` | file (audio/midi) | 전사된 MIDI; 서스테인 페달 이벤트 포함 |
| `notes` | json | `{start_time, end_time, pitch, velocity}` 리스트 (velocity는 0.0~1.0으로 정규화) |
| `duration` | number | 입력 오디오 길이(초) |

## 팁

- 이 모델은 **솔로 피아노 전용**입니다. 다른 악기나 보컬/드럼이 섞인 믹스에서는 F1이 급락하므로, 범용 폴리포닉 전사에는 자매 예제 `game` 이나 `basic-pitch`를 사용하세요.
- 임계값(`onset_threshold`, `offset_threshold`, `frame_threshold`, `pedal_offset_threshold`)은 논문 공개 값이 기본입니다. 작은 음까지 잡고 싶으면 `onset_threshold`를 낮추고, 페달 공명으로 인한 오탐을 줄이려면 올리세요.
- 반환되는 MIDI에는 이미 서스테인 페달 이벤트가 인코딩되어 있어, 소프트 신스로 다시 렌더링해도 원본 페달링이 유지됩니다.
- `notes` 출력의 velocity는 0.0~1.0 스케일(원시 MIDI 값을 128로 나눈 값)입니다. 직접 MIDI를 쓸 때는 127을 곱해 변환하세요.
