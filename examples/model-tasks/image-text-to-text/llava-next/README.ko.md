# 이미지+텍스트-투-텍스트 예제 (LLaVA-NeXT / v1.6)

이 예제는 Mistral-7B 백본의 LLaVA-NeXT(v1.6)를 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다. LLaVA-1.5 대비 입력을 타일링해 더 높은 해상도를 처리하며 OCR, 차트, 밀집 장면에서 눈에 띄게 우수합니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 16GB 이상의 VRAM을 가진 GPU 권장 (float16 추론)
- 최초 모델 다운로드(~15GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/document.png" \
     -F "input[prompt]=Summarize the key points of this document."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 `prompt` 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [llava-hf/llava-v1.6-mistral-7b-hf](https://huggingface.co/llava-hf/llava-v1.6-mistral-7b-hf)
- **아키텍처**: `llava-next` (멀티 크롭 타일링 CLIP ViT 비전 인코더 + Mistral-7B 챗 백본, ~7B 파라미터)
- **기능**: 비주얼 챗, VQA, OCR, 문서/차트/인포그래픽 이해, 밀집 장면 설명
- **라이선스**: Mistral 백본의 Apache-2.0 + LLaVA 파인튜닝 조건 (HuggingFace 페이지 참조)

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (호출당 단일 이미지) |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | LLaVA-NeXT 응답 |

## 팁

- **고해상도 처리**: LLaVA-NeXT는 입력을 여러 타일 + 전역 뷰로 분할해 처리하므로, 와이드 스크린샷이나 세밀한 문서에서 LLaVA-1.5보다 더 많은 디테일을 보존합니다.
- **백본 선택**:
  - `llava-hf/llava-v1.6-mistral-7b-hf` — 밸런스 좋은 영어 기본값 (이 예제)
  - `llava-hf/llava-v1.6-vicuna-7b-hf` — Vicuna 7B 백본
  - `llava-hf/llama3-llava-next-8b-hf` — Llama-3 8B 백본, 추론 더 강력
  - `llava-hf/llava-v1.6-34b-hf` — Yi 34B 백본, 최고 품질이지만 fp16에서 VRAM ~70GB
- **결정적 답변**: `do_sample: false`는 답변을 안정적으로 유지합니다. 다양한 출력이 필요하면 `true`와 temperature를 함께 설정하세요.
- **Qwen2-VL / Qwen2.5-VL로 바꿀 시점**: 비디오나 멀티 이미지 대화가 필요하면 Qwen 쪽이 네이티브입니다. LLaVA-NeXT는 단일 이미지 전용입니다.

## 문제 해결

- **첫 요청이 느림**: 최초 가중치 다운로드(~15GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: HuggingFace 드라이버의 양자화 설정으로 4-bit 로드하거나, 34B 변형을 시도했다면 Mistral-7B 변형으로 내려가세요.
- **그래도 작은 글자를 놓침**: 타일링도 무한정 확장되지는 않습니다. 관심 영역을 크롭하거나 레이아웃 인식 OCR 모델을 상류에 두세요.
