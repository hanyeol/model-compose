# PiDiNet 边缘检测模型任务示例

此示例演示 model-compose 中使用 PiDiNet（Pixel Difference Network）family 进行基于模型的软边缘检测。该工作流输出一张单通道边缘图，适用于图像/视频生成的 ControlNet softedge 条件输入。

## 概述

PiDiNet 是 Su et al. 在 ICCV 2021 上提出的紧凑型边缘检测器。ControlNet 将其以 "Table 5" 变体在 `lllyasviel/Annotators` 仓库中分发，并与 HED 可互换用于 softedge 条件输入。

选择 PiDiNet 而非本目录中的 HED 或 Lineart 兄弟示例的理由：

1. **权重极小**（~2 MB）— HED 约 ~56 MB，Lineart 约 ~17 MB
2. **CPU 上也快** — GPU 显存紧张时的可靠替代
3. **输出约定与 HED 一致** — 深色背景上的亮像素 = 边缘
4. **无需训练专用预处理** — `[0, 1]` 范围的 RGB

如需动漫风格线条提取，请使用 `lineart` 兄弟示例。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 torch、numpy、PIL 的 Python 环境（自动管理）
- 首次运行需要互联网访问（模型下载）

### 模型权重

| 文件                  | 大小  | 来源                    |
|-----------------------|-------|-------------------------|
| `table5_pidinet.pth`  | ~2 MB | `lllyasviel/Annotators` |

检查点缓存到标准 HuggingFace 缓存目录，后续运行复用。

## 如何运行

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **运行工作流：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "image=@/path/to/your/input-image.jpg"
   ```

   **使用 Web UI：**
   - 打开 http://localhost:8081
   - 上传图像
   - 点击 "Run Workflow"

   **使用 CLI：**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## 组件详情

- **架构**：Pixel-difference convolution network（Su et al., ICCV 2021），`lllyasviel/Annotators` 使用的 Table 5 变体
- **输入预处理**：RGB，归一化到 `[0, 1]`，默认输入大小 512
- **输出**：灰度边缘图，深色背景上的亮像素

## 自定义

### 反转输出

当下游 ControlNet 需要亮色背景上的暗线时，翻转约定：

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### 安全模式

抑制在 ControlNet 下常常成为伪造背景纹理的弱边缘：

```yaml
action:
  image: ${input.image as image}
  params:
    use_safe_mode: true
```

### 更改输入分辨率

默认大小为 512（模型原生）。提高以获得更清晰细节，降低以加快速度：

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### 接入 ControlNet 工作流

将 PiDiNet 作为前处理器链接到基于 ControlNet 的生成器 — 默认工作流的 `image/base64` 输出已可直接作为 ControlNet 的输入。

## 故障排除

1. **平坦或噪点输出**：启用 `use_safe_mode: true` 或提高 `image_size`
2. **模型下载失败**：检查互联网连接和 HuggingFace 缓存权限
3. **下游约定不一致**：如果 ControlNet 变体期望亮色背景上的暗边缘，添加 `invert: true`
