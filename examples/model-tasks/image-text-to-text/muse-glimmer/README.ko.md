# Image-Text-to-Text 예제 (Muse-Glimmer 30B)

이 예제는 OpenRouter가 큐레이팅한 비전-언어 모델 `meta-models/Muse-Glimmer-30B`을 범용 멀티모달 어시스턴트로 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- ~30B VLM 실행에 충분한 리소스: 멀티 GPU 노드, 단일 대용량 가속기(48GB 이상 VRAM), 또는 양자화를 결합한 소형 GPU
- 최초 모델 다운로드를 위한 인터넷 연결

### 아키텍처 설정

model-compose의 HuggingFace 아키텍처 enum에는 Muse-Glimmer 전용 항목이 없어 `architecture: auto`를 사용합니다. 드라이버는 리포지토리를 `AutoModelForImageTextToText`로 라우팅하여 리포지토리 config에 선언된 적절한 processor/model 클래스를 선택합니다.

### OpenRouter 큐레이션

Muse-Glimmer는 OpenRouter의 `meta-models` 네임스페이스를 통해 큐레이팅·배포됩니다. OpenRouter는 상류 가중치를 집계하고 라우팅하며, HuggingFace 드라이버를 사용하면 호스팅된 사본을 직접 내려받아 로컬에서 실행합니다. 가중치가 디스크에 있다면 추론에는 OpenRouter API 키가 필요하지 않습니다.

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
     -F "input[prompt]=Describe the scene and list any text visible in the image."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 후 `prompt` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is unusual about this picture?"}'
   ```

## 컴포넌트 설명

- **모델**: [meta-models/Muse-Glimmer-30B](https://huggingface.co/meta-models/Muse-Glimmer-30B)
- **퍼블리셔**: `meta-models` (OpenRouter가 큐레이팅한 컬렉션)
- **대략적인 파라미터 수**: 약 300억
- **아키텍처**: `auto` (`AutoModelForImageTextToText`로 라우팅)
- **기능**: 범용 시각 질의응답, 이미지 캡셔닝, 차트·다이어그램 추론, 폭넓은 세계 지식
- **라이선스**: HuggingFace 모델 카드를 참조

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (PNG, JPEG 등) |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 이미지에 기반한 모델 응답 |

## 팁

- **하드웨어 산정**: float16 ~30B 가중치는 약 60GB를 차지합니다. 컴포넌트에 quantization(4-bit / 8-bit)을 활성화하면 더 작은 하드웨어에서도 돌릴 수 있습니다.
- **결정론적 응답**: `do_sample: false`는 응답을 안정적으로 유지합니다. 더 다양한 표현을 원할 때 temperature와 함께 샘플링을 켜세요.
- **프롬프트 스타일**: Muse-Glimmer는 지시형 프롬프트를 잘 따릅니다. `"Explain step by step what the diagram shows."` 같은 사고 과정 유도형 요청은 더 자세한 답을 끌어냅니다.
- **더 작은 대안**: 30B 가중치 없이 이런 동작만 필요하다면 형제 예제의 Qwen2.5-VL-7B 또는 Llava-Next-7B를 시도해보세요.

## 문제 해결

- **로드 시 메모리 부족**: HuggingFace 드라이버에서 quantization(4-bit nf4 또는 8-bit)을 활성화하거나 더 큰 GPU/멀티 GPU 구성으로 이동하세요.
- **첫 요청이 느림**: 30B 모델의 초기 가중치 다운로드는 상당히 큽니다. 이후 실행은 캐시를 재사용합니다.
- **출력 잘림**: `max_output_length`를 늘리세요 (여기 기본값은 512).
- **예상치 못한 응답**: 더 구체적인 프롬프트를 사용하거나 다양성을 위해 샘플링을 켜세요.
