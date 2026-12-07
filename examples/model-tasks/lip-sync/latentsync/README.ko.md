# Lip Sync Model Task 예제 (LatentSync)

이 예제는 model-compose의 내장 lip-sync 작업을 통해 LatentSync를 사용하여, 드라이빙 오디오 클립에 맞춰 얼굴 비디오의 입 움직임을 재동기화하는 방법을 보여줍니다.

## 개요

이 워크플로우는 다음과 같은 로컬 립싱크 생성을 제공합니다:

1. **로컬 LatentSync 파이프라인**: 외부 API 없이 InsightFace + Whisper + Stable Diffusion VAE + UNet3D 스택을 엔드투엔드로 실행
2. **비디오 기반 얼굴 보존**: 입 영역만 재생성되며, 각 프레임의 나머지(아이덴티티, 표정, 머리 포즈, 배경)는 소스 비디오에서 그대로 사용
3. **두 가지 릴리스 변형**: `1.6`은 가장 선명한 결과를 위해 512×512로 렌더링, `1.5`는 더 가벼운 하드웨어에서 빠른 추론을 위해 256×256으로 렌더링
4. **디퓨전 기반 샘플링**: classifier-free guidance를 사용한 20~50 DDIM 스텝이 기존 Wav2Lip 생성기보다 더 깔끔한 입 모양을 만들지만 추론 시간이 더 걸림
5. **자동 모델 관리**: 첫 실행 시 `ByteDance/LatentSync-1.6`에서 LatentSync UNet을 다운로드; VAE와 InsightFace `buffalo_l` 가중치는 첫 파이프라인 로드 시 자동 수신

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 1.6의 512×512에는 **최소 12GB VRAM**을 갖춘 CUDA GPU 권장; 1.5의 256×256은 약 6GB에 적재 가능
- `torch==2.5.1`, `diffusers==0.32.2`, `insightface`와 LatentSync가 고정한 나머지 의존성 체인을 설치할 수 있는 Python 환경 — 첫 실행 시 자동 설치됨

### 로컬 립싱크가 유용한 이유

클라우드 립싱크 서비스와 달리, LatentSync를 로컬로 실행하면 다음을 제공합니다:

**로컬 처리의 이점:**
- **프라이버시**: 얼굴 비디오와 음성 녹음이 기기 밖으로 나가지 않음
- **비용**: 초당 또는 렌더당 API 요금 없음; 동일 클립을 저렴하게 재구동 가능
- **오프라인**: 초기 체크포인트 다운로드 이후 인터넷 연결 없이 동작
- **품질**: LatentSync의 디퓨전 기반 생성기가 기존 GAN 기반 립싱크보다 더 선명한 입을 만들어냄

**트레이드오프:**
- **실시간 아님**: 20스텝 이상의 디퓨전 샘플링은 원샷 GAN 추론보다 느림; 중급 GPU에서 짧은 클립당 수 분 소요 예상
- **VRAM**: float16의 512×512는 약 12GB VRAM 필요; 더 가벼운 하드웨어에서는 `preset: 1.5`로 낮추세요
- **라이선스**: LatentSync 가중치는 Apache 2.0으로 배포되지만, 사용 제한 여부는 모델 카드를 확인하세요

### 환경 구성

1. 이 예제 디렉토리로 이동:
   ```bash
   cd examples/model-tasks/lip-sync/latentsync
   ```

2. 별도 환경 구성은 필요하지 않습니다 — LatentSync UNet은 Hugging Face에서 첫 실행 시 자동으로 다운로드되고 캐시됩니다. VAE(`stabilityai/sd-vae-ft-mse`)와 InsightFace `buffalo_l` 얼굴 검출기는 첫 파이프라인 로드 시 다운로드됩니다.

3. 이 예제는 모델 워커를 전용 **virtualenv**(`.venv/latentsync`)에서 실행하여, LatentSync의 torch와 diffusers 고정 버전이 컨트롤러 자체의 site-packages와 충돌하지 않도록 합니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 컨트롤러가 LatentSync 소스를 가져오고 Python 의존성을 설치하며 여러 체크포인트(LatentSync UNet 약 5GB, Whisper-tiny, VAE, InsightFace)를 다운로드합니다. 컨트롤러가 ready를 보고하기까지 수 분과 수 GB의 다운로드가 소요됩니다.

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 최소 호출 — 비디오의 입을 새 오디오 트랙에 재동기화
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice"}'

   # 더 많은 디노이징 스텝과 강한 guidance로 고품질 렌더
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "inference_steps": 50, "guidance_scale": 2.0}'

   # DeepCache를 활성화한 더 빠른 프리뷰
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.mp4" \
     -F "voice=@/path/to/speech.wav" \
     -F 'input={"video": "@face", "audio": "@voice", "enable_deepcache": true, "inference_steps": 20}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `video`(얼굴이 뚜렷이 보이는 클립이 가장 좋음)와 `audio` 클립(WAV/MP3) 업로드
   - 필요 시 `inference_steps`, `guidance_scale` 조정, `enable_deepcache` 또는 `use_float16` 토글
   - "Run Workflow" 버튼을 눌러 MP4 수신

## 구성 참조

### 컴포넌트 필드

| 필드 | 설명 | 기본값 |
|----------|----------------------------------------------------------------------------------------------------------|-------------------------------|
| `task`   | `lip-sync`여야 합니다. | — |
| `driver` | `custom`이어야 합니다. | — |
| `family` | 립싱크 모델 패밀리. `wav2lip`, `latentsync`, 또는 `musetalk`. | — |
| `preset` | LatentSync 릴리스: `1.5` (256×256) 또는 `1.6` (512×512). | `1.6` |
| `model`  | UNet 스냅샷. 비워 두면 preset의 HuggingFace 저장소를 자동으로 가져옵니다. | `ByteDance/LatentSync-<preset>` |

### 액션 필드

| 필드 | 설명 | 기본값 |
|--------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------|-------------------|
| `video`                              | 입 영역이 재동기화될 소스 얼굴 비디오(또는 비디오의 list/stream). | — |
| `audio`                              | 입이 따라갈 음성이 담긴 드라이빙 오디오 클립(또는 클립 list). | — |
| `params.inference_steps`             | DDIM 디노이징 스텝 수; 상위 프로젝트는 20~50 권장. | `20` |
| `params.guidance_scale`              | Classifier-free guidance 스케일; 상위 프로젝트는 1.0~3.0 권장. | `1.5` |
| `params.enable_deepcache`            | 약간의 품질 손실과 함께 약 2배 속도 향상을 위해 DeepCache 활성화. | `false` |
| `params.use_float16`                 | 메모리와 지연 이득을 위해 파이프라인을 float16으로 실행. | `true` |
| `params.frame_rate`                  | 출력 비디오 프레임 레이트. 비워 두면 소스 비디오의 프레임 레이트로 기본 설정. | (source fps) |
| `batch_size`                         | 두 입력이 모두 list 또는 stream일 때 배치당 처리할 `(video, audio)` 쌍 수. | `1` |
| `seed`                               | 재현성을 위한 랜덤 시드. 비워 두면 상위 프로젝트의 고정 시드(1247)가 기본값. | (none) |

## 참고사항

- **첫 실행은 느림**: 컨트롤러가 LatentSync 소스를 가져오고 의존성을 설치하며 여러 체크포인트(LatentSync UNet 약 5GB, VAE, Whisper, InsightFace)를 다운로드해야 합니다. 이후 실행은 캐시된 설치와 모델 파일을 재사용합니다.
- **얼굴 검출 실패**: LatentSync는 검출 + 랜드마크 정렬에 InsightFace의 `buffalo_l`을 사용합니다. 얼굴을 찾지 못하면 파이프라인이 에러를 냅니다. 더 선명하고 크고 정면에 가까운 비디오를 사용하세요.
- **추론 속도**: 512×512의 20스텝은 256×256의 약 2배 소요; DeepCache는 소폭의 품질 저하를 대가로 그 시간을 절반으로 줄입니다. 중급 GPU에서 짧은 클립당 수 분 소요 예상.
- **Guidance scale**: 더 높은 값(2~3)은 더 뚜렷한 입 움직임을 만들지만 과장되게 보일 수 있습니다; 1.5가 균형 잡힌 기본값입니다.
- **v1.5 vs v1.6**: 1.6이 더 선명한 512×512 출력을 제공하는 현재 기본값입니다. 소스 영상이 이미 256p이거나 VRAM이 빠듯할 때 1.5를 사용하세요.
- **파이프라인 조합**: 상위에서 `text-to-speech`와 조합하고(생성된 음성을 `audio`로 공급), 하위에서 `video-processor`와 조합하면 완전한 로컬 음성 교체 또는 더빙 파이프라인이 됩니다.
