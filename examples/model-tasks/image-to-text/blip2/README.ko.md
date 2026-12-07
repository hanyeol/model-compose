# 이미지 캡셔닝 예제 (BLIP-2)

이 예제는 Salesforce의 BLIP-2(OPT-2.7B)를 사용해 이미지를 캡셔닝하거나 자연어 질문에 답합니다. model-compose의 내장 image-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- BLIP-2 실행에 충분한 자원 (권장: 12GB 이상 RAM, GPU 강력 권장)
- 최초 모델 다운로드를 위한 인터넷 연결 (float32 ~15GB, float16 ~8GB)

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 캡셔닝
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"

   # 제로샷 Visual QA
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=Question: What is the person doing? Answer:"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드
   - VQA에는 `Question: ... Answer:` 형식의 `prompt`를 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [Salesforce/blip2-opt-2.7b](https://huggingface.co/Salesforce/blip2-opt-2.7b)
- **아키텍처**: `blip2` (프리즈된 ViT-g 비전 인코더 + Q-Former + 프리즈된 OPT-2.7B 디코더)
- **파라미터**: 총 ~3.7B (2.7B 프리즈 LLM + ~1B 비전/Q-Former)
- **기능**: 이미지 캡셔닝, 제로샷 Visual QA, 프롬프트 기반 설명
- **라이선스**: MIT

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (JPEG, PNG 등) |
| `prompt` | text | 아니오 | 선택적 프롬프트. VQA는 `Question: ... Answer:` 형식 사용 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | BLIP-2가 생성한 캡션 또는 답변 |

## 팁

- **프롬프트 형식**: Visual Question Answering 시 BLIP-2는 `Question: ... Answer:` 템플릿으로 학습되어 있습니다. 자유형 프롬프트는 성능이 떨어지는 경향이 있습니다.
- **더 작은 변형**: `Salesforce/blip2-opt-2.7b-coco`는 캡셔닝에 튜닝되어 간결한 캡션을 제공하고, `Salesforce/blip2-flan-t5-xl`은 OPT를 FLAN-T5로 교체해 지시어 추종이 더 좋습니다.
- **BLIP-1 대비**: BLIP-2는 기본 BLIP 예제보다 약 10배 크지만, 훨씬 자세하고 맥락을 반영한 설명을 생성합니다.
- **VRAM**: float16 로드 시 모델이 ~8GB VRAM 이내로 들어옵니다. 지연을 생각하면 GPU 추론을 권장합니다.

## 문제 해결

- **반복적이거나 비어 있는 답변**: `Question: ... Answer:` 템플릿으로 프롬프트를 재작성하거나 질문을 짧게 줄이세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~8-15GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: `Salesforce/blip2-opt-2.7b`를 float16으로 로드하거나 CPU에서 실행하세요 (수 초대 지연 예상).
