# ComfyUI Storyboard LLM Plugin

> 用 LLM 将一段文字自动扩展为故事分镜，再转化为 ComfyUI / Stable Diffusion 提示词

## ✨ 功能

1. **📖 Story Expander** — 输入简短文字，LLM 自动生成完整的故事分镜脚本
2. **🎨 Prompt Converter** — 将分镜场景描述转换为高质量的 SD 正向/负向提示词
3. **⚡ Story → Prompts (All-in-One)** — 一站式：文字 → 分镜 → 提示词
4. **🎬 Scene Prompt Selector** — 从批量提示词中选取单个场景，直接对接 KSampler
5. **🔢 Scene Count** — 获取分镜总数
6. **📝 Preview Text** — 在界面中预览文本输出

## 📦 安装

### 方式一：手动安装

```bash
# 进入 ComfyUI 的 custom_nodes 目录
cd ComfyUI/custom_nodes/

# 克隆或复制本插件文件夹
cp -r /path/to/comfyui-plugin ./comfyui-storyboard-llm

# 安装依赖
cd comfyui-storyboard-llm
pip install -r requirements.txt

# 重启 ComfyUI
```

### 方式二：通过 ComfyUI Manager

搜索 `Storyboard LLM` 并安装（如果已发布到 ComfyUI Manager）

## 🔧 配置 LLM

本插件兼容所有 **OpenAI 格式的 API**，包括但不限于：

| 提供商 | Base URL | 模型示例 |
|--------|----------|----------|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o`, `gpt-4o-mini` |
| Deepseek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Ollama (本地) | `http://localhost:11434/v1` | `llama3`, `qwen2` |
| SiliconFlow | `https://api.siliconflow.cn/v1` | `Qwen/Qwen2-72B-Instruct` |
| 其他 | 自定义 URL | 自定义模型名 |

## 🚀 使用方式

### 基础工作流

```
[🔧 LLM Config] → [📖 Story Expander] → [🎨 Prompt Converter] → [🎬 Scene Selector] → [KSampler]
```

### 一站式工作流

```
[🔧 LLM Config] → [⚡ Story → Prompts] → [🎬 Scene Selector] → [KSampler]
```

### 连接步骤

1. **添加 `🔧 LLM Config` 节点**
   - 填入 API Key、Base URL、模型名称
   
2. **添加 `📖 Story Expander` 或 `⚡ Story → Prompts` 节点**
   - 连接 `llm_config` 输入
   - 在 `text` 中输入你的故事概念

3. **添加 `🎬 Scene Prompt Selector` 节点**
   - 连接 `scene_prompts` 输入
   - 设置 `scene_index` 选择第几个分镜

4. **将输出连接到图像生成节点**
   - `positive` → CLIP Text Encode (正向)
   - `negative` → CLIP Text Encode (负向)

## 📋 节点详情

### 🔧 LLM Config

| 参数 | 类型 | 说明 |
|------|------|------|
| api_key | STRING | API 密钥 |
| base_url | STRING | API 端点 |
| model | STRING | 模型名称 |
| temperature | FLOAT | 随机度 (0-2) |
| max_tokens | INT | 最大 token 数 |

### 📖 Story Expander

| 参数 | 类型 | 说明 |
|------|------|------|
| text | STRING | 故事概念/描述 |
| num_scenes | INT | 分镜数量 (0=自动) |
| style_hint | STRING | 风格提示 |
| custom_system_prompt | STRING | 自定义系统提示词 |

### 🎬 Scene Prompt Selector

| 输出 | 类型 | 说明 |
|------|------|------|
| positive | STRING | 正向提示词 |
| negative | STRING | 负向提示词 |
| steps | INT | 推荐步数 |
| cfg | FLOAT | 推荐 CFG |
| size | STRING | 推荐尺寸 |

## 📄 License

MIT
