"""
ComfyUI Storyboard LLM Nodes
=============================

Provides nodes for:
- LLM Configuration
- Story Expansion (text → storyboard scenes)
- Prompt Conversion (scenes → ComfyUI prompts)
- All-in-One Pipeline
- Scene Selector (pick individual scene prompts)
"""

import json
import logging

from .llm_client import (
    LLMClient,
    CONTENT_RATINGS,
    STORY_EXPANSION_SYSTEM_PROMPT,
    PROMPT_CONVERSION_SYSTEM_PROMPT,
    DANBOORU_PROMPT_CONVERSION_SYSTEM_PROMPT,
    extract_json_from_response,
)

logger = logging.getLogger("StoryboardLLM")


# ═════════════════════════════════════════════════════════════════════════════
# Node: LLM Configuration
# ═════════════════════════════════════════════════════════════════════════════

class LLMConfigNode:
    """Configure LLM connection parameters (OpenAI-compatible API)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Your LLM API key (e.g. OpenAI, Deepseek, etc.)",
                }),
                "base_url": ("STRING", {
                    "default": "https://api.openai.com/v1",
                    "multiline": False,
                    "tooltip": "API base URL. Examples:\n"
                               "- OpenAI: https://api.openai.com/v1\n"
                               "- Deepseek: https://api.deepseek.com/v1\n"
                               "- Ollama: http://localhost:11434/v1\n"
                               "- Any OpenAI-compatible endpoint",
                }),
                "model": ("STRING", {
                    "default": "gpt-4o",
                    "multiline": False,
                    "tooltip": "Model name (e.g. gpt-4o, deepseek-chat, llama3, etc.)",
                }),
            },
            "optional": {
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.05,
                    "tooltip": "Controls randomness. Lower = more deterministic.",
                }),
                "max_tokens": ("INT", {
                    "default": 4096,
                    "min": 256,
                    "max": 32768,
                    "step": 256,
                    "tooltip": "Maximum tokens in the LLM response.",
                }),
            },
        }

    RETURN_TYPES = ("LLM_CONFIG",)
    RETURN_NAMES = ("llm_config",)
    FUNCTION = "configure"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "Configure the LLM connection (supports any OpenAI-compatible API)."

    def configure(self, api_key, base_url, model,
                  temperature=0.7, max_tokens=4096):
        config = {
            "api_key": api_key,
            "base_url": base_url,
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        return (config,)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Story Expander
# ═════════════════════════════════════════════════════════════════════════════

class StoryExpanderNode:
    """Expand a short text concept into a full storyboard with scene descriptions."""

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """Always re-execute — LLM results should not be cached."""
        return float("NaN")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "llm_config": ("LLM_CONFIG",),
                "text": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Your story concept, idea, or short description.",
                }),
            },
            "optional": {
                "num_scenes": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 20,
                    "step": 1,
                    "tooltip": "Desired number of scenes. 0 = auto (LLM decides).",
                }),
                "content_rating": (["safe", "questionable", "explicit"], {
                    "default": "safe",
                    "tooltip": "Content rating level.\n"
                               "- safe: 全年龄安全内容\n"
                               "- questionable: 轻度擦边/性感\n"
                               "- explicit: NSFW 无限制",
                }),
                "style_hint": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Optional style hint (e.g. '赛博朋克', '水墨画', '日系动漫').",
                }),
                "custom_system_prompt": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Override the default system prompt for story expansion.",
                }),
                "character_list": ("CHARACTER_LIST",),
            },
        }

    RETURN_TYPES = ("STORYBOARD", "STRING",)
    RETURN_NAMES = ("storyboard", "story_text",)
    FUNCTION = "expand"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "Use LLM to expand a short text into a detailed storyboard with multiple scenes."

    def expand(self, llm_config, text, num_scenes=0, content_rating="safe",
               style_hint="", custom_system_prompt="", character_list=None):
        if not text.strip():
            raise ValueError("[StoryExpander] 输入文本不能为空，请输入故事概念或描述。")

        client = LLMClient(
            api_key=llm_config["api_key"],
            base_url=llm_config["base_url"],
            model=llm_config["model"],
            temperature=llm_config["temperature"],
            max_tokens=llm_config["max_tokens"],
        )

        system_prompt = custom_system_prompt if custom_system_prompt.strip() \
            else STORY_EXPANSION_SYSTEM_PROMPT

        rating_desc = CONTENT_RATINGS.get(content_rating, CONTENT_RATINGS["safe"])
        user_prompt = f"故事概念/描述：\n{text}"
        user_prompt += f"\n\n内容等级(content_rating): {content_rating}\n等级说明: {rating_desc}"

        # Inject character profiles if provided
        if character_list and len(character_list) > 0:
            char_info = []
            for cp in character_list:
                info = f"- {cp.get('name', '?')}"
                parts = []
                if cp.get('hair_color'): parts.append(f"发色:{cp['hair_color']}")
                if cp.get('hair_style'): parts.append(f"发型:{cp['hair_style']}")
                if cp.get('eye_color'): parts.append(f"瞳色:{cp['eye_color']}")
                if cp.get('body_type'): parts.append(f"体型:{cp['body_type']}")
                if cp.get('outfit'): parts.append(f"服装:{cp['outfit']}")
                if cp.get('accessories'): parts.append(f"饰品:{cp['accessories']}")
                if cp.get('special_features'): parts.append(f"特征:{cp['special_features']}")
                if cp.get('description_cn'): parts.append(f"描述:{cp['description_cn']}")
                if parts:
                    info += f" ({', '.join(parts)})"
                char_info.append(info)
            user_prompt += (
                f"\n\n⭐ 角色设定（请在故事中使用这些角色，保持外貌一致性）：\n"
                + "\n".join(char_info)
            )

        if num_scenes > 0:
            user_prompt += f"\n\n请生成恰好 {num_scenes} 个分镜场景。"
        if style_hint.strip():
            user_prompt += f"\n\n风格要求：{style_hint}"

        logger.info(f"[StoryExpander] Calling LLM with model: {llm_config['model']}")
        try:
            response = client.chat(system_prompt, user_prompt)
        except Exception as e:
            logger.error(f"[StoryExpander] LLM API call failed: {e}")
            raise RuntimeError(
                f"LLM 调用失败: {e}\n请检查 API Key、Base URL 和网络连接。"
            ) from e

        logger.info(f"[StoryExpander] LLM response received, length: {len(response)}")

        try:
            storyboard = extract_json_from_response(response)
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"[StoryExpander] Failed to parse JSON: {e}")
            logger.error(f"[StoryExpander] Raw response:\n{response}")
            # Return a fallback structure
            storyboard = {
                "title": "解析失败",
                "synopsis": "LLM返回的内容无法解析为JSON，请检查模型输出。",
                "scenes": [],
                "_raw_response": response,
            }

        # Validate storyboard structure
        if "scenes" not in storyboard:
            storyboard["scenes"] = []

        # Inject character_list into storyboard for downstream use
        if character_list and len(character_list) > 0:
            storyboard["_character_list"] = character_list

        # Build readable story text
        story_text = self._format_story_text(storyboard)
        return (storyboard, story_text)

    @staticmethod
    def _format_story_text(storyboard: dict) -> str:
        """Format storyboard dict as human-readable text."""
        lines = []
        lines.append(f"📖 {storyboard.get('title', '无标题')}")
        lines.append(f"📝 {storyboard.get('synopsis', '')}")
        lines.append("")

        for scene in storyboard.get("scenes", []):
            n = scene.get("scene_number", "?")
            title = scene.get("scene_title", "")
            lines.append(f"── 场景 {n}: {title} ──")
            lines.append(f"  描述: {scene.get('description', '')}")
            lines.append(f"  氛围: {scene.get('mood', '')}")
            lines.append(f"  镜头: {scene.get('camera_angle', '')}")
            lines.append(f"  光线: {scene.get('lighting', '')}")
            elements = scene.get("visual_elements", [])
            if elements:
                lines.append(f"  元素: {', '.join(elements)}")
            lines.append("")

        return "\n".join(lines)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Prompt Converter
# ═════════════════════════════════════════════════════════════════════════════

class PromptConverterNode:
    """Convert storyboard scenes into ComfyUI-compatible positive/negative prompts."""

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """Always re-execute — LLM results should not be cached."""
        return float("NaN")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "llm_config": ("LLM_CONFIG",),
                "storyboard": ("STORYBOARD",),
            },
            "optional": {
                "tag_mode": (["danbooru", "natural"], {
                    "default": "danbooru",
                    "tooltip": "Prompt style mode.\n"
                               "- danbooru: Danbooru tag 格式 (适合 anime/NovelAI 模型)\n"
                               "- natural: 自然语言描述 (适合 realistic/SDXL 模型)",
                }),
                "content_rating": (["safe", "questionable", "explicit"], {
                    "default": "safe",
                    "tooltip": "Content rating for prompts.\n"
                               "- safe: 全年龄\n"
                               "- questionable: 轻度擦边\n"
                               "- explicit: NSFW 无限制",
                }),
                "art_style": ("STRING", {
                    "default": "anime",
                    "multiline": False,
                    "tooltip": "Target art style (e.g. anime, photorealistic, oil painting, watercolor).",
                }),
                "quality_prefix": ("STRING", {
                    "default": "masterpiece, best quality, highly detailed",
                    "multiline": False,
                    "tooltip": "Quality tags prepended to every positive prompt.",
                }),
                "negative_base": ("STRING", {
                    "default": "worst quality, low quality, blurry, deformed, ugly, "
                               "bad anatomy, bad hands, extra fingers, mutated hands, "
                               "watermark, text, signature",
                    "multiline": True,
                    "tooltip": "Base negative prompt appended to every scene.",
                }),
                "custom_system_prompt": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Override the default system prompt for prompt conversion.",
                }),
                "character_list": ("CHARACTER_LIST",),
            },
        }

    RETURN_TYPES = ("SCENE_PROMPTS", "STRING", "STRING", "STRING",)
    RETURN_NAMES = ("scene_prompts", "prompts_text", "positive_list", "negative_list",)
    OUTPUT_IS_LIST = (False, False, True, True)
    FUNCTION = "convert"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "Convert storyboard scenes into Stable Diffusion / ComfyUI prompts."

    def convert(self, llm_config, storyboard, tag_mode="danbooru",
                content_rating="safe", art_style="anime",
                quality_prefix="masterpiece, best quality, highly detailed",
                negative_base="worst quality, low quality, blurry, deformed",
                custom_system_prompt="", character_list=None):
        scenes = storyboard.get("scenes", [])
        if not scenes:
            logger.warning("[PromptConverter] Storyboard has no scenes to convert.")
            empty_result = {"title": storyboard.get("title", ""), "prompts": []}
            return (empty_result, "⚠️ 没有分镜场景可转换，请检查 Story Expander 的输出。")

        client = LLMClient(
            api_key=llm_config["api_key"],
            base_url=llm_config["base_url"],
            model=llm_config["model"],
            temperature=llm_config["temperature"],
            max_tokens=llm_config["max_tokens"],
        )

        # Select system prompt based on tag_mode
        if custom_system_prompt and custom_system_prompt.strip():
            system_prompt = custom_system_prompt
        elif tag_mode == "danbooru":
            system_prompt = DANBOORU_PROMPT_CONVERSION_SYSTEM_PROMPT
        else:
            system_prompt = PROMPT_CONVERSION_SYSTEM_PROMPT

        # Build user prompt with scene data + rating info
        rating_desc = CONTENT_RATINGS.get(content_rating, CONTENT_RATINGS["safe"])
        scenes_text = json.dumps(scenes, ensure_ascii=False, indent=2)

        # Include character info — prefer explicit character_list over storyboard embedded
        char_data = character_list or storyboard.get("_character_list", None)
        characters = storyboard.get("characters", [])
        characters_text = ""

        if char_data and len(char_data) > 0:
            # Use structured character profiles with Danbooru tags
            char_entries = []
            for cp in char_data:
                entry = {"name": cp.get("name", "?")}
                if cp.get("hair_color"): entry["hair_color"] = cp["hair_color"]
                if cp.get("hair_style"): entry["hair_style"] = cp["hair_style"]
                if cp.get("eye_color"): entry["eye_color"] = cp["eye_color"]
                if cp.get("body_type"): entry["body_type"] = cp["body_type"]
                if cp.get("outfit"): entry["outfit"] = cp["outfit"]
                if cp.get("accessories"): entry["accessories"] = cp["accessories"]
                if cp.get("special_features"): entry["special_features"] = cp["special_features"]
                if cp.get("danbooru_tags"): entry["danbooru_tags"] = cp["danbooru_tags"]
                if cp.get("extra_tags"): entry["extra_tags"] = cp["extra_tags"]
                char_entries.append(entry)
            characters_text = (
                f"\n\n⭐ 角色设定（请严格按照以下角色特征生成提示词，包含对应的tag）:\n"
                f"{json.dumps(char_entries, ensure_ascii=False, indent=2)}"
            )
        elif characters:
            characters_text = (
                f"\n\n角色设定（请保持各场景角色一致性）:\n"
                f"{json.dumps(characters, ensure_ascii=False, indent=2)}"
            )

        user_prompt = (
            f"故事标题: {storyboard.get('title', '')}\n"
            f"故事梗概: {storyboard.get('synopsis', '')}\n\n"
            f"内容等级(content_rating): {content_rating}\n"
            f"等级说明: {rating_desc}\n\n"
            f"Tag模式: {tag_mode}\n"
            f"目标艺术风格: {art_style}\n"
            f"质量前缀（请附加到每个正向提示词开头）: {quality_prefix}\n"
            f"基础负向提示词（请附加到每个负向提示词中）: {negative_base}"
            f"{characters_text}\n\n"
            f"以下是需要转换的分镜场景:\n{scenes_text}"
        )

        logger.info(f"[PromptConverter] Calling LLM for prompt conversion...")
        try:
            response = client.chat(system_prompt, user_prompt)
        except Exception as e:
            logger.error(f"[PromptConverter] LLM API call failed: {e}")
            raise RuntimeError(
                f"LLM 调用失败: {e}\n请检查 API Key、Base URL 和网络连接。"
            ) from e

        logger.info(f"[PromptConverter] LLM response received, length: {len(response)}")

        try:
            result = extract_json_from_response(response)
            prompts = result.get("prompts", [])
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"[PromptConverter] Failed to parse JSON: {e}")
            logger.error(f"[PromptConverter] Raw response:\n{response}")
            prompts = []

        scene_prompts = {
            "title": storyboard.get("title", ""),
            "prompts": prompts,
        }

        pos_list = [p.get("positive", "") for p in prompts]
        neg_list = [p.get("negative", negative_base) for p in prompts]

        prompts_text = self._format_prompts_text(scene_prompts)
        return (scene_prompts, prompts_text, pos_list, neg_list)

    @staticmethod
    def _format_prompts_text(scene_prompts: dict) -> str:
        """Format scene prompts as clean text, preserving only positive tags for easy copy/parsing."""
        lines = []

        for p in scene_prompts.get("prompts", []):
            # 极致精简：完全去掉标题，每行只保留纯净的 Positive 提示词
            # 这样输出刚好是一行一个分镜，完美适配 ComfyUI 里的批量提示词(Batch Prompt)节点
            positive = p.get("positive", "").strip()
            if positive:
                lines.append(positive)

        return "\n".join(lines).strip()


# ═════════════════════════════════════════════════════════════════════════════
# Node: Story to Prompts (All-in-One)
# ═════════════════════════════════════════════════════════════════════════════

class StoryToPromptsNode:
    """All-in-one: text → story expansion → ComfyUI prompts."""

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """Always re-execute — LLM results should not be cached."""
        return float("NaN")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "llm_config": ("LLM_CONFIG",),
                "text": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "Your story concept, idea, or short description.",
                }),
            },
            "optional": {
                "num_scenes": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 20,
                    "step": 1,
                    "tooltip": "Desired number of scenes. 0 = auto.",
                }),
                "content_rating": (["safe", "questionable", "explicit"], {
                    "default": "safe",
                    "tooltip": "Content rating level.\n"
                               "- safe: 全年龄安全内容\n"
                               "- questionable: 轻度擦边/性感\n"
                               "- explicit: NSFW 无限制",
                }),
                "tag_mode": (["danbooru", "natural"], {
                    "default": "danbooru",
                    "tooltip": "Prompt style mode.\n"
                               "- danbooru: Danbooru tag 格式\n"
                               "- natural: 自然语言描述",
                }),
                "style_hint": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Visual style hint (e.g. '赛博朋克', 'anime', 'cinematic').",
                }),
                "art_style": ("STRING", {
                    "default": "anime",
                    "multiline": False,
                    "tooltip": "Target art style for prompt generation.",
                }),
                "quality_prefix": ("STRING", {
                    "default": "masterpiece, best quality, highly detailed",
                    "multiline": False,
                }),
                "negative_base": ("STRING", {
                    "default": "worst quality, low quality, blurry, deformed, ugly, "
                               "bad anatomy, bad hands, extra fingers, mutated hands, "
                               "watermark, text, signature",
                    "multiline": True,
                }),
                "character_list": ("CHARACTER_LIST",),
            },
        }

    RETURN_TYPES = ("STORYBOARD", "SCENE_PROMPTS", "STRING", "STRING", "STRING", "STRING",)
    RETURN_NAMES = ("storyboard", "scene_prompts", "story_text", "prompts_text", "positive_list", "negative_list",)
    OUTPUT_IS_LIST = (False, False, False, False, True, True)
    FUNCTION = "generate"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "All-in-one pipeline: expand text into story, then generate ComfyUI prompts."

    def generate(self, llm_config, text, num_scenes=0,
                 content_rating="safe", tag_mode="danbooru",
                 style_hint="", art_style="anime",
                 quality_prefix="masterpiece, best quality, highly detailed",
                 negative_base="worst quality, low quality, blurry, deformed",
                 character_list=None):
        # Step 1: Expand story
        expander = StoryExpanderNode()
        storyboard, story_text = expander.expand(
            llm_config, text, num_scenes, content_rating, style_hint,
            character_list=character_list
        )

        # Step 2: Convert to prompts
        converter = PromptConverterNode()
        scene_prompts, prompts_text, pos_list, neg_list = converter.convert(
            llm_config, storyboard, tag_mode, content_rating,
            art_style, quality_prefix, negative_base,
            character_list=character_list
        )

        return (storyboard, scene_prompts, story_text, prompts_text, pos_list, neg_list)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Scene Prompt Selector
# ═════════════════════════════════════════════════════════════════════════════

class ScenePromptSelectorNode:
    """Select a specific scene's positive/negative prompts from the batch."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "scene_prompts": ("SCENE_PROMPTS",),
                "scene_index": ("INT", {
                    "default": 1,
                    "min": 1,
                    "max": 50,
                    "step": 1,
                    "tooltip": "Scene number to select (1-based).",
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT", "FLOAT", "STRING",)
    RETURN_NAMES = ("positive", "negative", "steps", "cfg", "size",)
    FUNCTION = "select"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "Pick a single scene's prompt from the generated batch. " \
                  "Connect positive/negative to your sampler nodes."

    def select(self, scene_prompts, scene_index):
        prompts = scene_prompts.get("prompts", [])

        # Find by scene_number or fall back to index
        target = None
        for p in prompts:
            if p.get("scene_number") == scene_index:
                target = p
                break

        if target is None and 0 < scene_index <= len(prompts):
            target = prompts[scene_index - 1]

        if target is None:
            logger.warning(
                f"[SceneSelector] Scene {scene_index} not found, "
                f"available: {len(prompts)} scenes"
            )
            return ("", "", 25, 7.0, "512x768")

        positive = target.get("positive", "")
        negative = target.get("negative", "")
        steps = target.get("recommended_steps", 25)
        cfg = float(target.get("recommended_cfg", 7.0))
        size = target.get("recommended_size", "512x768")

        return (positive, negative, steps, cfg, size)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Scene Count
# ═════════════════════════════════════════════════════════════════════════════

class SceneCountNode:
    """Get the total number of scenes in a storyboard or prompt batch."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "scene_prompts": ("SCENE_PROMPTS",),
            },
        }

    RETURN_TYPES = ("INT",)
    RETURN_NAMES = ("count",)
    FUNCTION = "count"
    CATEGORY = "Storyboard LLM"
    DESCRIPTION = "Returns the total number of scenes in the prompt batch."

    def count(self, scene_prompts):
        prompts = scene_prompts.get("prompts", [])
        return (len(prompts),)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Preview Text
# ═════════════════════════════════════════════════════════════════════════════

class PreviewTextNode:
    """Display text output in the ComfyUI interface."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"forceInput": True}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "preview"
    CATEGORY = "Storyboard LLM"
    OUTPUT_NODE = True
    DESCRIPTION = "Preview any text content in the ComfyUI interface."

    def preview(self, text):
        return {"ui": {"text": [text]}, "result": (text,)}
