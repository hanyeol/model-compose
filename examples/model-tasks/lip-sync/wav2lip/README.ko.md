# Lip Sync Model Task 예제

이 예제는 model-compose의 내장 lip-sync 작업을 통해 Wav2Lip을 사용하여 얼굴 비디오의 입 움직임을 구동 오디오 클립에 다시 동기화하는 방법을 보여줍니다.

## 개요

이 워크플로우는 로컬 lip-sync 생성을 제공합니다:

1. **로컬 Wav2Lip 파이프라인**: 외부 API 없이 S3FD 얼굴 검출기와 Wav2Lip 생성기를 엔드투엔드로 실행
2. **비디오 기반 얼굴 보존**: 입 영역만 재생성되며, 나머지 프레임(아이덴티티, 표정, 머리 포즈, 배경)은 소스 비디오에서 그대로 유지
3. **자동 얼굴 검출 및 스무딩**: S3FD로 프레임별 얼굴을 검출하고, 선택적으로 인접 프레임 간 bounding box를 스무딩하여 프레임별 지터 제거
4. **자동 모델 관리**: 첫 실행 시 Wav2Lip 생성기 체크포인트를 다운로드. S3FD 검출기 가중치는 설치된 Wav2Lip 패키지 안에 배치되어 upstream의 `load_url` 폴백이 작동할 필요가 없음

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- CUDA 지원 GPU 강력 권장. Apple Silicon (MPS)도 동작하지만 느림. 순수 CPU 추론은 짧은 클립을 제외하면 실용적이지 않을 정도로 느림
- `torch`와 Wav2Lip 의존성 체인(`librosa`, `numba`, `opencv-python`, `soundfile`, ...)을 설치할 수 있는 Python 환경 — 첫 실행 시 자동 설치

### 로컬 Lip-Sync를 사용하는 이유

클라우드 lip-sync 서비스와 달리, Wav2Lip을 로컬에서 실행하면 다음을 제공합니다:

**로컬 처리의 장점:**
- **프라이버시**: 얼굴 비디오와 음성 녹음이 기기를 벗어나지 않음
- **비용**: 초당 또는 렌더링당 API 요금 없음. 동일 클립을 저렴하게 다시 구동 가능
- **오프라인**: 최초 체크포인트 다운로드 이후 인터넷 연결 없이 동작
- **파이프라인 친화적**: 다른 model-compose 작업과 깔끔하게 조합됨(upstream의 text-to-speech, downstream의 video-processor 등) — 엔드투엔드 음성 교체 파이프라인 구성 용이

**트레이드오프:**
- **하드웨어 요구사항**: 생성기 자체는 작지만(~200 MB VRAM) S3FD 얼굴 검출이 런타임의 대부분을 차지하며 GPU에서 큰 이득
- **실시간 아님**: 생성기가 전체 오디오와 비디오 쌍을 미리 소비함. 스트리밍 입력 미지원
- **라이선스**: Wav2Lip 가중치는 **비상업 연구 용도로만** 공개됨

### 환경 구성

1. 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/lip-sync/wav2lip
   ```

2. 별도 환경 구성은 필요 없습니다 — Wav2Lip 생성기 체크포인트(`Wav2Lip_GAN.pth`)는 첫 실행 시 Easy-Wav2Lip 릴리스 미러에서 다운로드되어 `~/.cache/mindor/models/wav2lip/` 아래에 캐시됩니다.

3. 이 예제는 Wav2Lip의 오래된 `librosa`/`numba` 핀이 컨트롤러 자체의 site-packages와 충돌하지 않도록 모델 워커를 전용 **virtualenv** (`.venv/wav2lip`)에서 실행합니다. venv는 첫 실행 시 생성되어 이후 재사용됩니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 기동 시 Wav2Lip 소스를 가져오고, Python 의존성을 설치하고, Wav2Lip 생성기 체크포인트를 다운로드하며, S3FD 검출기 가중치를 설치된 패키지에 배치합니다. 컨트롤러가 준비되기까지 수 분이 걸릴 수 있습니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — 새로운 오디오 트랙에 맞춰 비디오의 입을 다시 동기화
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # 더 빠른 프리뷰 (2배 다운스케일) + 스무딩 비활성화
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "resize_factor": 2, "face_smoothing": false}'

   # 클로즈업 샷에서 턱 움직임이 잘리지 않도록 얼굴 크롭을 더 넓게
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "face_crop_scale": 0.2}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `video`(얼굴이 분명히 보이는 클립이 가장 좋음)와 `audio` 클립(WAV/MP3) 업로드
   - 필요 시 `face_crop_scale`, `resize_factor`를 조정하거나 `face_smoothing` 토글
   - "Run Workflow" 버튼 클릭 — MP4를 반환받음

## 구성 참조

### 컴포넌트 필드

| 필드 | 설명 | 기본값 |
|------|------|--------|
| `task` | 반드시 `lip-sync`. | — |
| `driver` | 반드시 `custom`. | — |
| `family` | Lip-sync 모델 계열. `wav2lip`, `latentsync`, `musetalk` (현재 `wav2lip`만 구현됨). | — |
| `preset` | Wav2Lip 체크포인트 변형: `wav2lip`(정확도 중심) 또는 `wav2lip-gan`(얼굴이 더 선명). | `wav2lip-gan` |
| `model` | 체크포인트 파일. 설정하지 않으면 preset의 체크포인트를 `~/.cache/mindor/models/wav2lip/`로 자동 다운로드. | (preset에서) |

### 액션 필드

| 필드 | 설명 | 기본값 |
|------|------|--------|
| `video` | 입 영역을 다시 동기화할 소스 얼굴 비디오(또는 비디오 리스트/스트림). | — |
| `audio` | 입이 따라갈 음성이 담긴 구동 오디오 클립(또는 클립 리스트). | — |
| `params.face_bounding_box` | 얼굴 검출을 우회하는 고정 얼굴 bounding box `(left, top, right, bottom)` (픽셀). 설정하지 않으면 프레임별 검출. | (없음) |
| `params.face_crop_scale` | Columbia 스타일 얼굴 크롭 스케일. 각 변이 `max(w,h)/2`의 이 비율만큼 확장되며, 하단은 턱을 크롭 안으로 당기기 위해 두 배로 확장됨. | `0.1` |
| `params.frame_crop_box` | 입력 프레임에 적용되는 수동 크롭 사각형 `(left, top, right, bottom)`. 어느 한 변이 `null`이면 프레임 가장자리를 그대로 사용. | (없음) |
| `params.resize_factor` | 추론 전 입력 프레임에 적용되는 다운스케일 인자. 값이 클수록 품질과 속도를 교환. | `1` |
| `params.face_smoothing` | 프레임 간 얼굴 검출 결과의 시간 스무딩. 짧은 클립이나 빠른 머리 움직임에서는 비활성화. | `true` |
| `params.face_detection_batch_size` | S3FD 얼굴 검출 배치당 처리되는 프레임 수. | `16` |
| `params.generator_batch_size` | Wav2Lip 생성기 배치당 처리되는 샘플 수. | `128` |
| `params.static` | 첫 프레임을 전체 오디오에 대해 정지 이미지로 재사용(사진-입모양 모드). | `false` |
| `params.frame_rate` | 출력 비디오의 프레임 레이트. 설정하지 않으면 소스 비디오의 프레임 레이트를 사용. | (소스 fps) |
| `batch_size` | 두 입력이 모두 리스트 또는 스트림일 때 배치당 처리되는 `(video, audio)` 쌍의 수. | `1` |
| `seed` | 재현성을 위한 난수 시드. 설정하지 않으면 매 호출 새 샘플. | (없음) |

## 참고사항

- **첫 실행은 느림**: 컨트롤러가 Wav2Lip 소스를 가져오고, 의존성을 설치하고, 두 체크포인트(생성기 + S3FD 검출기)를 다운로드해야 합니다. 이후 실행은 캐시된 설치와 모델 파일을 재사용합니다.
- **얼굴 검출 실패**: S3FD가 어떤 프레임에서 얼굴을 찾지 못하면 워크플로우가 "Face not detected in one of the frames"를 발생시킵니다. 검출을 우회하려면 `face_bounding_box`를 제공하거나 얼굴이 더 선명하고 큰 비디오를 사용하세요.
- **무음 구간 출력**: 오디오가 조용한 곳에서도 멜 스펙트로그램이 주변 톤을 인코딩하므로 입이 약간 움직입니다. 완전히 닫힌 입이 필요하면 upstream에서 무음을 트리밍하세요.
- **오디오 길이**: 오디오가 비디오보다 길면 소스 프레임이 반복되어 타임라인을 채우고, 짧으면 비디오가 오디오에 맞춰 잘립니다. 정밀한 동기화가 중요하면 upstream에서 둘을 미리 정렬하세요.
- **다운스케일링이 도움**: CPU나 MPS에서 `resize_factor: 2`로 설정하면 토킹 헤드 샷에서 체감 품질 손실이 거의 없이 추론 시간이 대략 절반으로 줄어듭니다.
- **파이프라인 조합**: upstream의 `text-to-speech`와 조합(생성된 음성을 `audio`로 공급)하고 downstream에 `video-processor`를 두면 완전 로컬 음성 교체 또는 더빙 파이프라인이 됩니다.
