# PiDiNet Edge Detection Model Task 예제

이 예제는 model-compose에서 PiDiNet(Pixel Difference Network) family를 사용한 모델 기반 soft-edge 검출을 보여줍니다. 워크플로우는 이미지/비디오 생성용 ControlNet softedge 조건 입력에 적합한 단일 채널 edge map을 출력합니다.

## 개요

PiDiNet은 Su et al.이 ICCV 2021에서 발표한 컴팩트한 edge detector입니다. ControlNet은 `lllyasviel/Annotators` 저장소에서 "Table 5" variant로 배포하며 softedge 조건 입력에 HED와 상호 호환으로 사용합니다.

이 폴더의 HED 또는 Lineart 형제 예제 대신 PiDiNet을 선택하는 이유:

1. **매우 작은 가중치** (~2 MB) — HED는 ~56 MB, Lineart는 ~17 MB
2. **CPU에서도 빠름** — GPU VRAM이 부족할 때 신뢰할 수 있는 대안
3. **HED와 동일한 출력 규약** — 어두운 배경 위 밝은 픽셀 = edge
4. **학습 전용 전처리 불필요** — `[0, 1]` 범위의 RGB

애니메이션 스타일 line 추출이 필요하다면 `lineart` 형제 예제를 사용하세요.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능
- torch, numpy, PIL이 포함된 Python 환경 (자동 관리)
- 첫 실행 시 인터넷 접근 (모델 다운로드)

### 모델 가중치

| 파일                  | 크기  | 출처                    |
|-----------------------|-------|-------------------------|
| `table5_pidinet.pth`  | ~2 MB | `lllyasviel/Annotators` |

체크포인트는 표준 HuggingFace 캐시 디렉토리에 저장되며 이후 실행에서 재사용됩니다.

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

- **아키텍처**: Pixel-difference convolution network (Su et al., ICCV 2021), `lllyasviel/Annotators`가 사용하는 Table 5 variant
- **입력 전처리**: RGB, `[0, 1]`로 정규화, 기본 입력 크기 512
- **출력**: Grayscale edge map, 어두운 배경 위 밝은 픽셀

## 커스터마이징

### 출력 반전

다운스트림 ControlNet이 밝은 배경 위 어두운 line을 기대할 때 규약을 뒤집으세요:

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### Safe Mode

ControlNet에서 흔히 가짜 배경 텍스처가 되는 약한 edge를 억제합니다:

```yaml
action:
  image: ${input.image as image}
  params:
    use_safe_mode: true
```

### 입력 해상도 변경

기본 크기는 512 (모델 native)입니다. 더 선명한 디테일은 올리고, 속도를 위해 낮추세요:

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### ControlNet 워크플로우에 연결

PiDiNet을 ControlNet 기반 생성기의 전처리기로 연결하세요 — 기본 워크플로우의 `image/base64` 출력은 이미 ControlNet에 그대로 사용할 수 있습니다.

## 문제 해결

1. **평평하거나 노이즈 많은 출력**: `use_safe_mode: true` 활성화 또는 `image_size` 증가
2. **모델 다운로드 실패**: 인터넷 연결과 HuggingFace 캐시 권한 확인
3. **다운스트림 규약 불일치**: ControlNet variant이 밝은 배경 위 어두운 edge를 기대하면 `invert: true` 추가
