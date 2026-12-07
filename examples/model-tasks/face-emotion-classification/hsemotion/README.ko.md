# Face Emotion Classification (HSEmotion) 예제

이 예제는 HSEmotion ONNX 모델(AffectNet-8 로 학습된 EfficientNet-B0)을 사용하여 얼굴 크롭의 지배적 표정을 분류하는 방법을 보여줍니다. model-compose 의 `face-emotion-classification` task `custom` 드라이버(`family: hsemotion`) 로 노출됩니다.

## 개요

1. **ONNX 하드웨어 가속**: `onnxruntime` 으로 HSEmotion 을 실행하며 CoreML / CUDA / DirectML / CPU provider 를 자동 선택
2. **torch 비의존**: `hsemotion` family 드라이버는 `onnxruntime` + `numpy` 만 설치
3. **AffectNet-8 레이블**: Anger, Contempt, Disgust, Fear, Happiness, Neutral, Sadness, Surprise — 드라이버가 인덱스 순서를 레이블과 매핑
4. **단일 파일 다운로드**: ONNX 파일을 HSEmotion 저자의 GitHub 저장소에서 한 번 받아 모델 캐시 디렉토리에 저장
5. **softmax 는 드라이버가 적용**: ONNX 그래프는 raw logits 를 뱉고, 드라이버가 softmax 를 적용하여 확률을 생성

## 입력 조건

HSEmotion 은 **타이트하게 크롭된 얼굴** 을 기대합니다(네이티브 입력은 224×224 이지만 드라이버가 자동 리사이즈). 전체 장면을 처리하려면 face-detection 컴포넌트를 먼저 체이닝하여 각 검출된 크롭을 넘기세요.

## 준비사항

### 필수 요구사항

- PATH 에 model-compose 설치
- EfficientNet-B0 실행을 위한 RAM (모델 자체는 ~16 MB)
- 플랫폼에 맞는 `onnxruntime` wheel (자동 관리)

### 환경 구성

예제 디렉토리로 이동:
```bash
cd examples/model-tasks/face-emotion-classification/hsemotion
```

최초 실행 시 YAML 설정대로 `enet_b0_8_best_afew.onnx`(~16 MB)를 `./models/` 로 다운로드 — 추가 설정 불필요.

## 실행 방법

```bash
model-compose up
```

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "image=@/path/to/your/face-crop.jpg"
```

Web UI: http://localhost:8081

## 컴포넌트 세부사항

- **유형**: `face-emotion-classification` task, `custom` driver, `hsemotion` family 를 사용하는 Model 컴포넌트
- **모델**: `enet_b0_8_best_afew.onnx` (HSEmotion EfficientNet-B0, AFEW/AffectNet-8), ~16 MB
- **소스**: https://github.com/HSE-asavchenko/face-emotion-recognition (Apache-2.0)
- **입력**: 224×224 BILINEAR 리사이즈된 얼굴 크롭 + ImageNet mean/std 정규화
- **출력**: AffectNet-8 label + label_id, `return_probabilities: true` 시 클래스별 확률

## 출력 형식

```json
{
  "label": "Happiness",
  "label_id": 4,
  "probabilities": [0.01, 0.02, 0.00, 0.01, 0.92, 0.02, 0.01, 0.01]
}
```

| 필드 | 유형 | 설명 |
|---|---|---|
| `label` | string | AffectNet-8 중 하나: Anger / Contempt / Disgust / Fear / Happiness / Neutral / Sadness / Surprise |
| `label_id` | int | AffectNet-8 레이블 리스트의 인덱스 (0..7) |
| `probabilities` | number[8] | 레이블 리스트와 정렬된 softmax 확률; `return_probabilities: true` 일 때만 포함 |

## 문제 해결

- **모델 다운로드 실패**: 호스트에서 GitHub 접근 가능 여부 확인. raw 에셋 URL 은 바이너리 파일 접근을 위해 `?raw=true` 필요.
- **전체 장면에서 정확도 낮음**: face detector 를 앞에 체이닝. HSEmotion 은 타이트하게 크롭된 얼굴을 가정.
- **CPU 사용량 과다**: 모델 로드 시 debug 로그의 `HSEmotion providers: ...` 를 확인해 CoreML / CUDA provider 가 선택됐는지 검증.
