# 이미지+텍스트-투-텍스트 예제 (Qwen2-VL)

이 예제는 Alibaba의 Qwen2-VL-2B-Instruct를 범용 비전-언어 어시스턴트로 실행합니다. model-compose의 내장 image-text-to-text 태스크로 노출됩니다.

> Qwen2-VL은 Qwen2.5-VL의 이전 세대입니다. 더 나은 OCR, 고해상도 처리, 강화된 추론이 필요하다면 자매 디렉터리의 `qwen25-vl/` 예제를 참고하세요.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Qwen2-VL-2B 실행에 충분한 자원 (권장: 8GB 이상 RAM, GPU 강력 권장)
- 최초 모델 다운로드(~4.5GB)를 위한 인터넷 연결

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
     -F "input[prompt]=Describe this image and list the visible objects."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드 및 `prompt` 입력
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/image.jpg", "prompt": "What is happening in this scene?"}'
   ```

## 컴포넌트 설명

- **모델**: [Qwen/Qwen2-VL-2B-Instruct](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct)
- **아키텍처**: `qwen2-vl` (동적 해상도 ViT + Qwen2 언어 디코더, 2B 파라미터)
- **기능**: 멀티턴 비주얼 챗, Visual QA, OCR, 문서 이해, 차트 리딩
- **라이선스**: Apache-2.0(가중치). Qwen 등급과 사용 조건은 HuggingFace 페이지를 확인하세요

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (호출당 단일 이미지) |
| `prompt` | text | 예 | 이미지에 대한 지시 또는 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | Qwen2-VL 응답 |

## 팁

- **더 큰 용량**: 복잡한 레이아웃의 OCR/추론 품질이 필요하다면 `Qwen/Qwen2-VL-7B-Instruct`로 교체하세요 (~16GB VRAM).
- **결정적 답변**: 기본적으로 `do_sample: false`가 설정되어 동일 요청이 안정적으로 반복됩니다. 다양한 응답이 필요하면 `true`와 temperature를 함께 설정하세요.
- **긴 출력**: JSON, 표, 장문 설명 등 구조화 답변이 필요할 때 `max_output_length`를 늘리세요.
- **Qwen2.5-VL로 바꿀 시점**: OCR 위주 문서, 매우 고해상도 이미지, 비디오 지원이 필요하면 신세대로 drop-in 업그레이드하세요.

## 문제 해결

- **첫 요청이 느림**: 최초 가중치 다운로드(~4.5GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: 7B를 쓰다가 부족하면 2B 체크포인트로 내리고 GPU 사용을 확인하세요. CPU 추론은 가능하지만 느립니다.
- **OCR 정확도가 떨어지거나 작은 글자를 놓침**: Qwen2-VL은 매우 큰 이미지를 내부적으로 다운샘플링합니다. 관심 영역을 크롭하거나 더 큰 픽셀 버짓을 소화하는 Qwen2.5-VL로 업그레이드하세요.
