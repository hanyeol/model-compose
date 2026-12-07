# 문서 OCR 예제 (GLM-OCR)

이 예제는 Zhipu AI의 GLM-OCR에 페이지 이미지를 입력해 문서 OCR을 수행합니다. GLM-OCR은 문서 전사에 특화된 비전-언어 모델이며, model-compose의 내장 image-text-to-text 태스크로 로컬에서 실행됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- GLM-OCR 실행에 충분한 리소스 (권장: 12GB 이상 VRAM GPU, CPU도 가능하나 처리량이 낮음)
- 최초 모델 다운로드를 위한 인터넷 연결

### Trust Remote Code

GLM-OCR은 OCR 추론에 필요한 processor/model 클래스를 올바르게 구성하기 위해 자체 `auto_map`에 커스텀 모델링 코드를 포함합니다. compose 파일의 `model` 블록에서 `trust_remote_code: true`를 활성화합니다. 신뢰할 수 있는 리포지토리에만 사용하세요.

### 아키텍처 설정

model-compose의 HuggingFace 아키텍처 enum에는 GLM-OCR 전용 항목이 없어 `architecture: auto`를 사용합니다. 드라이버는 리포지토리를 `AutoModelForImageTextToText`로 라우팅하여 리포지토리 config에 선언된 커스텀 클래스를 사용합니다.

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 기본 전사 — 페이지 텍스트 추출
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Transcribe the document content."

   # Markdown 구조로 출력 요청
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/page.png" \
     -F "input[prompt]=Extract the text and preserve headings and tables as Markdown."
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 문서 페이지 이미지 업로드 (PNG, JPEG 또는 PDF 래스터화 이미지)
   - 서식 지시용 `prompt` 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [zai-org/GLM-OCR](https://huggingface.co/zai-org/GLM-OCR)
- **개발사**: Zhipu AI (`zai-org`)
- **아키텍처**: `auto` (`AutoModelForImageTextToText`로 라우팅)
- **특화 분야**: 문서 OCR — 평문 전사, 레이아웃 보존 추출, 표 및 수식 인식
- **언어**: 중국어 + 영어 이중언어 커버리지가 강하며, 혼합 레이아웃과 밀집 페이지도 처리
- **라이선스**: 최신 라이선스 조항은 HuggingFace 모델 카드를 참조

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 문서 페이지 이미지 (PNG, JPEG 등) |
| `prompt` | text | 예 | "Transcribe the document content." 같은 지시, 또는 서식 지정 요청 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 페이지에서 전사된 텍스트 |

## 팁

- **서식 지시 프롬프트**: GLM-OCR은 `"표는 Markdown 파이프로 유지"`, `"수식은 LaTeX로 출력"`, `"하이픈 없이 평문만 출력"` 같은 짧은 지시를 잘 따릅니다.
- **중국어 문서**: GLM-OCR은 CJK 페이지에 특히 강하며, 중국어로 직접 요청할 수 있습니다 (예: `"请转写文档内容，并保留标题层级。"`).
- **다중 페이지 문서**: PDF를 페이지별로 래스터화하여 페이지마다 워크플로를 호출한 뒤 결과를 이어 붙이세요.
- **결정론적 응답**: `do_sample: false`는 전사를 재현 가능하게 유지합니다. 다르게 표현된 출력이 필요할 때만 샘플링을 켜세요.

## 문제 해결

- **`trust_remote_code` 프롬프트/오류**: compose 파일의 `model` 블록에 `trust_remote_code: true`가 설정되어 있는지 확인하세요 (이 예제는 이미 설정됨).
- **출력이 깨지거나 잘림**: `max_output_length`를 늘리세요 (여기 기본값은 2048이며, A4 한 페이지는 그 이상이 필요할 수 있음).
- **메모리 부족**: 입력 해상도를 낮추거나 `device: cpu`로 전환하거나 컴포넌트에 quantization을 활성화하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드와 커스텀 코드 로드에 몇 분이 걸리며, 이후 실행은 캐시를 재사용합니다.
