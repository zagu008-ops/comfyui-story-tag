/**
 * ComfyUI Storyboard LLM - Frontend Extensions
 * Provides custom UI widgets for text preview nodes.
 */

import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "StoryboardLLM.PreviewText",

    async beforeRegisterNodeDef(nodeType, nodeData, app) {
        if (nodeData.name === "StoryboardLLM_PreviewText") {
            // Override onExecuted to display text in the node
            const origOnExecuted = nodeType.prototype.onExecuted;
            nodeType.prototype.onExecuted = function (message) {
                origOnExecuted?.apply(this, arguments);

                if (message?.text) {
                    const text = Array.isArray(message.text)
                        ? message.text.join("\n")
                        : message.text;

                    if (!this.textWidget) {
                        this.textWidget = this.addWidget(
                            "customtext",
                            "output",
                            text,
                            () => {},
                            {
                                multiline: true,
                                dynamicPrompts: false,
                            }
                        );
                        this.textWidget.inputEl.readOnly = true;
                        this.textWidget.inputEl.style.opacity = 0.85;
                        this.textWidget.inputEl.style.fontSize = "12px";
                        this.textWidget.inputEl.style.fontFamily =
                            "'Courier New', monospace";
                    } else {
                        this.textWidget.value = text;
                    }

                    // Auto-resize node to fit content
                    const lineCount = text.split("\n").length;
                    const desiredHeight = Math.min(
                        Math.max(lineCount * 18 + 80, 150),
                        600
                    );
                    this.size[1] = desiredHeight;
                    this.setDirtyCanvas(true);
                }
            };
        }
    },
});
