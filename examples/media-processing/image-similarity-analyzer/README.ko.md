# Image Similarity Analyzer 예제

`image-similarity-analyzer` 컴포넌트로 현재 이미지를 레퍼런스 이미지와 **영역별로** 비교해 **형태**(검출된 파트끼리의 IoU)와 **색**(대응 픽셀의 CIE ΔE) 점수를 내는 방법을 보여주는 예제입니다.

## 개요

이 컴포넌트는 LPIPS·SSIM·CLIP-image-sim 같은 스칼라 유사도가 아니라 **구조화된 영역별 리포트**를 반환합니다. 각 영역마다 bounding box, 형태/색 서브 스코어, 두 점수의 최솟값(최종 region score), 어디가 어긋났는지 설명하는 advice, 그리고 선택적으로 픽셀 단위의 색차 hotspot 목록을 내보냅니다. 두 이미지의 depth map 쌍을 같이 주면 영역별 depth 편차가 추가되고, `return_chart` 를 켜면 시각 검토용 PIL 오버레이 이미지까지 붙습니다. 이미지 생성·3D 렌더링·수작업 리터칭 루프에서 "얼마나 닮았나"가 아니라 "어느 부분이 어긋났나"를 AI가 직접 보게 하려는 용도입니다.

제공하는 워크플로우는 6개:

1. **자동 영역 비교**: 레퍼런스를 색 기준으로 자동 세그먼트한 뒤 각 영역을 현재 이미지와 대조합니다.
2. **Hotspot 포함 비교**: 위와 동일 + 영역 경계와 무관하게 픽셀 색차가 큰 덩어리들을 순위로 뽑아 줍니다. 영역을 넘어 드리프트하거나 파트가 추가/누락된 경우에 유용합니다.
3. **전역 정렬 후 비교**: 두 이미지 사이의 전역 scale/shift를 검출해 현재 이미지를 레퍼런스에 맞춰 warp한 뒤 채점합니다. 카메라나 캔버스가 조금 틀어져도 형태 점수가 떨어지는 현상을 막습니다.
4. **수동 영역 비교**: 사용자가 지정한 polygon 내부만 채점합니다. 선택적으로 "파트" 색과 배경 색을 구분해 예: 피부 위의 머리카락만 분리해 측정할 수 있습니다.
5. **영역별 Depth 편차 포함 비교**: `depth-estimation` 잡 두 개(각 이미지마다)를 분석기에 파이프로 연결합니다. 스케일 정렬 후 각 자동 영역에 `depth_offset` %가 붙어 레퍼런스 대비 **앞으로 튀어나왔는지(+)** **뒤로 들어갔는지(-)** 를 알려줍니다. 정면에서 보기엔 OK인 납작한 3D 렌더를 잡아내는 용도.
6. **Chart 오버레이 포함 비교**: 전체 스택을 실행하고 PIL 차트 3장을 결과에 붙여 줍니다 — 점수 지도(녹색=합격, 빨강=실패), hotspot 히트맵, depth 히트맵(빨강=앞, 파랑=뒤). AI 프롬프트에 시각 증거로 첨부하거나 드리프트를 한눈에 확인할 때 유용합니다.

## 점수 정의

- **Shape score** = 레퍼런스 파트와 검출된 이미지 파트의 intersection-over-union을 0-100으로 환산.
- **Color score** = 100 - 4 × (겹친 픽셀의 평균 ΔE). 0에서 clipping.
- **Region score** = `min(shape, color)`. `goal_score`(기본 90) 이상이면 해당 영역이 합격(passed).
- **Overall score** = 영역 점수를 면적의 제곱근으로 가중평균. 평평한 배경은 가능한 한 제외해 전체 점수를 부풀리지 않도록 합니다.

90은 작업용 임계값일 뿐 절대 기준이 아닙니다. 콘텐츠에 맞춰 `goal_score`를 조정하고 "passed"를 재해석해 쓰세요.

## 준비

### 필수 조건

- PATH에 model-compose 설치

분석기 native 드라이버는 `numpy`와 `Pillow`만 사용합니다. depth가 들어가는 두 워크플로우(`compare-with-depth`, `compare-to-charts`)는 첫 실행 시 depth 추정용으로 `depth-anything/Depth-Anything-V2-Small-hf` (~100 MB)를 추가로 받아옵니다.

### 세팅

예제 디렉터리로 이동:
```bash
cd examples/media-processing/image-similarity-analyzer
```

## 실행 방법

1. **서비스 시작:**
   ```bash
   model-compose up
   ```

   다음이 뜹니다:
   - API 엔드포인트: http://localhost:8080/api
   - Web UI: http://localhost:8081

2. **API 호출 (auto-compare):**
   ```bash
   curl -X POST http://localhost:8080/api/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "auto-compare",
       "input": {
         "image": "https://example.com/current.png",
         "reference": "https://example.com/reference.png",
         "goal_score": 90
       }
     }'
   ```

## 출력 형태

한 번 호출하면:
```json
{
  "overall_score": 77.4,
  "goal_score": 90,
  "width": 1280,
  "height": 720,
  "regions": [
    {
      "name": "bottom-center brown",
      "bounding_box": {"x": 294, "y": 1222, "width": 108, "height": 60},
      "area": 12345,
      "area_ratio": 0.022,
      "shape_score": 41.0,
      "color_score": 67.0,
      "score": 41.0,
      "point": {"x": 350, "y": 1252},
      "advice": ["right edge is 3px right", "too bright (+2.1)"],
      "color_offset": {"light": 2.1, "red": -0.3, "yellow": 1.4},
      "edge_offset":  {"left": -1.0, "right": 3.0, "top": 0.0, "bottom": 2.0},
      "is_plain_background": false,
      "passed": false
    }
  ]
}
```

`return_hotspots: true` 를 주면 `hotspots` 배열이 누적 ΔE 기준으로 내림차순 정렬되어 함께 반환됩니다. `align: true` 를 주면 검출된 scale/shift와 "유의미한 드리프트" 임계값 초과 여부(`off_limit`)가 담긴 `alignment` 블록이 붙습니다. `return_mask: true` 를 주면 각 영역의 레퍼런스 파트 마스크(PIL L-mode)가 함께 들어갑니다. 검출된 이미지 파트 마스크도 있으면 `aligned_mask` 로 붙습니다.

`image_depth` 와 `reference_depth` 를 같이 주면 조건을 만족하는 영역마다 `depth_offset` (레퍼런스 depth range 대비 %, +는 앞, −는 뒤)이 붙고 최상위에 `depth_mean_abs_offset` 이 추가됩니다. `compare-with-depth` 워크플로우가 `depth-estimation` 잡 두 개를 앞에 엮어 두기 때문에 사용자는 RGB 쌍만 넘기면 됩니다:

```bash
curl -X POST http://localhost:8080/api/runs \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_id": "compare-with-depth",
    "input": {
      "image": "https://example.com/current.png",
      "reference": "https://example.com/reference.png"
    }
  }'
```

`return_chart: true` (즉 `compare-to-charts` 워크플로우)를 쓰면 결과에 최대 1500 px 너비의 PIL `RGB` 차트 이미지가 붙습니다:

- `chart` — 레퍼런스 | 현재 | 영역별 점수 오버레이(영역 위에 점수 숫자).
- `hotspot_chart` — `return_hotspots` 를 같이 켰을 때만. ΔE 히트맵 + 순위 박스.
- `depth_chart` — depth map이 제공됐을 때만. 픽셀 단위 depth 편차 히트맵 + 영역별 `±N%` 레이블.

이후 잡에서 `as image;base64` / `as image;data-uri` 로 직렬화해 쓰거나, VLM 프롬프트에 그대로 넣어 "빨간 부분 다시 그려줘" 식의 지시로 활용하세요.

## 주의

- `regions` 를 지정한 경우 **두 이미지는 같은 크기여야 합니다**. 레퍼런스 좌표계의 polygon은 현재 이미지 캔버스가 다르면 의미가 없습니다.
- 자동 영역은 **레퍼런스**에서 색 기반 superpixel로 만들어집니다. 현재 이미지의 픽셀은 각 레퍼런스 영역에 색+위치 기준으로 붙입니다. 따라서 큰 카메라 이동은 파트 자체가 맞아도 형태 점수를 낮춥니다. `align: true` 를 켜거나, 카메라 드리프트가 파트 드리프트와 함께 측정되는 것을 감수하세요.
- 수동 영역에서 `part_colors` 가 비어 있으면 shape score는 계산되지 않습니다. 이때 region score는 color score와 같습니다.

## 출처

채점 알고리즘은 [paseriINU/reference-score](https://github.com/paseriINU/reference-score) (MIT)의 포팅입니다. 원본과 같은 점수가 나오도록 수식을 그대로 옮겼습니다.
