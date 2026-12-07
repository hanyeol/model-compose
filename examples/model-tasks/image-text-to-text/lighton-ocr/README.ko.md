# 문서 OCR 예제 (LightOnOCR-2 1B)

이 예제는 LightOnAI의 LightOnOCR-2 1B에 페이지 이미지를 입력해 문서 OCR을 수행합니다. 이 모델은 문서를 충실하게 전사하도록 튜닝된 소형 비전-언어 모델이며, model-compose의 내장 image-text-to-text 태스크로 로컬에서 실행됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- **`transformers >= 5.0`** 이 설치된 Python 환경 (LightOnOCR-2 processor/model 클래스는 5.0 이상에서만 제공)
- 6GB 이상 VRAM의 GPU 권장 (CPU도 가능하나 처리량이 낮음)
- 최초 모델 다운로드(~2GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 문서 이미지를 전사 (기본은 평문 추출)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png"

   # 지시 프롬프트 사용 — 예: Markdown 레이아웃 유지 요청
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings as Markdown."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 문서 페이지 이미지 업로드 (PNG, JPEG 또는 PDF 래스터화 이미지)
   - 필요 시 서식 지시용 `prompt` 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [lightonai/LightOnOCR-2-1B](https://huggingface.co/lightonai/LightOnOCR-2-1B)
- **아키텍처**: `lighton-ocr` (비전 인코더 + ~1B 디코더, 다국어 문서 코퍼스에서 학습)
- **강점**: 밀집 페이지 레이아웃, 다단 조판, 인쇄+필기 혼합 문서
- **언어**: 다국어 (라틴 문자권에 특히 강하며 비라틴 문자도 다수 지원 — 모델 카드 참조)
- **라이선스**: Apache-2.0

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 문서 페이지 이미지 (PNG, JPEG 등) |
| `prompt` | text | 아니오 | 출력 서식을 안내하는 선택적 지시 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 페이지에서 전사된 텍스트 |

## 팁

- **서식 지시 프롬프트**: `"표는 Markdown 파이프로 유지해 주세요"` 또는 `"하이픈 없이 평문만 출력"` 같은 짧은 지시를 잘 따릅니다.
- **여러 페이지 문서**: PDF를 페이지별로 래스터화하여 페이지마다 워크플로를 호출한 뒤 결과를 이어 붙이세요.
- **비라틴 문자**: 혼합된 페이지에서는 `"Output Korean Hangul characters, no romanization."`처럼 스크립트를 명시하면 충실도가 올라갑니다.

## 문제 해결

- **로드 시 `transformers` 버전 오류**: 5.0 라인으로 업그레이드하세요. 그 이전 릴리스에는 LightOnOCR-2가 사용하는 processor/model 클래스가 없습니다.
- **출력이 깨지거나 잘림**: `max_output_length`를 늘리세요 (이 예제의 기본값은 2048).
- **메모리 부족**: `device: cpu`로 전환하거나 컴포넌트에 quantization을 활성화하세요. 1B 가중치는 8-bit로 깔끔하게 양자화됩니다.
