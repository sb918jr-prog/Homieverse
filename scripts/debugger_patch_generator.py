"""
debugger_patch_generator.py
---------------------------
Turns Debugger bot "fixes" into runnable code patches
that can be fed into the Engineer sandbox.

Debugger is expected to output structured fixes like:

    fixes = [
        {
            "type": "replace_block",
            "target": "def foo(",
            "replacement": "def foo(x, y):",
        },
        {
            "type": "append",
            "code": "print('done')",
        }
    ]

This module:
    - Applies patches to the original implementation
    - Produces a final code string
    - Ready to be wrapped by EngineerSandboxAdapter
"""

from typing import List, Dict


class DebuggerPatchGenerator:

    @staticmethod
    def apply_patches(original_code: str, fixes: List[Dict]) -> str:
        """
        Applies a list of debugger fixes to the original code.

        Supported fix types:
            - "replace_block":
                {
                    "type": "replace_block",
                    "target": "<substring to find>",
                    "replacement": "<replacement text>"
                }

            - "append":
                {
                    "type": "append",
                    "code": "<code to append at end>"
                }

            - "prepend":
                {
                    "type": "prepend",
                    "code": "<code to insert at top>"
                }

        Returns:
            str: patched code
        """

        if not isinstance(original_code, str):
            original_code = ""

        code = original_code

        for fix in fixes or []:
            fix_type = fix.get("type")

            if fix_type == "replace_block":
                target = fix.get("target", "")
                replacement = fix.get("replacement", "")

                if target and target in code:
                    code = code.replace(target, replacement)

            elif fix_type == "append":
                snippet = fix.get("code", "")
                if snippet:
                    if not code.endswith("\n"):
                        code += "\n"
                    code += snippet + "\n"

            elif fix_type == "prepend":
                snippet = fix.get("code", "")
                if snippet:
                    code = snippet + "\n" + code

            # Unknown fix types are ignored silently

        return code

    @staticmethod
    def generate_patched_implementation(task: dict) -> str:
        """
        Reads the original implementation + debugger fixes from the task
        and returns a patched implementation string.

        Expects:
            task["lifecycle"]["execution"]["engineer_output"]
            task["lifecycle"]["execution"]["debugger_fixes"]  (list)

        Returns:
            str: patched implementation code
        """

        lifecycle = task.get("lifecycle", {})
        execution = lifecycle.get("execution", {})

        original_code = execution.get("engineer_output") or ""
        fixes = execution.get("debugger_fixes") or []

        return DebuggerPatchGenerator.apply_patches(original_code, fixes)
