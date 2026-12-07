# 문서 VQA 예제 (Donut)

이 예제는 NAVER Clova의 Donut(Document Understanding Transformer) DocVQA 파인튜닝 체크포인트를 사용해 문서 이미지에 대한 자연어 질문에 답합니다. model-compose의 내장 image-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Donut 실행에 충분한 자원 (권장: 6GB 이상 RAM, GPU 선택)
- 최초 모델 다운로드(~800MB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/invoice.png" \
     -F "input[question]=What is the total amount due?"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 문서 이미지 업로드 (영수증, 송장, 양식 등)
   - 문서에 대한 `question` 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [naver-clova-ix/donut-base-finetuned-docvqa](https://huggingface.co/naver-clova-ix/donut-base-finetuned-docvqa)
- **아키텍처**: `donut` (OCR-free 비전 인코더 + BART 계열 디코더, ~200M 파라미터)
- **접근 방식**: 별도 OCR 없이 문서 전체를 end-to-end로 읽고 디코더가 바로 구조화된 답을 생성
- **파인튜닝**: DocVQA (SP-DocVQA 벤치마크)
- **라이선스**: MIT

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 문서 페이지 이미지 (JPEG, PNG 등) |
| `question` | text | 예 | 문서에 대한 자연어 질문 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | 질문에 대한 Donut의 답변 |

## 팁

- **질문은 정확하게**: Donut-DocVQA는 `"What is the invoice date?"`, `"Who is the recipient?"`처럼 짧은 팩토이드형 질문으로 학습되었습니다. 열린 질문은 지양하세요.
- **답변의 범위**: 모델은 span 형태의 짧은 답(날짜, 금액, 이름 등)을 반환하며 완성된 문장은 반환하지 않습니다.
- **이미지 품질**: Donut은 OCR-free이므로 스캔 해상도와 대비가 결과 품질에 큰 영향을 줍니다. 인쇄 문서는 최소 150DPI 상당을 권장합니다.
- **다른 Donut 변형**:
  - `naver-clova-ix/donut-base-finetuned-cord-v2` — 영수증 (CORD 벤치마크)
  - `naver-clova-ix/donut-base-finetuned-rvlcdip` — 문서 유형 분류

## 문제 해결

- **답이 엉뚱하거나 비어 있음**: 질문이 DocVQA 분포를 벗어났을 수 있습니다. 짧은 팩토이드 형태로 바꾸거나 도메인에 맞는 Donut 파인튜닝 체크포인트를 사용하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~800MB)와 로드에 1분 정도 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **필기 문서 정확도가 낮음**: Donut은 주로 인쇄 문서로 학습되었습니다. 필기/혼합 문서에는 더 큰 멀티모달 모델을 고려하세요.
