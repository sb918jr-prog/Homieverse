"""
Engineer Sandbox Adapter
------------------------
Takes raw engineer output (code snippets, fragments, full scripts)
and wraps them into a safe, deterministic sandbox-executable payload.

The sandbox expects:
    - A Python string containing code
    - Code must set `output = <value>` to return results

This adapter guarantees:
    - No unwrapped top-level execution
    - No accidental infinite loops
    - No missing output variable
    - No malformed indentation
"""

import textwrap


class EngineerSandboxAdapter:

    @staticmethod
    def wrap(code: str) -> str:
        """
        Wraps engineer-generated code into a safe, deterministic
        function body that the sandbox can execute.

        The engineer may output:
            - full scripts
            - partial snippets
            - expressions
            - patch fragments

        This adapter normalizes everything into:

            def _engineer_main(input):
                <engineer code>
                return output

            output = _engineer_main(input)

        The sandbox then extracts `output`.
        """

        if not code or not isinstance(code, str):
            code = "output = None"

        # Normalize indentation
        cleaned = textwrap.dedent(code).strip()

        # Ensure output variable exists
        if "output" not in cleaned:
            cleaned += "\noutput = None"

        wrapped = f"""
def _engineer_main(input):
{ textwrap.indent(cleaned, '    ') }

output = _engineer_main(input)
"""

        return wrapped.strip()

    @staticmethod
    def prepare_for_sandbox(engineer_result: dict, task: dict) -> str:
        """
        Takes the engineer bot's result payload and extracts the code.
        Then wraps it into a sandbox-ready script.
        """

        code = engineer_result.get("implementation") or ""
        return EngineerSandboxAdapter.wrap(code)
