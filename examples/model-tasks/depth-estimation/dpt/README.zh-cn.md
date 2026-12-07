# 深度估计示例 (DPT-Large)

本示例使用 Intel 的 DPT-Large (Dense Prediction Transformer) 从输入图像生成单目深度图,由 model-compose 内置的 depth-estimation 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 运行 DPT-Large 的足够资源 (建议 8GB 以上 RAM,推荐 GPU)
- 首次下载模型 (~1.4GB) 需要网络连接

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/your/input-image.jpg" \
     -o depth.png
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传输入图像
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/your/input-image.jpg"}'
   ```

## 组件说明

- **模型**: [Intel/dpt-large](https://huggingface.co/Intel/dpt-large)
- **架构**: `dpt` (Dense Prediction Transformer, ViT-Large 骨干 + DPT 头部,~343M 参数)
- **思路**: 基于 Transformer 的单目深度估计,在 MIX-6 (140 万张图像) 上训练
- **输出**: 单通道相对深度图,默认近处更亮
- **许可证**: Apache-2.0

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | 输入 RGB 图像 (JPEG、PNG 等) |

### 输出

灰度深度图图像。若要用于约定"远处更亮"的 ControlNet depth 模型,请在组件 action 中设置 `invert: true` 来反转深度极性。

## 提示

- **ControlNet depth**: 默认输出 (近处更亮) 与大多数 Stable Diffusion ControlNet depth 模型使用 `invert: false` 匹配;仅当目标模型采用相反约定时才翻转该标志。
- **更小变体**: 显存紧张时可使用 `Intel/dpt-hybrid-midas` (混合 DPT 骨干)。
- **较新替代**: 若需更锐利的边界和更强的零样本泛化,可参考同级目录下的 Depth Anything V2 示例。
- **分辨率**: DPT-Large 会在内部将输入缩放到 384x384;传入超大图像只会浪费带宽,不会提升输出质量。

## 故障排查

- **深度平坦或发灰**: 请确认输入是自然 RGB 照片;DPT 对纯线稿或极端风格化图像表现较差。
- **首次请求较慢**: 首次下载权重 (~1.4GB) 并加载约需一分钟,之后的请求会复用缓存。
- **内存不足**: 改用混合变体 (`Intel/dpt-hybrid-midas`),或移除 GPU 选择在 CPU 上运行。
