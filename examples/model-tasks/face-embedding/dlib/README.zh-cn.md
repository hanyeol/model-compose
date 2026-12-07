# Face Embedding 模型任务示例

本示例演示如何通过 model-compose 内置的 `face-embedding` 任务，使用 dlib 的 ResNet 识别模型提取人脸身份嵌入，为身份验证、聚类与相似度检索提供可直接使用的离线人脸向量。

## 概述

本工作流提供如下本地人脸嵌入提取：

1. **本地人脸嵌入模型**：在本地运行 dlib `dlib_face_recognition_resnet_model_v1`，无需调用外部 API
2. **身份向量**：对图像中的主要人脸输出 128 维 L2 归一化嵌入
3. **HOG + 关键点对齐**：使用 dlib 的 HOG 人脸检测器与 68 点 shape predictor 进行对齐后再嵌入
4. **下游友好**：输出嵌入可直接用于向量数据库或相似度度量（余弦、L2）
5. **自动模型管理**：首次运行时加载 dlib 关键点与识别权重

## 准备工作

### 前置条件

- 已安装 model-compose 并可从 PATH 中直接调用
- C++ 编译器工具链（dlib 会构建原生扩展）
- PATH 中可用的 CMake
- 包含 `dlib` 与 `Pillow` 的 Python 环境（首次运行自动安装）

### 模型准备

需要在工作目录下准备两个 dlib 模型文件（也可在 `landmark_predictor_path` / `recognition_model_path` 中改为绝对路径）：

```
shape_predictor_68_face_landmarks.dat
dlib_face_recognition_resnet_model_v1.dat
```

二者均由 dlib 官方发布（sourceforge / dlib.net）。若想使用更轻量的关键点模型，也可改用 5 点版本 `shape_predictor_5_face_landmarks.dat` —— 将 `landmark_type` 设为 `5_point` 并相应更新 `landmark_predictor_path`。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "face=@/path/to/face.jpg" \
     -F 'input={"face_image": "@face"}'
   ```

   **使用 Web UI：**
   - 打开 Web UI：http://localhost:8081
   - 上传含有人脸的 `face_image`
   - 点击 "Run Workflow" 按钮

   **使用 CLI：**
   ```bash
   model-compose run --input '{"face_image": "/path/to/face.jpg"}'
   ```

## 组件细节

### 人脸嵌入模型组件
- **类型**：`face-embedding` 任务的 Model 组件
- **系列**：`dlib`
- **模型**：
  - 关键点：`shape_predictor_68_face_landmarks.dat`
  - 识别：`dlib_face_recognition_resnet_model_v1.dat`
- **特性**：
  - 原生 HOG 人脸检测 + 68 点关键点对齐
  - 128 维身份嵌入
  - 默认启用 L2 归一化
  - 串行执行（`max_concurrent_count: 1`）以限制 CPU/内存

### 模型信息：dlib ResNet 人脸识别
- **开发者**：Davis King (dlib)
- **骨干**：ResNet-29（度量学习）
- **嵌入维度**：128
- **公开 LFW 准确率**：约 99.38%
- **许可证**：Boost Software License 1.0

#### 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `face_image` | image | 是 | - | 至少包含一张人脸的输入图像 |
| `upsampling` | int | 否 | 1 | HOG 检测前的金字塔上采样次数；对小脸提升 |
| `detection_threshold` | float | 否 | 0.0 | 最低 HOG 检测置信度（dlib 使用带符号得分；0 表示接受所有检测） |
| `num_jitters` | int | 否 | 1 | 编码时的重采样次数；越高越准越慢 |
| `landmark_type` | string | 否 | `68_point` | 关键点 predictor：`68_point` 或 `5_point` |
| `normalize_embeddings` | bool | 否 | true | 是否对输出嵌入进行 L2 归一化 |

#### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `embedding` | json (number[]) | 主要人脸的 128 维身份嵌入向量 |

## 故障排除

### 常见问题

1. **`dlib` 安装失败**：请确保已安装 CMake 与 C++ 编译器（macOS 用 `xcode-select --install`，Debian/Ubuntu 需 `build-essential` + `cmake`）
2. **未检测到人脸**：对小脸提高 `upsampling`；确保对象正面且清晰可见
3. **找不到模型文件**：将两个 `.dat` 文件置于工作目录，或在 `model-compose.yml` 中填写绝对路径
4. **编码较慢**：降低 `num_jitters`（默认 1）；每次 jitter 都是独立前向

### 相似度阈值

dlib 的标准身份阈值是归一化嵌入间的 **L2 距离 0.6**，对应余弦阈值：

- `cosine > 0.82`：同一人（高置信度）
- `cosine 0.70 – 0.82`：同一人（中置信度）
- `cosine < 0.70`：不同人

## 相关示例

- `face-embedding/insightface`：512 维嵌入的更重 ArcFace 骨干
- `face-embedding/facenet`：基于 VGGFace2 训练的 FaceNet / Inception-ResNet-v1
