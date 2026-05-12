"""
Character Profile Nodes for ComfyUI Storyboard LLM
====================================================

Provides nodes for:
- Character Analyzer (vision LLM → CHARACTER_PROFILE)
- Character Define (manual → CHARACTER_PROFILE)
- Character Merge (analyzed + manual → merged, manual overrides)
- Character List (combine multiple CHARACTER_PROFILE → CHARACTER_LIST)
"""

import json
import logging

from .llm_client import (
    LLMClient,
    CHARACTER_ANALYSIS_SYSTEM_PROMPT,
    images_to_base64_list,
    extract_json_from_response,
)

logger = logging.getLogger("StoryboardLLM")

# CHARACTER_PROFILE schema:
# {
#   "name": str,
#   "source": "analyzed" | "manual" | "merged",
#   "hair_style": str,
#   "hair_color": str,
#   "eye_color": str,
#   "body_type": str,
#   "facial_features": str,
#   "outfit": str,
#   "accessories": str,
#   "special_features": str,
#   "aura": str,
#   "extra_tags": str,
#   "danbooru_tags": str,
#   "description_cn": str,
# }

PROFILE_FIELDS = [
    "hair_style", "hair_color", "eye_color", "body_type",
    "facial_features", "outfit", "accessories", "special_features",
    "aura", "extra_tags", "danbooru_tags", "description_cn",
]


# ═════════════════════════════════════════════════════════════════════════════
# Node: Character Analyzer (Vision)
# ═════════════════════════════════════════════════════════════════════════════

class CharacterAnalyzerNode:
    """Analyze character appearance from reference images using a vision LLM."""

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("NaN")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "llm_config": ("LLM_CONFIG",),
                "image": ("IMAGE",),
                "character_name": ("STRING", {
                    "default": "角色A",
                    "multiline": False,
                    "tooltip": "给这个角色起个名字，后续节点会用这个名字来引用。",
                }),
            },
            "optional": {
                "analysis_hint": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "额外提示，帮助LLM更精准地分析角色。\n"
                               "例如：'这是一个精灵族角色' 或 '关注她的耳朵和翅膀'。",
                }),
            },
        }

    RETURN_TYPES = ("CHARACTER_PROFILE", "STRING",)
    RETURN_NAMES = ("character_profile", "analysis_text",)
    FUNCTION = "analyze"
    CATEGORY = "Storyboard LLM/Character"
    DESCRIPTION = "Use vision LLM to analyze character appearance from reference images. " \
                  "Upload one or more reference images (batch) of the same character."

    def analyze(self, llm_config, image, character_name,
                analysis_hint=""):
        client = LLMClient(
            api_key=llm_config["api_key"],
            base_url=llm_config["base_url"],
            model=llm_config["model"],
            temperature=llm_config["temperature"],
            max_tokens=llm_config["max_tokens"],
        )

        # Convert images to base64
        image_b64_list = images_to_base64_list(image)
        num_images = len(image_b64_list)
        logger.info(
            f"[CharacterAnalyzer] Analyzing {num_images} image(s) "
            f"for character '{character_name}'"
        )

        user_prompt = f"请分析图片中的角色，角色名为: {character_name}"
        if num_images > 1:
            user_prompt += f"\n共提供了 {num_images} 张参考图片，请综合分析。"
        if analysis_hint.strip():
            user_prompt += f"\n\n额外提示: {analysis_hint}"

        try:
            response = client.chat_with_images(
                CHARACTER_ANALYSIS_SYSTEM_PROMPT,
                user_prompt,
                image_b64_list,
            )
        except Exception as e:
            logger.error(f"[CharacterAnalyzer] Vision API call failed: {e}")
            raise RuntimeError(
                f"视觉LLM调用失败: {e}\n"
                f"请确保模型支持视觉输入（如 gpt-4o, gemini-pro-vision 等）。"
            ) from e

        logger.info(f"[CharacterAnalyzer] Analysis response received.")

        try:
            analysis = extract_json_from_response(response)
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"[CharacterAnalyzer] Failed to parse JSON: {e}")
            logger.error(f"[CharacterAnalyzer] Raw response:\n{response}")
            analysis = {"description_cn": response}

        # Build CHARACTER_PROFILE
        profile = {
            "name": character_name,
            "source": "analyzed",
        }
        for field in PROFILE_FIELDS:
            profile[field] = analysis.get(field, "")

        # Build readable text
        analysis_text = self._format_analysis(profile)
        return (profile, analysis_text)

    @staticmethod
    def _format_analysis(profile: dict) -> str:
        lines = [
            f"👤 角色分析: {profile['name']}",
            f"  💇 发型: {profile.get('hair_style', '')}",
            f"  🎨 发色: {profile.get('hair_color', '')}",
            f"  👁️ 瞳色: {profile.get('eye_color', '')}",
            f"  🏋️ 体型: {profile.get('body_type', '')}",
            f"  😊 面部: {profile.get('facial_features', '')}",
            f"  👗 服装: {profile.get('outfit', '')}",
            f"  💎 饰品: {profile.get('accessories', '')}",
            f"  ✨ 特殊: {profile.get('special_features', '')}",
            f"  🌟 气质: {profile.get('aura', '')}",
            f"  🏷️ Danbooru: {profile.get('danbooru_tags', '')}",
            f"",
            f"  📝 {profile.get('description_cn', '')}",
        ]
        return "\n".join(lines)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Character Define (Manual)
# ═════════════════════════════════════════════════════════════════════════════

class CharacterDefineNode:
    """Manually define a character's appearance attributes.
    Use this alone or to override attributes from CharacterAnalyzer."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "character_name": ("STRING", {
                    "default": "角色A",
                    "multiline": False,
                    "tooltip": "角色名称，需与 CharacterAnalyzer 中相同才能正确合并。",
                }),
            },
            "optional": {
                "hair_style": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "发型 (如: 长发, 双马尾, 短发波波头)\n留空 = 不覆盖",
                }),
                "hair_color": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "发色 (如: 金色, 黑色, 银白色, 粉色渐变蓝)\n留空 = 不覆盖",
                }),
                "eye_color": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "瞳色 (如: 蓝色, 红色, 金色, 异色瞳)\n留空 = 不覆盖",
                }),
                "body_type": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "体型 (如: 娇小, 苗条, 丰满, 高挑)\n留空 = 不覆盖",
                }),
                "outfit": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "服装描述 (如: 黑色哥特式洛丽塔裙装, 搭配白色蕾丝)\n"
                               "这里设置的服装会在故事中替代图片原始服装\n留空 = 不覆盖",
                }),
                "accessories": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "饰品/配件 (如: 红色蝴蝶结发饰, 银色项链)\n留空 = 不覆盖",
                }),
                "special_features": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "特殊特征 (如: 精灵耳, 猫耳猫尾, 天使翅膀)\n留空 = 不覆盖",
                }),
                "extra_tags": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "额外的Danbooru标签，会附加到提示词中。\n"
                               "多个标签用逗号分隔 (如: ahoge, fang, hair ornament)",
                }),
            },
        }

    RETURN_TYPES = ("CHARACTER_PROFILE",)
    RETURN_NAMES = ("character_profile",)
    FUNCTION = "define"
    CATEGORY = "Storyboard LLM/Character"
    DESCRIPTION = "Manually define character attributes. " \
                  "Connect to CharacterMerge to override auto-analyzed attributes."

    def define(self, character_name, hair_style="", hair_color="",
               eye_color="", body_type="", outfit="", accessories="",
               special_features="", extra_tags=""):
        profile = {
            "name": character_name,
            "source": "manual",
            "hair_style": hair_style,
            "hair_color": hair_color,
            "eye_color": eye_color,
            "body_type": body_type,
            "facial_features": "",
            "outfit": outfit,
            "accessories": accessories,
            "special_features": special_features,
            "aura": "",
            "extra_tags": extra_tags,
            "danbooru_tags": "",
            "description_cn": "",
        }
        return (profile,)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Character Merge
# ═════════════════════════════════════════════════════════════════════════════

class CharacterMergeNode:
    """Merge two character profiles. The override_profile takes priority over
    the base_profile for any non-empty fields."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base_profile": ("CHARACTER_PROFILE",),
            },
            "optional": {
                "override_profile": ("CHARACTER_PROFILE",),
            },
        }

    RETURN_TYPES = ("CHARACTER_PROFILE", "STRING",)
    RETURN_NAMES = ("character_profile", "profile_text",)
    FUNCTION = "merge"
    CATEGORY = "Storyboard LLM/Character"
    DESCRIPTION = "Merge two character profiles. Override profile takes priority " \
                  "for any non-empty fields (user-defined > auto-analyzed)."

    def merge(self, base_profile, override_profile=None):
        merged = dict(base_profile)
        merged["source"] = "merged"

        if override_profile is not None:
            # Use override_profile's name if provided
            if override_profile.get("name"):
                merged["name"] = override_profile["name"]

            # Override non-empty fields
            for field in PROFILE_FIELDS:
                override_val = override_profile.get(field, "").strip()
                if override_val:
                    if field == "extra_tags":
                        # Extra tags are additive, not replacing
                        base_val = merged.get("extra_tags", "").strip()
                        if base_val:
                            merged["extra_tags"] = f"{base_val}, {override_val}"
                        else:
                            merged["extra_tags"] = override_val
                    elif field == "danbooru_tags":
                        # Danbooru tags are also additive
                        base_val = merged.get("danbooru_tags", "").strip()
                        if base_val:
                            merged["danbooru_tags"] = f"{base_val}, {override_val}"
                        else:
                            merged["danbooru_tags"] = override_val
                    else:
                        merged[field] = override_val

        profile_text = self._format_merged(merged)
        return (merged, profile_text)

    @staticmethod
    def _format_merged(profile: dict) -> str:
        lines = [
            f"👤 角色档案: {profile['name']} (source: {profile['source']})",
            f"  💇 发型: {profile.get('hair_style', '-')}",
            f"  🎨 发色: {profile.get('hair_color', '-')}",
            f"  👁️ 瞳色: {profile.get('eye_color', '-')}",
            f"  🏋️ 体型: {profile.get('body_type', '-')}",
            f"  👗 服装: {profile.get('outfit', '-')}",
            f"  💎 饰品: {profile.get('accessories', '-')}",
            f"  ✨ 特殊: {profile.get('special_features', '-')}",
            f"  🏷️ Tags: {profile.get('danbooru_tags', '-')}",
            f"  ➕ Extra: {profile.get('extra_tags', '-')}",
        ]
        return "\n".join(lines)


# ═════════════════════════════════════════════════════════════════════════════
# Node: Character List (Combine)
# ═════════════════════════════════════════════════════════════════════════════

class CharacterListNode:
    """Combine multiple CHARACTER_PROFILEs into a CHARACTER_LIST for
    use with StoryExpander and PromptConverter."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "character_1": ("CHARACTER_PROFILE",),
            },
            "optional": {
                "character_2": ("CHARACTER_PROFILE",),
                "character_3": ("CHARACTER_PROFILE",),
                "character_4": ("CHARACTER_PROFILE",),
                "character_5": ("CHARACTER_PROFILE",),
            },
        }

    RETURN_TYPES = ("CHARACTER_LIST", "STRING",)
    RETURN_NAMES = ("character_list", "summary",)
    FUNCTION = "combine"
    CATEGORY = "Storyboard LLM/Character"
    DESCRIPTION = "Combine up to 5 character profiles into a character list. " \
                  "Connect this to StoryExpander / PromptConverter."

    def combine(self, character_1, character_2=None, character_3=None,
                character_4=None, character_5=None):
        characters = [character_1]
        for c in [character_2, character_3, character_4, character_5]:
            if c is not None:
                characters.append(c)

        # Build summary
        lines = [f"📋 角色列表 ({len(characters)} 人)"]
        for i, c in enumerate(characters, 1):
            lines.append(f"  {i}. {c.get('name', '?')} ({c.get('source', '?')})")
            tags = c.get('danbooru_tags', '')
            if tags:
                # Show first few tags
                short = ', '.join(tags.split(', ')[:6])
                if len(tags.split(', ')) > 6:
                    short += ', ...'
                lines.append(f"     🏷️ {short}")
        summary = "\n".join(lines)

        return (characters, summary)
