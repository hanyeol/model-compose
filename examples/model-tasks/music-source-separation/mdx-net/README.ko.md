# MDX-Net 음원 분리 예제

이 예제는 MDX-Net family를 사용한 보컬/반주 분리를 보여줍니다 — Ultimate Vocal Remover(UVR) 프로젝트의 경량 ONNX 기반 보컬 분리 모델입니다.

## 개요

MDX-Net은 PyTorch 대신 ONNX Runtime으로 실행되어 model-compose의 music-source-separation family 중 가장 가벼운 멤버입니다:

1. **ONNX Runtime 추론** — 런타임에 PyTorch 없음; dtype은 ONNX 그래프에 내장
2. **CPU 친화적** — 작은 체크포인트(~60 MB), 무거운 transformer 스택 없음
3. **두 개의 stem** — `vocals`와 `instrumental`; instrumental은 `mix - vocals`로 유도
4. **44.1 kHz 스테레오** — UVR 학습 레시피로 고정

이 폴더 형제들과 비교:

- `demucs` / `mdx23c` — 더 무거운 PyTorch 모델; 더 많은 stem(vocals/drums/bass/other) 생성, 풀밴드 음악에서 일반적으로 더 깨끗한 결과
- `mdx-net` (이 예제) — 가장 빠름, 가장 작음, 보컬 중심

4-stem 분리나 더 높은 품질이 필요하면 `demucs`와 체이닝하세요. 드럼 stem의 piece 단위 분리는 `mdx23c-drumsep`를 참고하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- `onnxruntime`, `numpy`, `soxr`가 포함된 Python 환경 (컴포넌트 setup requirement로 선언되어 첫 실행 시 자동 설치)
- 체크포인트는 ~60 MB이며 첫 사용 시 HuggingFace Hub를 통해 다운로드

### 체크포인트

YAML은 Politrees UVR_resources 미러의 일반적인 보컬 분리 모델을 가리킵니다:

- `UVR-MDX-NET-Inst_HQ_3.onnx` — 반주 학습 MDX-Net의 HQ 버전 3 (범용 보컬 제거에 적합)

UVR 표준 shape(3072 주파수 bin, 256 time frame, 44.1 kHz의 STFT 입력)를 따르는 MDX-Net ONNX라면 모두 동작하며 — `filename`을 바꿔 다른 체크포인트로 전환할 수 있습니다. 인기 있는 대안으로 `UVR_MDXNET_Main.onnx`, `UVR-MDX-NET-Inst_Main.onnx`, `UVR_MDXNET_KARA_2.onnx` 등이 있습니다.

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
     -F "input={\"audio\": \"@audio\"}" \
     -o separated.json
   ```

   **Web UI 사용:** http://localhost:8081 열기, 오디오 파일 업로드, "Run Workflow" 클릭.

   **CLI 사용:**
   ```bash
   model-compose run --input '{"audio": "/path/to/your/song.mp3"}'
   ```

## 컴포넌트 상세

- **드라이버**: `custom`, family `mdx-net`
- **백엔드**: ONNX Runtime (컴포넌트의 `device:` 필드로 CUDAExecutionProvider / CPUExecutionProvider 자동 선택)
- **처리**: 50% 오버랩의 chunk STFT, Hann 윈도우 overlap-add
- **출력**: 44.1 kHz 스테레오, 16비트 PCM의 WAV 스트림

## 커스터마이징

### 단일 Stem 선택

유도된 instrumental을 반환하지 않도록 보컬만 요청:

```yaml
action:
  audio: ${input.audio as audio}
  params:
    stems: [ vocals ]
```

### CPU vs GPU

백엔드가 ONNX Runtime이므로 컴포넌트의 `device:` 필드는 ONNX execution provider로 매핑됩니다:

```yaml
component:
  device: cuda   # 또는: cpu, mps (Apple Silicon의 CoreML provider)
```

## 풀믹스 분리기와 체이닝

MDX-Net은 보컬 vs 반주만 압니다. 4-stem 출력(vocals / drums / bass / other)에는 Demucs를 사용하세요 — 또는 MDX-Net을 먼저 체이닝해 깨끗한 보컬을 뽑고 Demucs를 instrumental에 적용해 나머지 stem을 얻으세요.

## 문제 해결

1. **첫 실행이 느림**: 체크포인트는 첫 사용 시 HuggingFace Hub에서 다운로드됩니다; 이후 실행은 캐시에서 로드
2. **보컬이 반주에 섞여 들림**: 다른 MDX-Net 체크포인트 시도 — `UVR-MDX-NET-Voc_FT.onnx`는 깨끗한 보컬 추출에, `UVR-MDX-NET-Inst_*`는 깨끗한 반주에 튜닝됨
3. **청크 경계에서 클릭 소리**: 50% 오버랩이 기본이라 드물지만 발생하면 다른 체크포인트 시도
4. **CUDA provider 미사용**: `onnxruntime` 대신 `onnxruntime-gpu` 설치; setup requirement는 감지된 하드웨어에 맞춰 적절한 배포본을 자동 선택
