# 이미지+텍스트-투-텍스트 예제 (LLaVA 1.5)

이 예제는 오픈소스 LLaVA-1.5-7B 비전-언어 어시스턴트를 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- 16GB 이상의 VRAM을 가진 GPU 권장 (float16 추론)
- 최초 모델 다운로드(~14GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=What is unusual about this picture?"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 `prompt` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "Describe the setting in two sentences."}'
   ```

## 컴포넌트 설명

- **모델**: [llava-hf/llava-1.5-7b-hf](https://huggingface.co/llava-hf/llava-1.5-7b-hf)
- **아키텍처**: `llava` (CLIP ViT-L/14 비전 인코더 + 2-레이어 MLP 프로젝터 + Vicuna-7B / Llama-2 챗 백본, ~7B 파라미터)
- **기능**: 비주얼 챗, VQA, 장면 설명, 범용 멀티모달 지시 추종
- **라이선스**: Llama 2 Community License (전체 조건은 HuggingFace 페이지 확인)

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | LLaVA 응답 |

## 팁

- **프롬프트 스타일**: LLaVA-1.5는 비주얼 인스트럭션 데이터로 튜닝되어 짧은 자연어 프롬프트가 잘 작동합니다. 드라이버가 모델 챗 템플릿에 자동으로 감싸줍니다.
- **고해상도 이미지**: LLaVA-1.5는 이미지 변을 336픽셀로 고정합니다. 큰/복잡한 레이아웃이나 OCR에는 타일링으로 이 제한을 완화한 자매 예제 `llava-next/`가 적합합니다.
- **더 큰 백본**: VRAM 여유가 있다면 `llava-hf/llava-1.5-13b-hf`(~26GB)로 교체해 추론 품질을 눈에 띄게 끌어올리세요.
- **결정적 vs 창의적**: `do_sample: false`는 답변을 안정적으로 유지합니다. 다양한 출력이 필요하면 샘플링과 temperature를 활성화하세요.

## 문제 해결

- **첫 요청이 느림**: 최초 가중치 다운로드(~14GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: HuggingFace 드라이버의 양자화 설정으로 4-bit/8-bit로 전환하거나, 더 가벼운 `llava-hf/bakLlava-v1-hf`를 사용하세요.
- **OCR / 밀집 텍스트를 놓침**: LLaVA-1.5는 336x336으로 다운샘플링합니다. OCR이 많은 입력에는 LLaVA-NeXT 또는 Qwen2-VL이 적합합니다.
