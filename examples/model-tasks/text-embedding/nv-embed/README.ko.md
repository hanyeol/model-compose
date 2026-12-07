# NVIDIA NV-Embed 예제

이 예제는 NVIDIA의 `NV-Embed-v2` 모델을 로컬에서 실행하여 텍스트 임베딩을 생성합니다. NV-Embed는 디코더 기반 임베딩 모델로, MTEB 리더보드에서 최상위권에 올라 있을 만큼 뛰어난 제로샷 검색 품질을 제공합니다.

## 사전 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- 최소 16GB VRAM을 갖춘 CUDA GPU 강력 권장 (모델 크기 약 15GB)
- 최초 모델 다운로드를 위한 인터넷 연결
- 모델이 커스텀 모델링 코드를 포함하므로 `model-compose.yml`에서 `trust_remote_code`가 활성화되어 있어야 합니다

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로우 실행:

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"text": "Machine learning is transforming technology"}}'
   ```

   **웹 UI 사용:**
   - 웹 UI 열기: http://localhost:8081
   - 입력 매개변수 입력
   - "Run Workflow" 버튼 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"text": "Machine learning is transforming technology"}'
   ```

## 컴포넌트 세부사항

- **계열**: NVIDIA NV-Embed
- **저장소**: [nvidia/NV-Embed-v2](https://huggingface.co/nvidia/NV-Embed-v2)
- **출력 차원**: 4096
- **최대 시퀀스 길이**: 32,768 토큰
- **언어**: 영어 (주로)
- **라이선스**: CC-BY-NC-4.0 (비상업용)

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | json | 텍스트 임베딩을 나타내는 4096개 부동소수점 숫자 배열 |

## 활용 팁

NV-Embed는 작업과 지시문을 인식하는 모델입니다. 쿼리에는 모델 카드의 검색용 지시문 템플릿을 적용하고, 문서는 지시문 없이 임베딩할 때 최상의 결과를 얻을 수 있습니다. 라이선스가 비상업용이므로 상업적 배포 전에 사용 조건을 반드시 확인하세요.

## 문제 해결

- **다운로드 시 trust_remote_code 필요**: 이 예제는 이미 `trust_remote_code: true`를 설정합니다.
- **메모리 부족**: NV-Embed-v2는 매우 큰 모델입니다. 충분한 VRAM이 있는 GPU를 사용하거나, CPU 환경에서는 BGE·GTE 같은 더 작은 모델을 고려하세요.
- **첫 요청이 느림**: 최초 모델 다운로드(~15GB) 및 로딩에 수 분이 걸릴 수 있습니다.
