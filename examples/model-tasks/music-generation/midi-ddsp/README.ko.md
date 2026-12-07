# MIDI-DDSP 합성 예제

이 예제는 Google Magenta의 MIDI-DDSP를 사용해 모노포닉 MIDI 파일을 표현력 있는 악기 오디오로 렌더링하며, model-compose의 `music-generation` 태스크(`midi-ddsp` 계열)에서 실행됩니다. MIDI-DDSP는 두 단계 모델입니다. 먼저 expression generator가 음표별 연주 제어 신호(비브라토, 밝기, 어택 노이즈, 볼륨 등)를 만들고, DDSP 합성기가 선택된 오케스트라 악기 음색의 파형을 생성합니다.

## 개요

- **계열**: `midi-ddsp` (custom 드라이버)
- **업스트림**: [magenta/midi-ddsp](https://github.com/magenta/midi-ddsp)
- **악기**: URMP에서 학습된 13개 음색 — violin, viola, cello, double-bass, flute, oboe, clarinet, saxophone, bassoon, trumpet, horn, trombone, tuba
- **출력**: 16 kHz mono WAV
- **입력 제한**: **모노포닉** MIDI만 지원; 폴리포닉 파트는 오류
- **라이선스**: Apache-2.0

## 모델 준비 (수동)

이 저장소의 대부분 예제와 달리 MIDI-DDSP는 가중치를 자동 다운로드할 수 없습니다. 업스트림 체크포인트는 HuggingFace Hub가 아닌 `midi-ddsp` 패키지 내부에 들어있기 때문에, 먼저 로컬에서 꺼내야 합니다:

```bash
pip install midi-ddsp
midi_ddsp_download_model_weights
```

다운로더가 결과 디렉토리 경로를 출력합니다. 해당 디렉토리를 `model-compose.yml` 옆의 `./models`로 복사하거나 심볼릭 링크하세요. 레이아웃은 다음과 같아야 합니다:

```
models/
├── synthesis_generator/
│   ├── 50000.index
│   └── 50000.data-00000-of-00001
├── expression_generator/
│   ├── 5000.index
│   └── 5000.data-00000-of-00001
└── train.log
```

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- `tensorflow>=2.7,<=2.11`이 호환되는 Python 환경 (업스트림 상한이 TF 2.11 — 이후 버전은 미지원)
- `midi-ddsp`, `pretty_midi`, `protobuf<=3.20`은 첫 실행 시 자동 설치
- 체크포인트 디렉토리에 약 500 MB 디스크; 짧은 곡은 CPU로도 충분

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

기본 바이올린 음색으로 MIDI 파일 렌더링:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "midi=@/path/to/melody.mid" \
  -F 'input={"midi": "@midi", "instrument": "violin"}' \
  --output rendered.wav
```

또는 http://localhost:8081 의 Gradio UI를 열어 MIDI 파일을 업로드하고 악기를 선택한 뒤 오디오를 다운로드하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `midi` | file (.mid) | 예 | - | 모노포닉 MIDI 입력 |
| `instrument` | text | 아니오 | `violin` | 13개 URMP 음색 중 하나 |
| `pitch_offset` | number | 아니오 | `0` | 합성 전 적용되는 반음 단위 조옮김 |
| `speed_rate` | number | 아니오 | `1.0` | 음표 타이밍에 적용되는 재생 속도 배율 |

출력: audio/wav (16 kHz mono).

## 팁

- MIDI-DDSP는 화음을 합성하지 못합니다. 한 트랙 안에 겹치는 음표가 있다면 미리 모노포닉 라인별 트랙으로 분리하세요.
- API에서 악기명에는 하이픈을 씁니다 (`double-bass`). 드라이버가 모델이 기대하는 두 단어 형태로 변환합니다.
- 표현 제어(vibrato_extent, brightness, attack_noise, volume, volume_fluctuation)는 요청 단위로 고정할 수 있습니다. `model-compose.yml`의 해당 키를 주석 해제하면 expression generator의 노트별 값을 전역 상수로 덮어씁니다.
- TensorFlow 상한이 `<=2.11`로 엄격합니다. 업스트림 학습 API가 더 최신 TF에서는 깨지므로, 다른 TF 프로젝트와 섞지 말고 드라이버가 자체 환경을 관리하도록 두세요.
