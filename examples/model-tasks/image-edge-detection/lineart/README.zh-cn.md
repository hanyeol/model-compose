# Lineart 边缘检测模型任务示例

此示例演示 model-compose 中使用 Lineart family 进行动漫/插画风格的线条提取。该工作流输出一张单通道线条图，适用于 ControlNet lineart 条件输入。

## 概述

Lineart 是出自 Anime2Sketch family 的 ResNet-9 U-Net generator，由 ControlNet 1.1 在 `lllyasviel/Annotators` 下分发。与 HED/PiDiNet 输出柔和的照片边缘不同，Lineart 被训练输出干净的插画风格笔触 — ControlNet 1.1 lineart 条件器正好需要这种风格。

选择 Lineart 而非本目录中的 HED 或 PiDiNet 兄弟示例的理由：

1. **插画风格笔触** — 清晰、连续的线条，而非柔和的渐变边缘
2. **预反转输出** — 深色背景上的亮线条，与 ControlNet 1.1 lineart 一致
3. **两种变体** — `realistic` 用于细致提取，`coarse` 用于简化草图

如需柔和的照片边缘，请改用 `hed` 或 `pidinet` 兄弟示例。

## 准备工作

### 前置条件

- 已安装 model-compose 并在 PATH 中可用
- 具有 torch、numpy、PIL 的 Python 环境（自动管理）
- 首次运行需要互联网访问（模型下载）

### 模型权重

| 变体         | 权重文件         | 大小    | 描述            |
|--------------|------------------|---------|-----------------|
| `realistic`  | `sk_model.pth`   | ~17 MB  | 细致线条提取    |
| `coarse`     | `sk_model2.pth`  | ~17 MB  | 简化线条        |

两个文件都来自 `lllyasviel/Annotators` 并缓存到标准 HuggingFace 缓存目录。驱动根据组件级 `variant:` 字段选择文件，因此 `model:` 下不需要 `filename`。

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

- **架构**：ResNet-9 U-Net generator（Anime2Sketch / Mukosame），ControlNet 1.1 lineart 使用
- **输入预处理**：`[-1, 1]` 范围的 RGB，默认输入大小 512
- **输出**：灰度线条图，已预反转为深色背景上的亮线条

## 自定义

### 切换变体

切换变体以获得更简单的草图风格线条：

```yaml
component:
  variant: coarse   # 加载 sk_model2.pth
```

### 反转输出

某些下游目标需要相反约定（亮色背景上的暗线）：

```yaml
action:
  image: ${input.image as image}
  invert: true
```

### 更改输入分辨率

默认大小为 512（模型原生）。提高以获得更细的线条，降低以加快速度：

```yaml
action:
  image: ${input.image as image}
  params:
    image_size: 768
```

### 接入 ControlNet 工作流

将 Lineart 链接到 ControlNet 1.1 lineart 生成器之前 — 默认工作流的 `image/base64` 输出已具有正确的方向和值范围。

## 故障排除

1. **线条看起来发白**：尝试 `variant: coarse` — realistic 变体可能产生在缩放后消失的极细笔触
2. **模型下载失败**：检查互联网连接和 HuggingFace 缓存权限
3. **下游约定不一致**：如果目标期望亮色背景上的暗线，添加 `invert: true`
