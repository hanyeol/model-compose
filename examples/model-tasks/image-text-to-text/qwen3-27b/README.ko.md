# 이미지-텍스트-투-텍스트 예제 (Qwen3.6-27B)

이 예제는 Alibaba의 Qwen3.6-27B를 로컬에서 비전-언어 모델로 실행하여 입력 이미지에 근거한 텍스트 프롬프트에 응답합니다. Qwen3.6-27B는 강력한 멀티모달 추론, 문서 이해, 근거 기반 대화를 목표로 한 중형 플래그십 VLM입니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- fp16 추론에는 **최소 48GB VRAM GPU** (예: A6000, A100 40/80GB, H100). 8-bit / 4-bit 양자화 시 24GB 이하로 감소 가능
- 시스템 RAM: 64GB 이상 권장
- 최초 모델 다운로드(~55GB)를 위한 인터넷 연결

> DSL이 아직 전용 `qwen3-vl` 아키텍처를 제공하지 않으므로 이 예제는 `architecture: auto`를 사용합니다. HuggingFace 드라이버가 리포지토리 config에서 올바른 프로세서/모델 클래스를 자동 선택합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/image.jpg" \
     -F 'input={"image": "@image", "prompt": "Describe what is happening in this image."}'
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 프롬프트 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/image.jpg", "prompt": "Describe this image."}'
   ```

## 컴포넌트 설명

- **모델**: [Qwen/Qwen3.6-27B](https://huggingface.co/Qwen/Qwen3.6-27B)
- **패밀리**: Qwen3.6 비전-언어 트랜스포머 (밀집, 동적 이미지 해상도)
- **파라미터**: ~27B
- **능력**: 개방형 VQA, 이미지 설명, 문서 / 차트 / UI 이해, 근거 기반 추론
- **라이선스**: HuggingFace 모델 카드 참조
- **액션 기본값**: `max_output_length: 512`, `do_sample: false` (결정론적)

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 이미지에 근거한 모델의 프롬프트 응답 |

## 팁

- **왜 27B인가**: 27B는 소형(3B, 7B)과 플래그십(72B+) Qwen VLM 사이의 스위트 스팟입니다. 소형보다 추론과 OCR이 훨씬 뛰어나면서도 적절한 양자화만 거치면 단일 GPU에서 서빙할 수 있습니다.
- **VRAM 예산**:
  - fp16 bf16: ~55GB (A100 80GB / H100 또는 다중 GPU 샤딩 필요)
  - int8: ~28-30GB (A6000 48GB 또는 H100에 들어감)
  - int4: ~16-18GB (24GB 소비자 GPU에도 적재 가능)
- **창의적 출력을 위한 샘플링**: 다양한 설명을 얻으려면 `do_sample: true`, `temperature: 0.7`, `top_p: 0.9`로 전환하세요.
- **이미지 해상도**: 동적 해상도이므로 입력이 커질수록 비주얼 토큰이 많아져 지연과 VRAM이 비례해 증가합니다.
- **대체 모델**:
  - `Qwen/Qwen2.5-VL-3B-Instruct` — 소형, 빠름
  - `Qwen/Qwen2.5-VL-7B-Instruct` — 균형
  - `Qwen/Qwen2.5-VL-72B-Instruct` — 플래그십 (다중 GPU 필요)

## 문제 해결

- **메모리 부족**: 8-bit / 4-bit 양자화를 켜거나, 더 작은 Qwen VL(`Qwen/Qwen2.5-VL-7B-Instruct`)로 바꾸세요.
- **추론이 느림**: 27B에서 CPU 추론은 비현실적입니다. CUDA GPU를 사용하세요. fp16에서는 2-GPU 텐서 병렬이 도움이 됩니다.
- **답변이 잘림**: `max_output_length`(기본 512)를 늘리세요.
- **모델 다운로드 실패**: 55GB는 큰 용량입니다. 디스크 공간과 안정적인 연결을 확인하고, 필요시 HuggingFace 미러나 `huggingface-cli download`를 활용하세요.
