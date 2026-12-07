# 그라운디드 이미지 설명 예제 (Kosmos-2)

이 예제는 Microsoft의 Kosmos-2를 사용해 이미지의 특정 영역을 참조하는 그라운디드 설명을 생성합니다. model-compose의 내장 image-to-text 태스크로 노출됩니다.

## 사전 준비

- PATH에 등록된 model-compose 설치
- Kosmos-2 실행에 충분한 자원 (권장: 8GB 이상 RAM, GPU 선호)
- 최초 모델 다운로드(~6GB)를 위한 인터넷 연결

## 실행 방법

1. 서비스 시작:
   ```bash
   model-compose up
   ```

2. 워크플로 실행:

   **API 사용:**
   ```bash
   # 그라운디드 캡션 (인라인 바운딩 박스 태그 포함)
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg" \
     -F "input[prompt]=<grounding>An image of"

   # 일반 캡션
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/image.jpg"
   ```

   **Web UI 사용:**
   - Web UI 열기: http://localhost:8081
   - 이미지 업로드
   - 필요하면 `<grounding>An image of` 같은 Kosmos-2 프롬프트 입력
   - "Run Workflow" 클릭

## 컴포넌트 설명

- **모델**: [microsoft/kosmos-2-patch14-224](https://huggingface.co/microsoft/kosmos-2-patch14-224)
- **아키텍처**: `kosmos2` (영역 그라운딩이 가능한 멀티모달 LLM, CLIP 계열 ViT-L/14 인코더 + 언어 디코더)
- **파라미터**: ~1.6B
- **기능**: 그라운디드 캡셔닝, phrase grounding, referring expression 생성, Visual Question Answering
- **라이선스**: MIT

### 입력 파라미터

| 파라미터 | 타입 | 필수 | 설명 |
|----------|------|------|------|
| `image` | image | 예 | 입력 이미지 (JPEG, PNG 등) |
| `prompt` | text | 아니오 | Kosmos-2 프롬프트 (예: `<grounding>An image of`). 일반 캡셔닝은 비워 두세요 |

### 출력 형식

| 필드 | 타입 | 설명 |
|------|------|------|
| `generated` | text | Kosmos-2 출력. 정규화된 바운딩 박스를 담은 `<phrase>` / `<object>` 인라인 태그가 포함될 수 있음 |

## 팁

- **그라운디드 출력 문법**: `<grounding>` 접두사를 붙이면 `<phrase>a dog</phrase><object>...</object>` 같은 태그가 생성되며 `<object>`가 영역 id를 담습니다. 후처리에서 파싱해 박스로 변환하세요.
- **특정 구절 설명하기**: `<grounding><phrase>the dog</phrase>` 패턴을 사용하면 그 구절을 중심으로 설명/답변을 유도할 수 있습니다.
- **해상도**: 이 체크포인트는 patch14, 224x224 해상도입니다. 아주 작은 객체는 놓칠 수 있습니다.
- **비교**: BLIP-2나 GIT와 달리 Kosmos-2는 명시적 공간 참조를 생성하므로 후속 디텍션/UI 자동화 파이프라인의 프런트엔드로 적합합니다.

## 문제 해결

- **`<object>` 태그가 나오지 않음**: `<grounding>` 접두사를 생략했을 가능성이 큽니다. 프롬프트에 추가해 영역 출력을 활성화하세요.
- **첫 요청이 느림**: 최초 가중치 다운로드(~6GB)와 로드에 수 분이 걸립니다. 이후 실행은 캐시를 재사용합니다.
- **메모리 부족**: GPU에서 float16으로 추론하거나, 영역 그라운딩이 필요 없다면 BLIP-2 같은 더 가벼운 모델로 대체하세요.
