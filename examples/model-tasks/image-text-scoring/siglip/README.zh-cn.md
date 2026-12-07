# Image-Text Scoring 模型任务示例 (SigLIP)

本示例展示如何通过 model-compose 内置的 `image-text-scoring` 任务，使用本地 SigLIP 模型为图像与文本的匹配度打分。SigLIP 用成对 sigmoid 损失替代了 CLIP 的 softmax 对比损失，因此其余弦分数在成对判断上的校准更好。两个工作流覆盖全部模式：成对的 SigLIP 评分，以及可兼作零样本分类的广播排序。

## 概述

`image-text-scoring` 任务运行 SigLIP（或 CLIP）模型的前向过程，返回密集分数——余弦相似度、可选的 softmax 前 logit、可选的 softmax 概率——而不是嵌入。评分模式根据输入形状自动决定：

- `pairwise` — 1 张图像 × 1 条文本（或 N × N）。每对一个余弦。
- `texts_to_image` — 1 张图像 × N 条文本。每条文本一个余弦；softmax 对文本排序。
- `images_to_text` — N 张图像 × 1 条文本。每张图像一个余弦；softmax 对图像排序。

长度不匹配（例如 2 张图像 × 3 条文本）会抛出错误。

## 为何选择 SigLIP（而非 CLIP）

- **校准良好的成对分数**: SigLIP 的 sigmoid 损失把成对判断与批次内其它样本解耦，因此余弦直接对应"该图像与该文本是否匹配？"，而非"是否是本批中最佳匹配？"。
- **单对阈值稳定**: SigLIP 余弦接近 0 是一个有意义的决策边界——低质量的对明显低于 0，高质量的明显高于 0。而 CLIP 余弦集中在 0 附近，只能依赖 softmax 分离。
- **更高分辨率训练**: 本示例所用 base SigLIP 检查点使用 256 像素输入（`-384` 变体为 384 像素），通常比 CLIP ViT-B/32 的 224 像素输入更利于小目标识别。

当需要在不同图像间直接比较余弦的 CLIPScore 类门控与零样本分类时，SigLIP 是更稳健的默认选择。当你需要 OpenCLIP 检查点或 LAION 式训练流水线的生态时再选 CLIP。

## 准备

### 前置条件

- model-compose 已安装并在 PATH 中可用
- 具备运行 SigLIP 的足够系统资源（建议 8GB+ 内存，GPU 可选）
- 包含 `transformers` 和 `torch` 的 Python 环境（自动管理）

### 环境配置

1. 进入示例目录：
   ```bash
   cd examples/model-tasks/image-text-scoring/siglip
   ```

2. 无需额外环境配置——模型在首次运行时自动下载并缓存。

## 运行方式

1. **启动服务：**
   ```bash
   model-compose up
   ```

2. **工作流 1 — SigLIP 评分 (pairwise)：**

   **使用 API：**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{
       "workflow_id": "siglip-score",
       "input": {
         "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
         "text": "a photo of a cat"
       }
     }'
   ```

   **使用 CLI：**
   ```bash
   model-compose run siglip-score --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": "a photo of a cat"
   }'
   ```

   返回类似 `{"cosine": 0.12}` 的单个标量余弦。

3. **工作流 2 — 候选排序（broadcast）：**

   1 张图像 × 多条文本（文本排序）：
   ```bash
   model-compose run rank-candidates --input '{
     "image": "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
     "text": [
       "a photo of a cat",
       "a photo of a dog",
       "a photo of a car",
       "a photo of a bowl of fruit"
     ]
   }'
   ```

   返回每条文本的余弦列表以及文本轴的 softmax 概率。softmax 最高的文本即为模型的零样本标签。

   多张图像 × 1 条文本（图像排序）——同一工作流，只需翻转形状：
   ```bash
   model-compose run rank-candidates --input '{
     "image": [
       "https://images.unsplash.com/photo-1543852786-1cf6624b9987",
       "https://images.unsplash.com/photo-1518717758536-85ae29035b6d",
       "https://images.unsplash.com/photo-1552053831-71594a27632d"
     ],
     "text": "a photo of a cat"
   }'
   ```

   返回每张图像一个余弦和图像轴 softmax。

   **使用 Web UI：** 打开 http://localhost:8081，选择工作流并填入输入。

## 组件详情

### Image-Text Scoring 模型组件

- **类型**：使用 `image-text-scoring` 任务的 Model 组件
- **驱动**：`huggingface`
- **架构**：`siglip`
- **模型**：`google/siglip-base-patch16-256`
- **共享模型，两种动作**：
  - `score` — pairwise 形状；返回标量 `cosine`
  - `rank` — broadcast 形状；返回列表 `cosine` 和 softmax 概率

### 模型信息：SigLIP Base/16-256

- **开发方**：Google Research
- **骨干**：ViT-B/16 图像编码器 + 12 层文本 Transformer
- **损失**：Sigmoid 成对损失（区别于 CLIP 的 softmax 对比损失）
- **输入分辨率**：256 × 256
- **许可证**：Apache-2.0

## 工作流详情

### 工作流 1 — "SigLIP 评分 (pairwise)"

1 张图像 + 1 条文本 → 标量余弦。

#### 输入参数

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `image` | image | 是 | 单张图像（URL、路径或 base64） |
| `text` | text | 是 | 单条文本 |

#### 输出格式

| 字段 | 类型 | 描述 |
|------|------|------|
| `cosine` | number | 图像与文本的余弦相似度（−1 ~ 1）。 |

### 工作流 2 — "候选排序（broadcast）"

一侧多项的评分。任务根据输入长度自动选择 `texts_to_image` 或 `images_to_text`。

#### 输入参数

| 参数 | 类型 | 必填 | 描述 |
|------|------|------|------|
| `image` | image \| image[] | 是 | 1 张图像或图像列表。 |
| `text` | text \| text[] | 是 | 1 条文本或文本列表。必须恰好一侧长度为 1 才触发广播；长度相等则为 pairwise。 |

#### 输出格式

| 字段 | 类型 | 描述 |
|------|------|------|
| `cosine` | number[] | "多侧"每个候选一个余弦。 |
| `softmax` | number[] | "多侧"的 softmax 概率；概率最高的索引为排序第一。 |

#### 评分模式矩阵

| `image` 长度 | `text` 长度 | 模式 | 分数形状 |
|-------------|------------|------|---------|
| 1 | 1 | `pairwise` | 标量余弦 |
| N | N | `pairwise` | 每对一个余弦 |
| 1 | N (>1) | `texts_to_image` | 余弦列表 + 文本轴 softmax |
| N (>1) | 1 | `images_to_text` | 余弦列表 + 图像轴 softmax |
| N (>1) | M (>1), N ≠ M | 错误 | — |

## 系统要求

### 最低要求

- **内存**：8GB（建议 16GB+）
- **显存**：可选；4GB+ GPU 可显著加速批量评分
- **磁盘空间**：SigLIP Base/16-256 检查点约 800MB
- **CPU**：多核处理器（建议 4 核以上）
- **互联网**：首次下载模型时需要

### 性能说明

- 首次运行会下载模型（约 800MB）
- pairwise 工作流 CPU 推理即可满足；批量排序在 GPU 上收益更大
- 图像预处理（256×256 缩放）比 CLIP ViT-B/32 的 224×224 略重

## 自定义

### 使用更大的 SigLIP 检查点

以延迟与显存为代价换取更高精度：

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip-large-patch16-384   # 精度更高，速度更慢
```

### 切换到 SigLIP 2

SigLIP 2 属于同一架构系列，更换配置即可：

```yaml
components:
  - id: scorer
    type: model
    task: image-text-scoring
    driver: huggingface
    architecture: siglip
    model: google/siglip2-base-patch16-256
```

### 零样本分类提示模板

遵循 "a photo of a {label}" 模板的文本分数提升明显。SigLIP 对模板选择的鲁棒性略高于 CLIP，但同样的建议仍然适用。

### 返回原始 logit

SigLIP 的余弦范围比 CLIP 宽；softmax 前的 logit（余弦 × logit_scale + bias）更宽，更便于设阈值：

```yaml
params:
  return_logit: true
```

## 故障排查

### 常见问题

1. **长度不匹配错误** — 两个输入列表长度不同且都不为 1。要么对齐长度（pairwise），要么把一侧设为单元素。
2. **模型下载失败** — 检查网络连接和磁盘空间。
3. **余弦低于预期** — 自然图像下 SigLIP 余弦大致在 [−0.2, 0.5]，以 0 作为决策边界。不要套用 CLIP 的 0 附近分布。
4. **宽泛主题下 Softmax 很平** — 改用 "a photo of a {label}" 模板，或切换到 `-384` 或 `large` 检查点。

### 性能优化

- **GPU**：设置 `device: cuda:0`（Apple Silicon 上为 `mps`）可显著加快推理
- **批次大小**：huggingface 驱动自动批处理评分任务；把候选放在同一次调用，而不是拆成 N 次
- **模型大小**：Base/16-256 是延迟友好的默认；追求最高精度选 `large-patch16-384`

## 与 CLIP 的比较

| 特性 | SigLIP | CLIP |
|------|--------|------|
| 损失 | Sigmoid（成对） | Softmax（对比） |
| 原始余弦可解释性 | 成对已校准 | 仅在批次内相对有意义 |
| 阈值稳定性 | 稳定（约 0） | 不稳定（因图而异） |
| 适用场景 | CLIPScore 式门控、跨图像分数比较 | 生态兼容性、OpenCLIP 检查点 |

对单对质量门控和跨图像分数比较，SigLIP 是更稳健的默认。本仓库的 `clip` 示例保留 CLIP 以便兼容。
