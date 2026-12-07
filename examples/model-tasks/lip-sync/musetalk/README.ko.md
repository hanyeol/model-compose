# Lip Sync Model Task 예제 (MuseTalk)

이 예제는 model-compose의 내장 lip-sync 작업을 통해 MuseTalk을 사용하여, 드라이빙 오디오 클립에 맞춰 얼굴 비디오의 입 움직임을 재동기화하는 방법을 보여줍니다.

## 개요

이 워크플로우는 다음과 같은 로컬 립싱크 생성을 제공합니다:

1. **로컬 MuseTalk 파이프라인**: 외부 API 없이 InsightFace + Whisper + VAE + UNet 스택을 엔드투엔드로 실행
2. **비디오 기반 얼굴 보존**: 입 영역만 재생성되며, 각 프레임의 나머지(아이덴티티, 표정, 머리 포즈, 배경)는 소스 비디오에서 그대로 사용
3. **두 가지 릴리스 변형**: `v15`는 더 부드러운 가장자리를 위해 parsing-mask 블렌딩 사용; `v1`은 입 영역 수동 튜닝을 위한 `bbox_shift` 노브 제공
4. **자동 모델 관리**: 첫 실행 시 `TMElyralab/MuseTalk`에서 MuseTalk 자체 UNet을 다운로드; 부수 스냅샷(VAE, whisper-tiny, DWPose, face-parse-bisent, torchvision ResNet18)은 설치된 패키지의 `models/` 디렉토리로 자동 수신

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- CUDA GPU 사용을 강력히 권장; Apple Silicon(MPS)도 동작하지만 더 느림; 순수 CPU 추론은 짧은 클립 외에는 비실용적으로 느림
- `torch`와 MuseTalk의 의존성 체인(`diffusers==0.30.2`, `transformers==4.39.2`, `librosa`, `opencv-python`, ...)을 설치할 수 있는 Python 환경 — 첫 실행 시 자동 설치됨

### 로컬 립싱크가 유용한 이유

클라우드 립싱크 서비스와 달리, MuseTalk을 로컬로 실행하면 다음을 제공합니다:

**로컬 처리의 이점:**
- **프라이버시**: 얼굴 비디오와 음성 녹음이 기기 밖으로 나가지 않음
- **비용**: 초당 또는 렌더당 API 요금 없음; 동일 클립을 저렴하게 재구동 가능
- **오프라인**: 초기 체크포인트 다운로드 이후 인터넷 연결 없이 동작
- **파이프라인 친화적**: 다른 model-compose 작업(상위의 text-to-speech, 하위의 video-processor 등)과 깔끔하게 조합되어 엔드투엔드 음성 교체 파이프라인 구축

**트레이드오프:**
- **하드웨어 요구사항**: v1.5는 256×256에서 약 8GB VRAM 필요; 얼굴 검출과 parsing이 추가 메모리 소비
- **실시간 아님**: 생성기는 전체 오디오 + 비디오 쌍을 사전에 소비; 스트리밍 입력은 지원하지 않음
- **라이선스**: MuseTalk 가중치는 연구 전용 라이선스로 배포됩니다 — 상업적 사용 전에 상위 조건을 확인하세요

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/lip-sync/musetalk
   ```

2. 별도 환경 구성은 필요하지 않습니다 — MuseTalk UNet은 Hugging Face에서 첫 실행 시 자동으로 다운로드되고 캐시됩니다. VAE(`stabilityai/sd-vae-ft-mse`), Whisper-tiny(`openai/whisper-tiny`), DWPose(`yzd-v/DWPose`), face-parse-bisent(`vivym/face-parsing-bisenet`) 스냅샷은 파이프라인이 처음 로드될 때 설치된 MuseTalk 패키지의 `models/` 디렉토리로 다운로드됩니다.

3. 이 예제는 모델 워커를 전용 **virtualenv**(`.venv/musetalk`)에서 실행하여, MuseTalk의 구버전 `diffusers`/`transformers` 고정 버전이 컨트롤러 자체의 site-packages와 충돌하지 않도록 합니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 컨트롤러가 MuseTalk 소스를 가져오고 Python 의존성을 설치하며 여러 체크포인트(UNet, VAE, Whisper, DWPose, face-parse-bisent)를 다운로드합니다. 컨트롤러가 ready를 보고하기까지 수 분과 수 GB의 다운로드가 소요됩니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — 비디오의 입을 새 오디오 트랙에 재동기화
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # `neck` parsing mask로 블렌딩 영역을 넓게 (v15)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "parsing_mode": "neck", "face_crop_scale": 0.15}'

   # float16으로 더 빠른 프리뷰
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "use_float16": true, "generator_batch_size": 16}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `video`(얼굴이 뚜렷이 보이는 클립이 가장 좋음)와 `audio` 클립(WAV/MP3) 업로드
   - 필요 시 `parsing_mode`, `face_crop_scale`, `bbox_shift`, `generator_batch_size` 조정, 또는 `use_float16` 토글
   - "Run Workflow" 버튼을 눌러 MP4 수신

## 구성 참조

### 컴포넌트 필드

| 필드 | 설명 | 기본값 |
|----------|----------------------------------------------------------------------------------------------------------|------------------|
| `task`   | `lip-sync`여야 합니다. | — |
| `driver` | `custom`이어야 합니다. | — |
| `family` | 립싱크 모델 패밀리. `wav2lip`, `latentsync`, 또는 `musetalk`. | — |
| `preset` | MuseTalk 릴리스: `v1` (bbox_shift 튜닝) 또는 `v15` (parsing 기반 블렌딩). | `v15` |
| `model`  | UNet 스냅샷. 비워 두면 `TMElyralab/MuseTalk`에서 preset의 서브디렉토리를 자동으로 가져옵니다. | (from preset) |

### 액션 필드

| 필드 | 설명 | 기본값 |
|--------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|-------------------|
| `video`                              | 입 영역이 재동기화될 소스 얼굴 비디오(또는 비디오의 list/stream). | — |
| `audio`                              | 입이 따라갈 음성이 담긴 드라이빙 오디오 클립(또는 클립 list). | — |
| `params.parsing_mode`                | 블렌딩에 사용되는 얼굴 parsing 영역 (v15 전용): `jaw` (타이트), `neck` (가장 넓음), `raw` (기본 얼굴 영역). | `jaw` |
| `params.face_crop_scale`             | Columbia 스타일 얼굴 크롭 스케일; 하단이 `2 * max(w,h)/2 * scale`만큼 확장되어 턱을 크롭에 포함 (v15 전용). | `0.08` |
| `params.left_cheek_width` / `right_cheek_width` | parsing mask가 사용하는 볼 너비 (v15 전용). | `90` |
| `params.bbox_shift`                  | 검출된 얼굴 bounding box에 적용되는 수직 이동(픽셀) (v1 전용). | `0` |
| `params.audio_padding_length_left` / `right` | 모든 윈도우의 양쪽에 패딩되는 오디오 feature 프레임 수. | `2` |
| `params.generator_batch_size`        | MuseTalk 생성기 배치당 처리하는 샘플 수. | `8` |
| `params.use_float16`                 | 메모리와 지연 이득을 위해 파이프라인을 float16으로 실행. | `false` |
| `params.frame_rate`                  | 출력 비디오 프레임 레이트. 비워 두면 소스 비디오의 프레임 레이트로 기본 설정. | (source fps) |
| `batch_size`                         | 두 입력이 모두 list 또는 stream일 때 배치당 처리할 `(video, audio)` 쌍 수. | `1` |
| `seed`                               | 재현성을 위한 랜덤 시드. 비워 두면 호출마다 새로운 샘플 생성. | (none) |

## 참고사항

- **첫 실행은 느림**: 컨트롤러가 MuseTalk 소스를 가져오고 의존성을 설치하며 여러 체크포인트를 다운로드해야 합니다. 이후 실행은 캐시된 설치와 모델 파일을 재사용합니다.
- **얼굴 검출 실패**: MuseTalk이 한 프레임에서 얼굴을 찾지 못하면 해당 프레임은 건너뛰며, 어떤 얼굴도 전혀 검출되지 않으면 워크플로우가 에러를 냅니다. 더 선명하고 크고 정면에 가까운 비디오를 사용하세요.
- **오디오 길이**: 오디오가 비디오보다 길면, 소스 프레임이 핑퐁(앞으로, 거꾸로, 앞으로, ...)으로 재생되어 타임라인을 채웁니다; 더 짧으면 비디오가 맞춰서 잘립니다. 정확한 동기화가 중요하다면 상위에서 두 입력을 미리 정렬하세요.
- **Parsing mode**: v15에서 `jaw`는 가장 타이트한 블렌드를 만들어내며(움직이는 단일 얼굴에 가장 좋음), `neck`은 마스크를 넓혀 목을 포함합니다(정적인 목선에 대해 턱이 움직일 때 더 좋음); `raw`는 볼 침식 리파인먼트를 완전히 건너뜁니다.
- **v1 vs v15**: v15가 더 새롭고 품질이 높은 기본값입니다. v15가 제대로 처리하지 못하는 특정 영상에 대해 `bbox_shift`가 필요할 때만 v1을 사용하세요.
- **파이프라인 조합**: 상위에서 `text-to-speech`와 조합하고(생성된 음성을 `audio`로 공급), 하위에서 `video-processor`와 조합하면 완전한 로컬 음성 교체 또는 더빙 파이프라인이 됩니다.
