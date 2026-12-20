# `face-embedding`

Face embeddings turn an aligned face crop into a fixed-dimensional identity vector for recognition / clustering. Pick `insightface` for the best accuracy and alignment-included pipeline, `dlib` for a pure-CPU setup with no external ONNX runtime, and `facenet` for the classic InceptionResnetV1 baseline.

### InsightFace

Uses the same antelopev2 pack as `face-detection`; produces a 512-D ArcFace embedding after SCRFD-based alignment.

- **Checkpoints**: `antelopev2` bundle (auto-downloaded and extracted on first run)
- **Format / Driver**: `onnx` / `custom` (`insightface`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: ~1 GB CPU for the full antelopev2 bundle.
- **License**: MIT.
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-embedding
    driver: custom
    family: insightface
    model:
      provider: local
      path: ./models/antelopev2
      url: https://github.com/deepinsight/insightface/releases/download/v0.7/antelopev2.zip
      bundled: true
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.face_image as image}
  ```

### dlib

dlib's ResNet face recognition model — HOG detector + 5/68-point shape predictor + the 128-D `dlib_face_recognition_resnet_model_v1` embedding. All weights are fetched on first run and cached locally.

- **Checkpoints**: `dlib_face_recognition_resnet_model_v1.dat` (+ `shape_predictor_68_face_landmarks.dat`)
- **Format / Driver**: `dat` / `custom` (`dlib`)
- **Devices**: CPU
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — under 100 MB CPU.
- **License**: Boost-1.0 (dlib).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-embedding
    driver: custom
    family: dlib
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.face_image as image}
      landmark_predictor_path: shape_predictor_68_face_landmarks.dat
      recognition_model_path: dlib_face_recognition_resnet_model_v1.dat
  ```

### FaceNet (facenet-pytorch)

`facenet-pytorch`'s InceptionResnetV1 pretrained on VGGFace2 (or CASIA-WebFace). Produces a 512-D embedding; weights are fetched by the `facenet-pytorch` package on first use.

- **Checkpoints**: `vggface2` (default) or `casia-webface` pretraining tag
- **Format / Driver**: `pt` / `custom` (`facenet`)
- **Devices**: CPU / CUDA (RTX 4090)
- **Runtime**: `native` (default) — no virtualenv required.
- **Demands (estimated)**: small — ~90 MB for the 23 M-parameter InceptionResnetV1.
- **License**: MIT (facenet-pytorch).
- **YAML snippet**:
  ```yaml
  component:
    type: model
    task: face-embedding
    driver: custom
    family: facenet
    version: vggface2
    device: cpu
    max_concurrent_count: 1
    action:
      image: ${input.face_image as image}
  ```
