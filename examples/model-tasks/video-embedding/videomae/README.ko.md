# VideoMAE 임베딩 예제

이 예제는 업로드된 비디오로부터 단일 비디오 레벨 임베딩을 생성합니다. 모델은 `MCG-NJU/videomae-base`이며 model-compose의 내장 `video-embedding` 태스크를 사용합니다. VideoMAE는 Kinetics에서 학습된 자기지도 masked autoencoder로, 인코더가 시각적 동작을 토큰별 밀집 표현으로 포착한 뒤 토큰 축을 평균해 768차원 벡터를 반환합니다.

## 개요

- **아키텍처**: `videomae` (튜브 마스킹 사전학습 기반 Vision Transformer)
- **모델**: [`MCG-NJU/videomae-base`](https://huggingface.co/MCG-NJU/videomae-base) (약 8700만 파라미터)
- **입력 프레임**: 16개, 224x224 (모델 기본값)
- **출력 벡터**: 768차원; `normalize: true` 설정 시 L2 정규화
- **라이선스**: CC-BY-NC-4.0 (비상업적)
- **적합한 용도**: 비디오 간 유사도 검색, 액션 클러스터링, 다운스트림 분류기의 특징 추출

> 자매 예제 X-CLIP과 달리 VideoMAE는 **텍스트 인코더와 정렬되어 있지 않습니다**. 임베딩을 "이 캡션에 맞는 비디오 찾기" 같은 제로샷 검색에 사용할 수 없으며, 그 용도라면 `xclip` 예제를 사용하세요.

## 준비사항

- model-compose가 설치되어 PATH에서 사용 가능
- ffmpeg가 설치되어 PATH에서 사용 가능
- 체크포인트에 약 400 MB 디스크, 4 GB 이상 RAM; GPU 선택
- 첫 실행 시 HuggingFace Hub에서 모델 다운로드

## 실행 방법

컨트롤러 시작:

```bash
model-compose up
```

HTTP로 비디오 임베딩:

```bash
curl -X POST http://localhost:8080/api/workflows/runs \
  -F "clip=@/path/to/video.mp4" \
  -F 'input={"video": "@clip"}'
```

또는 http://localhost:8081 의 Gradio UI를 열어 비디오를 업로드하세요.

## 워크플로우

| 파라미터 | 타입 | 필수 | 기본값 | 설명 |
|---------|------|------|--------|------|
| `video` | video (파일) | 예 | - | 입력 비디오 |
| `frame_interval` | number | 아니오 | 8 | 추출 시 소스 프레임 N개마다 1장 샘플 |
| `max_frame_count` | number | 아니오 | 32 | 임베더가 16프레임으로 재샘플링하기 전 최대 프레임 수 |

출력:

| 필드 | 타입 | 설명 |
|------|------|------|
| `embedding` | number[] | 768차원 벡터 (`normalize: true`일 때 L2 정규화) |

## 팁

- VideoMAE-base는 클립당 16프레임을 기대합니다. 임베더는 ffmpeg가 넘긴 프레임을 균일하게 재샘플링합니다. 16장 미만만 추출돼도 동작하지만, 부족분은 복제됩니다.
- 더 높은 품질의 특징이 필요하면 `model:`을 `MCG-NJU/videomae-large` (약 3억 500만 파라미터)나 `MCG-NJU/videomae-base-finetuned-kinetics` 같은 Kinetics-400 파인튜닝 변형으로 교체하세요. 파인튜닝 모델은 재구성이 아닌 클래스 분리에 유리한 임베딩 기하가 됩니다.
- 기본 체크포인트는 사전학습만 된 모델(분류 헤드 없음)로, 다운스트림 헤드를 직접 학습하거나 순수 유사도 검색을 할 때 적합합니다.
- VideoMAE 라이선스는 **비상업적**입니다. 상업적 배포 전 모델 카드를 반드시 확인하세요.
