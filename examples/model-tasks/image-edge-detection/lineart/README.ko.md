# Lineart Edge Detection Model Task 예제

이 예제는 model-compose에서 Lineart family를 사용한 애니메이션/일러스트 스타일 line 추출을 보여줍니다. 워크플로우는 ControlNet lineart 조건 입력에 적합한 단일 채널 line map을 출력합니다.

## 개요

Lineart는 Anime2Sketch family 출신 ResNet-9 U-Net generator이며 ControlNet 1.1에서 `lllyasviel/Annotators`로 배포됩니다. 부드러운 사진 edge를 출력하는 HED/PiDiNet과 달리 Lineart는 깔끔한 일러스트 스타일 스트로크를 출력하도록 학습되어 있으며 — ControlNet 1.1 lineart 조건기는 정확히 이 스타일을 기대합니다.

이 폴더의 HED 또는 PiDiNet 형제 예제 대신 Lineart를 선택하는 이유:

1. **일러스트 스타일 스트로크** — 부드러운 그라디언트 edge 대신 선명하고 연속적인 line
2. **사전 반전된 출력** — 어두운 배경 위 밝은 line, ControlNet 1.1 lineart에 일치
3. **두 가지 variant** — `realistic`은 상세 추출, `coarse`는 단순화된 스케치

부드러운 사진 edge가 필요하면 `hed` 또는 `pidinet` 형제 예제를 사용하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- torch, numpy, PIL이 포함된 Python 환경 (자동 관리)
- 첫 실행 시 인터넷 접근 (모델 다운로드)

### 모델 가중치

| Variant      | 가중치 파일      | 크기    | 설명                   |
|--------------|------------------|---------|------------------------|
| `realistic`  | `sk_model.pth`   | ~17 MB  | 상세 line 추출         |
| `coarse`     | `sk_model2.pth`  | ~17 MB  | 단순화된 line          |

두 파일 모두 `lllyasviel/Annotators`에서 가져오며 표준 HuggingFace 캐시 디렉토리에 저장됩니다. 드라이버는 컴포넌트 레벨의 `variant:` 필드로 파일을 선택하므로 `model:`의 `filename`은 필요하지 않습니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/input-image.jpg"
   ```

   **Web UI 사용:**
   - http://localhost:8081 열기
   - 이미지 업로드
   - "Run Workflow" 클릭

   **CLI 사용:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## 컴포넌트 상세

- **아키텍처**: ResNet-9 U-Net generator (Anime2Sketch / Mukosame), ControlNet 1.1 lineart에서 사용
- **입력 전처리**: `[-1, 1]` 범위의 RGB, 기본 입력 크기 512
- **출력**: Grayscale line map, 어두운 배경 위 밝은 line으로 사전 반전됨

## 커스터마이징

### Variant 전환

더 단순한 스케치 스타일 line을 위해 variant를 바꾸세요:

```yaml
component:
  variant: coarse   # sk_model2.pth를 로드
```

### 출력 반전

일부 다운스트림 대상은 반대 규약(밝은 배경 위 어두운 line)을 기대합니다:

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### 입력 해상도 변경

기본 크기는 512 (모델 native)입니다. 더 가는 line은 올리고, 속도를 위해 낮추세요:

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### ControlNet 워크플로우에 연결

Lineart를 ControlNet 1.1 lineart generator 앞에 연결하세요 — 기본 워크플로우의 `image/base64` 출력은 이미 올바른 방향과 값 범위를 가지고 있습니다.

## 문제 해결

1. **Line이 흐리게 보임**: `variant: coarse` 시도 — realistic variant는 리사이즈 후 사라질 정도로 매우 얇은 스트로크를 만들 수 있음
2. **모델 다운로드 실패**: 인터넷 연결과 HuggingFace 캐시 권한 확인
3. **다운스트림 규약 불일치**: 대상이 밝은 배경 위 어두운 line을 기대하면 `invert: true` 추가
