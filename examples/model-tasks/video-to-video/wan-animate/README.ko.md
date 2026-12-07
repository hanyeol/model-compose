# 비디오-투-비디오 모델 태스크 예제 (Wan 2.2 Animate)

이 예제는 **Wan 2.2 Animate** (프리셋 `animate-14b`)를 사용해 드라이빙 비디오의 모션을 레퍼런스 캐릭터에 리타게팅합니다. 모션 소스로 드라이빙 클립을, 타겟 캐릭터로 레퍼런스 이미지를 제공합니다. 파이프라인은 드라이빙 클립에서 2D 포즈와 바디 박스를 추출한 뒤, 레퍼런스 캐릭터가 그 모션을 따라 움직이는 새로운 비디오를 합성합니다. model-compose의 내장 video-to-video 태스크로 노출됩니다.

## 개요

Wan-Animate는 세 단계를 하나의 선언형 컴포넌트로 결합합니다:

1. **포즈 추출 (전처리)**: YOLOv10 person detector가 프레임별 바디 박스를 찾고, ViTPose-H 전신 모델이 2D 키포인트를 예측합니다. 이들은 필수 보조 체크포인트로, 이것 없이는 포즈 리타게팅이 동작하지 않습니다.
2. **선택적 포즈 리타게팅 / 교체**: `retarget_flag: true`이면 드라이빙 스켈레톤이 레퍼런스 캐릭터의 신체 비율에 맞춰 조정됩니다. `replace_flag: true`이면 SAM2가 드라이빙 주체를 분할하여 DiT 생성기가 레퍼런스 캐릭터로 교체합니다 (`sam2_model` 필드 필요). `use_flux: true`이면 포즈 편집용으로 FLUX.1-Kontext가 호출됩니다 (`flux_kontext_model` 필요).
3. **디퓨전 생성**: Wan 2.2 Animate DiT (14B)가 77프레임 클립을 합성하며 (4n+1 제약), 드라이버가 클립들을 체이닝해 드라이빙 비디오 전체 길이를 덮습니다.

## 준비

### 필수 요건

- model-compose가 설치되고 PATH에서 사용 가능할 것.
- CUDA 지원 GPU. 14B Animate 프리셋은 `cpu_offload: true` (예제 기본값) 상태에서 24 GB, offload 없이는 ~48 GB. H100 / H200 급은 offload 없이 편안하게 실행; RTX 4090 (24 GB)은 offload 활성화 필요.
- 베이스 체크포인트용 디스크 공간 (DiT, T5 인코더, VAE, `process_checkpoint/` 폴더의 pose/det ONNX 포함 ~40-50 GB), 교체 모드를 활성화하면 `sam2_hiera_large.pt` ~2.5 GB 추가, 포즈 편집을 활성화하면 FLUX.1-Kontext-dev ~24 GB 추가.
- `torch (>= 2.9, < 2.11)`, 매칭되는 `flash-attn==2.8.3.post1` 휠, `diffusers`, `transformers`, `accelerate`, `opencv-python`, `imageio`, `decord`, `wan` (Wan-Video GitHub 저장소) 설치 가능한 Python 환경 — 드라이버가 첫 실행 시 `.venv/wan`에 자동 설치.

### 모델 접근

Wan 2.2 Animate 가중치는 Hugging Face의 `Wan-AI/Wan2.2-Animate-14B`에 Apache-2.0 라이선스로 공개되어 있어 게이팅 없음. pose/det ONNX 파일은 동일 저장소 (`process_checkpoint/` 하위)에 포함되며, YAML은 `filename:`으로 각 파일을 선택합니다. FLUX 기반 포즈 편집을 활성화한다면 `black-forest-labs/FLUX.1-Kontext-dev`는 게이트되므로 먼저 라이선스에 동의하고 `hf auth login`을 실행하거나 `HF_TOKEN`을 export하세요.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```
   > 최초 시작 시 베이스 체크포인트와 두 개의 전처리 ONNX를 다운로드합니다. 초기 설정은 오래 걸리며, 이후 실행은 캐시된 샤드를 재사용합니다.

2. **워크플로 실행:**
   ```bash
   # 최소 호출 — 춤 클립을 캐릭터 초상에 리타게팅.
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "https://example.com/dance.mp4", "reference_image": "https://example.com/character.png"}}'

   # 캐릭터 교체 모드 활성화 (YAML에서 `sam2_model` 주석 해제 필요).
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"video": "@./driving.mp4", "reference_image": "@./target.png", "replace_flag": true, "seed": 42}}'
   ```

3. **웹 UI 열기:**
   `http://localhost:8081`에서 Gradio 폼으로 동일 워크플로를 실행할 수 있습니다.

## 종료

```bash
model-compose down
```
