# 이미지 생성 예제 (Stable Diffusion XL)

이 예제는 Stability AI의 Stable Diffusion XL base 1.0을 사용해 텍스트 프롬프트로부터 1024x1024 이미지를 생성합니다. model-compose의 내장 image-generation 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 10GB 이상의 VRAM을 가진 GPU 권장 (fp16 기준 1024x1024 SDXL)
- 최초 모델 다운로드(~7GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 기본 1024x1024 렌더링
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A cinematic shot of a red fox in a snowy forest, golden hour"}}' \
     -o output.png

   # 시드와 네거티브 프롬프트로 재현 가능한 렌더링
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A neon-lit street in Tokyo at night", "negative_prompt": "blurry, watermark, text", "seed": 42}}' \
     -o output.png
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `prompt` 입력, 필요에 따라 `negative_prompt`, `seed`, `guidance_scale` 설정
   - "Run Workflow" 클릭하면 `.png` 파일을 받습니다

## 컴포넌트 설명

- **모델**: [stabilityai/stable-diffusion-xl-base-1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0)
- **아키텍처**: SDXL (CLIP-L + OpenCLIP-G 이중 텍스트 인코더, UNet + VAE)
- **네이티브 해상도**: 1024x1024 (1152x896, 896x1152, 1216x832, 832x1216도 품질이 좋음)
- **라이선스**: CreativeML Open RAIL++-M
- **파라미터**: UNet ~3.5B + 텍스트 인코더 ~800M

### 입력 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `prompt` | text | — | 이미지를 설명하는 긍정 프롬프트 |
| `negative_prompt` | text | (없음) | 이미지에서 피할 요소 |
| `width` | integer | 1024 | 출력 이미지 너비 (픽셀) |
| `height` | integer | 1024 | 출력 이미지 높이 (픽셀) |
| `seed` | integer | (없음) | 재현성을 위한 랜덤 시드 |
| `inference_steps` | integer | 30 | 디노이징 스텝 수 |
| `guidance_scale` | number | 7.5 | Classifier-free guidance 강도 |

## 팁

- **종횡비**: SDXL은 특정 버킷 해상도에서 학습되었습니다. 최고 품질을 위해 1024x1024, 1152x896, 896x1152, 1216x832, 832x1216을 권장합니다.
- **네거티브 프롬프트**: 형용사를 나열하기보다 구체적으로 짧게 (`"blurry, watermark, text"`) 사용하세요.
- **스텝 vs 품질**: 25-40이 base 모델의 스위트 스팟이고, 50을 넘기면 품질 향상이 거의 없습니다.
- **Refiner**: 이 예제는 SDXL base만 사용합니다. Refiner 단계를 쓰려면 `stabilityai/stable-diffusion-xl-refiner-1.0`을 대상으로 하는 컴포넌트를 체이닝하세요.

## 문제 해결

- **메모리 부족**: `width`/`height`를 768로 낮추거나, 컴포넌트에 `cpu_offload: model`을 추가하거나, 더 큰 VRAM GPU로 이동하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~7GB)와 파이프라인 구성에 수 분이 걸릴 수 있습니다. 이후 실행은 캐시를 재사용합니다.
- **색감이 바래거나 얼굴이 플라스틱처럼 보임**: `guidance_scale`을 5-6으로 낮추고 `inference_steps`를 40으로 올리세요.
