# Model 3D Loader (Native) 예제

이 예제는 3D 모델 파일을 파이프라인에 `Model3DStreamResource`로 로드하며, 소스 포맷을 그대로 보존합니다.

## 개요

`model-3d-loader`는 3D 자산의 파이프라인 진입점으로, PDF의 `document-loader`, 자막의 `subtitle-loader`, MIDI/MusicXML의 `music-score-loader`와 같은 계열입니다. 로더는 소스(경로, URL, 업로드 스트림, raw 바이트)를 `Model3DStreamResource`로 해석해 내보내며, 리소스에는 소스의 원본 포맷이 그대로 태깅됩니다. **재인코딩은 하지 않습니다.** 포맷 변환이 필요하면 뒤에 `model-3d-converter`를 체인으로 연결하세요.

이 컴포넌트는 다음 상황에서 사용합니다:

1. **AI 파이프라인에 공급**: 중간에 손실 변환 없이 3D 자산을 다운스트림에 전달합니다.
2. **다양한 소스 수용**: 로컬 경로, 원격 URL, multipart 업로드, raw 바이트 페이로드를 하나의 통일된 리소스 형태로 해석합니다.
3. **데이터셋 결합**: `source`에 자산 경로 리스트를 지정하면 리소스 리스트를 배치로 돌려받습니다.

## 준비사항

### 필수 요구사항

- model-compose가 설치되어 PATH에서 사용 가능.
- 외부 라이브러리 불필요 — 로더는 자산을 파싱하거나 재인코딩하지 않습니다.
- GPU 불필요.

### 드라이버

네이티브 드라이버는 소스를 `Model3DStreamResource`로 해석하며, 포맷 태그는 소스의 확장자에서 가져옵니다. 들어온 파일은 바이트 그대로 전달되며, 어떤 포맷을 읽을 수 있을지는 다운스트림 컴포넌트가 결정합니다.

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

2. **워크플로우 실행:**

   **API 사용:**
   ```bash
   # 사용자가 올린 파일을 그대로 로드 — 출력은 소스 포맷 유지
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.obj" \
     -F 'input={"file": "@file"}' \
     -o output.obj

   # 확장자가 없는 스트림의 경우 — `format`을 입력 힌트로 제공
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "file=@/path/to/model.bin" \
     -F 'input={"file": "@file", "format": "glb"}' \
     -o output.glb
   ```

   **웹 UI 사용:**
   - http://localhost:8081 열기
   - 3D 모델 파일 업로드
   - "Run Workflow" 클릭

## 설정 레퍼런스

### 컴포넌트 필드

| 필드     | 설명                                                                 | 기본값   |
|----------|----------------------------------------------------------------------|----------|
| `type`   | `model-3d-loader` 고정.                                              | —        |
| `driver` | `native` 지정 (또는 생략 — `native`가 기본 드라이버).                | `native` |

### Action 필드

| 필드         | 설명                                                                                                     | 기본값 |
|--------------|----------------------------------------------------------------------------------------------------------|--------|
| `source`     | 3D 모델 소스 (경로, URL, 업로드 스트림, raw 바이트). 리스트는 배치 처리.                                 | —      |
| `format`     | 소스 스트림에 확장자가 없을 때 쓰는 선택적 입력 포맷 힌트. 로더는 변환하지 않습니다.                     | —      |
| `batch_size` | 입력이 리스트일 때 배치당 처리할 소스 수.                                                                | `1`    |

## 참고

- **재인코딩 없음**: 로더는 자산의 바이트를 변환하지 않습니다. 반환되는 리소스의 `format` 태그는 감지된 소스 확장자이며, 확장자가 없을 때만 `format` 힌트가 사용됩니다.
- **포맷 변환**: 포맷을 바꾸려면 뒤에 `model-3d-converter`를 체인으로 연결하세요 (`glb` ↔ `obj`, STEP → mesh, LAS ↔ E57 등).
- **체이닝 예시**: `model-3d-loader` → `model-3d-converter` (포맷 변환) → `model-3d-renderer` (이미지 프리뷰)는 사용자가 올린 3D 자산을 미리볼 때 흔한 파이프라인입니다.
