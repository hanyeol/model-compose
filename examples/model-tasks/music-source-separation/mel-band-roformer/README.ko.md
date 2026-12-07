# Mel-Band RoFormer 음원 분리 예제

이 예제는 model-compose에서 Mel-Band RoFormer family로 보컬을 추출하는 방법을 보여줍니다 — mel 스케일 주파수 밴드에서 동작하는 transformer 기반 분리기입니다.

## 개요

Mel-Band RoFormer (Lu et al., 2024)는 RoFormer 아키텍처의 mel 스케일 variant입니다. STFT를 mel 스케일 주파수 밴드로 분할하고 각 밴드를 time + frequency transformer 블록을 번갈아 통과시킵니다. 광대역 BS-RoFormer 형제와 비교:

1. **지각적으로 가중된 스펙트럼** — mel 밴드가 인간 청각에 더 가깝게 일치
2. **더 깨끗한 보컬** — MUSDB18-HQ에서 단일 보컬 추출의 현재 SOTA
3. **약간 더 무거움** — chunk 당 연산이 BS-RoFormer보다 높지만 아티팩트가 적어 그만한 가치가 있음

이 폴더의 다른 분리기들과 비교:

- `demucs` — 4 stem (vocals/drums/bass/other), hybrid time + spectrogram 네트워크, 성숙한 기준
- `mdx23c` / `mdx23c-drumsep` — TFC-TDF v3; 멀티 stem 분할과 드럼 piece 분리에 강함
- `mdx-net` — ONNX 전용, 가볍고 빠름; 2 stem
- `mel-band-roformer` (이 예제) — 최고 품질의 단일 보컬 추출

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- `torch`, `torchaudio`, `bs-roformer`, `einops`, `rotary-embedding-torch`, `librosa`, `numpy`, `soxr`, `safetensors`가 포함된 Python 환경 (컴포넌트 setup requirement로 선언되어 첫 실행 시 자동 설치)
- 체크포인트는 ~700 MB이며 첫 사용 시 HuggingFace Hub를 통해 다운로드
- CUDA GPU 강력 권장; CPU에서도 동작하지만 10-20배 느림

### 체크포인트

YAML은 KimberleyJensen의 커뮤니티 Mel-Band RoFormer 보컬 체크포인트를 가리킵니다:

- 저장소: `KimberleyJensen/Mel-Band-Roformer-Vocal-Model`
- 파일: `MelBandRoformer.ckpt`
- 보고된 품질: MUSDB18-HQ vocals에서 SDR ≈ 10.5

YAML `params:` 블록이 체크포인트의 학습 설정과 정확히 일치하는 한 모든 Mel-Band RoFormer `.ckpt` 또는 `.safetensors`가 동작합니다 — 업스트림 저장소는 보통 체크포인트와 함께 동일한 값을 나열하는 학습 YAML을 공개합니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "audio=@/path/to/your/song.mp3" \
     -o vocals.wav
   ```

   **Web UI 사용:** http://localhost:8081 열기, 오디오 파일 업로드, "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## 컴포넌트 상세

- **드라이버**: `custom`, family `mel-band-roformer`
- **모델 클래스**: `bs-roformer` 패키지의 `MelBandRoformer`
- **처리**: 설정 가능한 chunk duration과 overlap의 슬라이딩 윈도우 추론, 경계에서 Hann 윈도우 cross-fade
- **출력**: 44.1 kHz 스테레오, 16비트 PCM의 WAV 스트림 (샘플 레이트는 mel 필터 뱅크 학습 레이트를 따름)

## 아키텍처 파라미터

컴포넌트의 `params:` 블록은 로더에게 `MelBandRoformer(...)` 모듈을 어떻게 구성할지 알려줍니다. 값은 체크포인트와 정확히 일치해야 하며 불일치 시 `state_dict` shape 오류로 시작 시점에 실패합니다.

체크포인트별로 조정하는 일반 필드:

| 필드                     | 일반적인 값    | 비고                                                               |
|--------------------------|----------------|--------------------------------------------------------------------|
| `dim`                    | 192, 256, 384  | Transformer 폭                                                     |
| `depth`                  | 6, 8, 12       | 쌓인 time+freq 블록 수                                              |
| `num_stems`              | 1              | 보컬 체크포인트는 1                                                 |
| `num_bands`              | 60             | mel 밴드 수                                                        |
| `sample_rate`            | 44100          | 모델에 공급하는 오디오와 일치해야 함                                |
| `stft_n_fft`             | 2048           | STFT 윈도우 크기                                                   |
| `stft_hop_length`        | 441, 512       | 44.1 kHz에서 초당 100 프레임을 목표로 할 때 441                   |
| `flash_attn`             | false / true   | `flash-attn`이 설치된 경우에만 true                                 |

## 커스터마이징

### 더 빠른 Chunk

큰 chunk는 stitching 오버헤드를 줄이지만 피크 메모리를 높입니다:

```yaml
action:
  audio: ${input.audio as audio}
  params:
    chunk_duration: 12.0   # 추론 윈도우당 초
    overlap: 0.5           # 인접 chunk 간 overlap 비율
```

### 멀티 Stem 체크포인트

체크포인트가 둘 이상의 stem을 생성하면 개별적으로 노출하세요:

```yaml
component:
  stems: [ vocals, drums, bass, other ]
  params:
    num_stems: 4
    # ... 나머지 arch 파라미터 ...
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals, drums ]   # 서브셋 요청
```

## 문제 해결

1. **첫 실행이 매우 느리거나 멈춘 것처럼 보임**: 체크포인트는 ~700 MB이며 첫 사용 시 다운로드됩니다. 이후 실행은 HuggingFace 캐시에서 로드됩니다.
2. **시작 시 `state_dict` shape 불일치**: `params:` 블록이 체크포인트와 맞지 않습니다. 체크포인트와 함께 공개된 학습 YAML을 확인하고 아키텍처 필드를 그대로 복사하세요.
3. **`flash_attn` ImportError**: `flash-attn`을 설치하거나 컴포넌트에서 `flash_attn: false`로 설정
4. **GPU 메모리 부족**: `chunk_duration`과 `overlap`을 낮추거나 느린 fallback을 위해 `component.device: cpu` 설정
