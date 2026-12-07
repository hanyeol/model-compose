# 이미지 생성 예제 (FLUX.2-dev)

이 예제는 Black Forest Labs의 FLUX.2-dev를 사용해 텍스트 프롬프트로 고품질 이미지를 생성합니다. model-compose의 내장 image-generation 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 24GB 이상의 VRAM을 가진 GPU 권장 (텍스트 인코더는 CPU 오프로드)
- `black-forest-labs/FLUX.2-dev`에 접근 가능한 HuggingFace 액세스 토큰
- 최초 모델 다운로드(~30GB)를 위한 인터넷 연결

### 게이트 모델: HuggingFace 액세스 토큰

**FLUX.2-dev는 게이트된 모델입니다.** 이 예제를 실행하기 전에:

1. https://huggingface.co/black-forest-labs/FLUX.2-dev 를 방문해 FLUX.2-dev 비상업 라이선스에 동의하세요.
2. https://huggingface.co/settings/tokens 에서 게이트 모델에 읽기 접근 권한이 있는 HuggingFace 액세스 토큰을 생성하세요.
3. `model-compose`를 실행하는 쉘에서 토큰을 내보내세요:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

유효한 `HF_TOKEN`이 없으면 최초 가중치 다운로드가 HuggingFace Hub의 401/403 응답으로 실패합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A quiet library at dusk, warm amber lamplight, cinematic composition"}}' \
     -o output.png
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - `prompt` 입력, 필요에 따라 `seed`, `guidance_scale`, 해상도 설정
   - "Run Workflow" 클릭하면 `.png` 파일을 받습니다

## 컴포넌트 설명

- **모델**: [black-forest-labs/FLUX.2-dev](https://huggingface.co/black-forest-labs/FLUX.2-dev) (게이트)
- **아키텍처**: FLUX.2 (차세대 rectified-flow transformer) + 다층 텍스트 인코더
- **네이티브 해상도**: 1024x1024, 1:1 / 4:3 / 3:2 / 16:9 전반에서 강건
- **라이선스**: FLUX.2 [dev] Non-Commercial License
- **권장 설정**: 추론 50 스텝, guidance 4.0, max sequence length 512

### 입력 파라미터

| 파라미터 | 타입 | 기본값 | 설명 |
|----------|------|--------|------|
| `prompt` | text | — | 이미지를 설명하는 긍정 프롬프트 |
| `width` | integer | 1024 | 출력 이미지 너비 (픽셀) |
| `height` | integer | 1024 | 출력 이미지 높이 (픽셀) |
| `seed` | integer | (없음) | 재현성을 위한 랜덤 시드 |
| `inference_steps` | integer | 50 | 디노이징 스텝 수 |
| `guidance_scale` | number | 4.0 | Classifier-free guidance scale |

## 팁

- **프롬프트 스타일**: FLUX.2는 강력한 다층 텍스트 인코더를 사용합니다. 태그 나열식보다 길고 자연스러운 문장이 유리합니다.
- **VRAM 계획**: `cpu_offload: [text_encoder]`로 1024x1024에서 24GB 카드에 맞습니다. 더 줄이려면 `cpu_offload: model`로 전환하세요(지연 증가).
- **더 가벼운 등급**: 같은 패밀리의 오픈 가중치, 자원 요구가 더 낮은 변형은 자매 디렉터리 `flux-2-klein/` 예제를 참고하세요.
- **네거티브 프롬프트**: FLUX.2-dev는 distilled 모델이라 네거티브 프롬프트를 무시합니다. 원하는 요소를 긍정적으로 서술하세요.

## 문제 해결

- **모델 다운로드 시 HTTP 401/403**: `HF_TOKEN`이 없거나 잘못되었거나 HuggingFace에서 라이선스가 승인되지 않았습니다.
- **메모리 부족**: `width`/`height`를 낮추거나 `cpu_offload: model`로 전환하거나 4-bit/8-bit 양자화 설정을 추가하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~30GB)와 파이프라인 구성에 수 분이 걸릴 수 있습니다. 이후 실행은 캐시를 재사용합니다.
