# GUI Agent 示例 (UI-TARS 1.5 7B)

本示例运行字节跳动的 `ByteDance-Seed/UI-TARS-1.5-7B` — 一款专为 GUI 自动化和"计算机操作"类代理任务设计的视觉-语言模型。模型接收一张屏幕截图加上自然语言指令,返回代理建议的下一步动作;通过 model-compose 内置的 image-text-to-text 任务在本地运行。

## 前置条件

- 已安装 model-compose 并加入 PATH
- 建议为 7B VLM 准备约 16GB 以上显存的 GPU;启用量化后,较小显存的显卡亦可运行
- 首次下载模型需要网络连接

### Architecture 设置

model-compose 的 HuggingFace 架构枚举没有专门为 UI-TARS 设立的条目,因此使用 `architecture: auto`。驱动会将仓库经由 `AutoModelForImageTextToText` 路由,从而选用仓库 config 中声明的 processor 与 model 类。

### 使用场景: GUI 自动化

UI-TARS 训练用于理解桌面、Web 和移动端的 GUI 截图,并输出可落地的动作 — 点击、输入、滚动、拖拽以及更高层次的导航。它是驱动真实应用的代理循环的基础组件:

1. 在目标环境中捕获屏幕截图
2. 将截图加上用户目标作为 prompt 发送
3. 解析模型的动作建议并在环境中执行
4. 捕获下一张截图并进入下一轮

本示例聚焦第 2 步 — 一次性推理。将其包装为外部控制回路(自动化工具、RPA 框架或浏览器驱动)由集成方负责。

## 运行方式

1. 启动服务:
   ```bash
   model-compose up
   ```

2. 运行工作流:

   **使用 API:**
   ```bash
   curl -X POST http://localhost:8080/api/workflows/runs \
     -F "input[image]=@/path/to/screenshot.png" \
     -F "input[prompt]=The user wants to compose a new email. What is the next action?"
   ```

   **使用 Web UI:**
   - 打开 Web UI: http://localhost:8081
   - 上传 GUI 截图并输入目标导向的 `prompt`
   - 点击 "Run Workflow"

   **使用 CLI:**
   ```bash
   model-compose run --input '{"image": "/path/to/screenshot.png", "prompt": "Click the Send button."}'
   ```

## 组件说明

- **模型**: [ByteDance-Seed/UI-TARS-1.5-7B](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
- **开发方**: 字节跳动 Seed
- **近似参数量**: 约 80 亿 (7B 级)
- **架构**: `auto` (经由 `AutoModelForImageTextToText` 路由)
- **特长**: 桌面、Web 与移动端 UI 的图形界面理解与动作生成
- **许可证**: 以 HuggingFace 模型卡为准

### 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `image` | image | 是 | GUI 屏幕截图 (推荐 PNG,JPEG 亦可) |
| `prompt` | text | 是 | 代理指令、用户目标或关于屏幕的问题 |

### 输出格式

| 字段 | 类型 | 说明 |
|------|------|------|
| `generated` | text | 模型建议的动作、基于截图的答复或界面描述 |

## 提示

- **截图质量**: 使用原生分辨率的截图;对超高 DPI 屏幕过度缩放会掩盖较小的 UI 目标。
- **动作模式**: UI-TARS 以文本形式输出动作;下游代码可用正则解析坐标或动作名。若需要严格格式,请在 prompt 中明确期望格式。
- **确定性响应**: 在代理循环中强烈建议使用 `do_sample: false` — 代理需要可复现的决策。
- **循环集成**: 将本组件与屏幕截图采集作业以及动作执行作业 (如 `pyautogui`、Playwright 或 Android MCP 服务) 组合以闭环。

## 故障排查

- **内存不足**: 在组件上启用 4-bit 或 8-bit 量化,或在存在更小同系检查点时切换过去。
- **首次请求较慢**: 7B 权重首次下载与加载需少许时间,后续请求会复用缓存。
- **动作含糊或错误**: 使 prompt 更加具体 — 明确说明用户目标和当前屏幕的上下文。
- **输出被截断**: 提高 `max_output_length` (此处默认 512)。
