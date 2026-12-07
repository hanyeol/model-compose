# 이미지-투-비디오 모델 태스크 예제 (Wan 2.2)

이 예제는 Wan-Video가 공개한 오픈 가중치 비디오 디퓨전 모델 **Wan 2.2**를 사용해 정지 이미지를 짧은 클립으로 애니메이션화합니다. 첫 프레임 이미지와 모션을 설명하는 프롬프트를 제공합니다. model-compose의 내장 image-to-video 태스크로 노출됩니다.

## 개요

Wan 2.2는 T5 텍스트 인코더와 24 fps로 학습된 DiT 비디오 백본을 조합하며, image-to-video 변형은 DiT를 입력 첫 프레임에 컨디셔닝합니다. 이 예제는 이를 로컬 선언형 워크플로로 구성합니다:

1. **로컬 디퓨전 파이프라인**: Wan-Video 업스트림 `wan.WanI2V` / `wan.WanTI2V` 파이프라인을 end-to-end 실행 — 외부 API 없음.
2. **프리셋 기반 체크포인트**: `preset: i2v-a14b` (14B)는 고화질용; `preset: ti2v-5b` (5B)로 전환하면 텍스트 컨디셔닝도 받는 가벼운 체크포인트를 사용.
3. **24 GB 레시피**: `cpu_offload: true`는 Wan 파이프라인의 DiT 오프로드 + T5 CPU 상주 + dtype 변환 조합 레시피를 활성화하며, 24 GB 컨슈머 보드에 14B 모델을 올리려면 필수.

## 준비

### 필수 요건

- model-compose가 설치되고 PATH에서 사용 가능할 것.
- CUDA 지원 GPU. 14B A14B 프리셋은 `cpu_offload: true` (예제 기본값) 상태에서 24 GB가 필요하며, offload 없이는 ~48 GB. H100 급은 offload 없이 편안하게 실행; RTX 4090 (24 GB)은 offload 활성화 필요. H200은 전체 파이프라인을 올릴 수 있음.
- 체크포인트용 디스크 공간 (프리셋에 따라 DiT, T5 인코더, VAE 샤드 합쳐 ~30-60 GB).
- `torch (>= 2.9, < 2.11)`, 매칭되는 `flash-attn==2.8.3.post1` 휠, `diffusers`, `transformers`, `accelerate`, `imageio`, `decord`, `wan` (Wan-Video GitHub 저장소) 설치 가능한 Python 환경 — 드라이버가 첫 실행 시 `.venv/wan`에 자동 설치.
- 플랫폼에 맞는 사전 빌드 휠이 없을 때 `flash-attn`을 빌드하기 위한 C/C++ 툴체인.

### 모델 접근

Wan 2.2 가중치는 Hugging Face의 `Wan-AI/Wan2.2-I2V-A14B` (5B 프리셋은 `Wan-AI/Wan2.2-TI2V-5B`)에 Apache-2.0 라이선스로 공개되어 있어 게이팅 없음. 중국 내 더 빠른 다운로드가 필요하면 저장소를 미러링하거나 `model:`을 로컬 경로로 지정하세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 Hugging Face에서 체크포인트를 다운로드합니다. 초기 설정은 오래 걸리며, 이후 실행은 캐시된 샤드를 재사용합니다.

2. **워크플로 실행:**
   ```bash
   # 최소 호출 — 정지 이미지를 짧은 클립으로 애니메이션.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"image": "https://example.com/first-frame.jpg", "prompt": "the camera slowly pushes in, leaves drifting across the frame"}}'

   # 시드 고정 및 더 긴 클립 요청.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"image": "@./still.png", "prompt": "waves crashing, slow-motion spray", "num_frames": 121, "seed": 42}}'
   ```

3. **웹 UI 열기:**
   `http://localhost:8081`에서 Gradio 폼으로 동일 워크플로를 실행할 수 있습니다.

## 프리셋 전환

예제는 `preset: i2v-a14b`가 기본입니다. 더 작은 텍스트 + 이미지 변형을 사용하려면 컴포넌트를 변경하세요:

```yaml
component:
  # ...
  family: wan
  preset: ti2v-5b
  model:
    provider: huggingface
    repository: Wan-AI/Wan2.2-TI2V-5B
```

5B 프리셋은 약간의 화질 저하와 함께 VRAM과 클립당 시간을 절반으로 줄이며, 텍스트 + 이미지 이중 컨디셔닝을 위해 `prompt`도 받습니다.

## 종료

```bash
model-compose down
```
