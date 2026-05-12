"""
ComfyUI Storyboard LLM Plugin
==============================

A ComfyUI plugin that uses LLM to:
1. Expand user text into a story with detailed storyboard scenes
2. Convert storyboard scenes into ComfyUI-compatible prompts (positive/negative)
3. Analyze character appearance from reference images (vision LLM)
4. Support Danbooru tag format and NSFW content rating

Supports any OpenAI-compatible LLM API (OpenAI, Deepseek, Ollama, etc.)
"""

from .nodes import (
    LLMConfigNode,
    StoryExpanderNode,
    PromptConverterNode,
    StoryToPromptsNode,
    ScenePromptSelectorNode,
    SceneCountNode,
    PreviewTextNode,
)

from .character_nodes import (
    CharacterAnalyzerNode,
    CharacterDefineNode,
    CharacterMergeNode,
    CharacterListNode,
)

# ─────────────────────────────────────────────────────────────────────────────
# ComfyUI Registration
# ─────────────────────────────────────────────────────────────────────────────

NODE_CLASS_MAPPINGS = {
    # Core pipeline
    "StoryboardLLM_Config":          LLMConfigNode,
    "StoryboardLLM_StoryExpander":   StoryExpanderNode,
    "StoryboardLLM_PromptConverter": PromptConverterNode,
    "StoryboardLLM_StoryToPrompts":  StoryToPromptsNode,
    "StoryboardLLM_SceneSelector":   ScenePromptSelectorNode,
    "StoryboardLLM_SceneCount":      SceneCountNode,
    "StoryboardLLM_PreviewText":     PreviewTextNode,
    # Character system
    "StoryboardLLM_CharAnalyzer":    CharacterAnalyzerNode,
    "StoryboardLLM_CharDefine":      CharacterDefineNode,
    "StoryboardLLM_CharMerge":       CharacterMergeNode,
    "StoryboardLLM_CharList":        CharacterListNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    # Core pipeline
    "StoryboardLLM_Config":          "🔧 LLM Config",
    "StoryboardLLM_StoryExpander":   "📖 Story Expander",
    "StoryboardLLM_PromptConverter": "🎨 Prompt Converter",
    "StoryboardLLM_StoryToPrompts":  "⚡ Story → Prompts (All-in-One)",
    "StoryboardLLM_SceneSelector":   "🎬 Scene Prompt Selector",
    "StoryboardLLM_SceneCount":      "🔢 Scene Count",
    "StoryboardLLM_PreviewText":     "📝 Preview Text",
    # Character system
    "StoryboardLLM_CharAnalyzer":    "👁️ Character Analyzer (Vision)",
    "StoryboardLLM_CharDefine":      "✏️ Character Define (Manual)",
    "StoryboardLLM_CharMerge":       "🔀 Character Merge",
    "StoryboardLLM_CharList":        "📋 Character List",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]

WEB_DIRECTORY = "./js"
