# 이미지 생성 예제 (Hunyuan-Image)

이 예제는 Tencent의 Hunyuan diffusion transformer를 사용해 텍스트 프롬프트로 이미지를 생성합니다. model-compose의 내장 image-generation 태스크에서 `hunyuan-image` 아키텍처로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 1024x1024 bfloat16 기준 16GB 이상 VRAM의 CUDA GPU 권장
- 최초 모델 다운로드를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 영어 프롬프트
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A jade dragon coiled around a pagoda, ink-wash style"}}' \
     -o output.png

   # 중국어 프롬프트 — Hunyuan은 zh 프롬프트에 강합니다
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "一只在竹林中休息的熊猫,水墨画风格,留白构图"}}' \
     -o output.png
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 영어 또는 중국어 `prompt` 입력, 필요에 따라 `seed`, `negative_prompt`, 해상도 설정
   - "Run Workflow" 클릭하면 `.png` 파일을 받습니다

## 컴포넌트 설명

- **모델**: [tencent/HunyuanDiT](https://huggingface.co/tencent/HunyuanDiT)
- **아키텍처**: `hunyuan-image` (다국어 텍스트 인코더를 갖춘 Hunyuan diffusion transformer)
- **네이티브 해상도**: 1024x1024 (16:9, 9:16, 4:3, 3:4 버킷 지원)
- **라이선스**: Tencent Hunyuan Community License (상업 이용 조건은 모델 카드 확인)
- **강점**: 중국어-영어 이중 언어 프롬프트 처리, 서예/수묵화 스타일에 강함

### 입력 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `prompt` | text | — | 긍정 프롬프트 (영어 또는 중국어) |
| `negative_prompt` | text | (없음) | 피하고 싶은 요소 |
| `width` | integer | 1024 | 출력 이미지 너비 (픽셀) |
| `height` | integer | 1024 | 출력 이미지 높이 (픽셀) |
| `seed` | integer | (없음) | 재현성을 위한 랜덤 시드 |
| `inference_steps` | integer | 50 | 디노이징 스텝 수 |
| `distilled_guidance_scale` | number | 3.25 | Hunyuan의 adaptive projected-mix guidance scale |

## 팁

- **다국어 프롬프트**: Hunyuan은 이중 언어 텍스트 인코더로 학습되어, 번역된 영어 프롬프트보다 중국어 원문 프롬프트가 문화적으로 더 풍부한 결과를 내는 경우가 많습니다.
- **스텝 수**: 40-60이 품질 스위트 스팟이며, 70을 초과해도 품질 향상이 거의 없습니다.
- **모델 변형**: `model` 필드를 특정 Hunyuan-Image 릴리스 (예: `tencent/HunyuanImage-2.1`)로 바꾸면 더 고해상도 출력을 지원하는 신규 2단계 체크포인트를 사용할 수 있습니다.

## 문제 해결

- **파이프라인을 찾을 수 없음**: 설치된 `diffusers`가 `HunyuanImagePipeline`을 제공하는지 확인하세요. 구버전이라면 패키지를 업그레이드하세요.
- **메모리 부족**: 컴포넌트에 `cpu_offload: model`을 추가하거나 `width`/`height`를 768로 낮추거나 `inference_steps`를 줄이세요.
- **첫 요청이 느림**: 최초 가중치 다운로드와 파이프라인 구성에 수 분이 걸릴 수 있습니다. 이후 실행은 캐시를 재사용합니다.
