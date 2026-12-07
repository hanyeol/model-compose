# 图像生成示例 (FLUX.2-dev)

本示例使用 Black Forest Labs 的 FLUX.2-dev,通过文本提示生成高保真图像,由 model-compose 内置的 image-generation 任务暴露。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 强烈建议使用至少 24GB 显存的 GPU (文本编码器会被 CPU 卸载)
- 具备 `black-forest-labs/FLUX.2-dev` 访问权限的 HuggingFace 令牌
- 首次下载模型 (~30GB) 需要网络连接

### 受限模型: HuggingFace 访问令牌

**FLUX.2-dev 为受限模型。** 运行本示例前请完成:

1. 访问 https://huggingface.co/black-forest-labs/FLUX.2-dev 并同意 FLUX.2-dev 非商业许可。
2. 在 https://huggingface.co/settings/tokens 创建一个具备受限模型读取权限的 HuggingFace 访问令牌。
3. 在运行 `model-compose` 的 shell 中导出它:
   ```bash
   export HF_TOKEN=hf_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

若未设置有效的 `HF_TOKEN`,首次下载权重会因 HuggingFace Hub 返回 401/403 而失败。

## 运行方式

1. 启动服务:
   ```bash
   HF_TOKEN=hf_xxx model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -H "Content-Type: application/json" \
     -d '{"input": {"prompt": "A quiet library at dusk, warm amber lamplight, cinematic composition"}}' \
     -o output.png
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 输入 `prompt`,可选设置 `seed`、`guidance_scale` 或尺寸
   - 点击 "Run Workflow" 获取 `.png` 文件

## 组件说明

- **模型**: [black-forest-labs/FLUX.2-dev](https://huggingface.co/black-forest-labs/FLUX.2-dev) (受限)
- **架构**: FLUX.2 (下一代 rectified-flow transformer) + 多层文本编码器
- **原生分辨率**: 1024x1024;1:1、4:3、3:2、16:9 均表现稳健
- **许可证**: FLUX.2 [dev] Non-Commercial License
- **推荐设置**: 推理 50 步,guidance 4.0,max sequence length 512

### 输入参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `prompt` | text | — | 描述目标图像的正向提示 |
| `width` | integer | 1024 | 输出图像宽度 (像素) |
| `height` | integer | 1024 | 输出图像高度 (像素) |
| `seed` | integer | (无) | 用于可复现的随机种子 |
| `inference_steps` | integer | 50 | 去噪步数 |
| `guidance_scale` | number | 4.0 | Classifier-free guidance scale |

## 提示

- **提示词风格**: FLUX.2 使用强大的多层文本编码器;长句、自然语言提示优于堆叠 tag。
- **显存规划**: 使用 `cpu_offload: [text_encoder]` 可在 1024x1024 下跑在 24GB 显卡上。进一步降低显存可切换到 `cpu_offload: model` (代价是延迟上升)。
- **更轻量档位**: 同家族开放权重、资源需求更低的变体见同级目录下的 `flux-2-klein/` 示例。
- **负面提示**: FLUX.2-dev 为蒸馏模型,会忽略负面提示;请以正向描述目标内容。

## 故障排查

- **下载模型时返回 HTTP 401/403**: `HF_TOKEN` 缺失或无效,或未在 HuggingFace 上同意许可。
- **内存不足**: 降低 `width`/`height`,切换到 `cpu_offload: model`,或添加 4-bit/8-bit 量化配置。
- **首次请求较慢**: 首次下载权重 (~30GB) 并构建 pipeline 需要几分钟,之后的请求会复用缓存。
