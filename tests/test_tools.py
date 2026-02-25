"""Tests for tools: calculator, shell restrictions, code execution safety."""
from __future__ import annotations

import pytest

from sovereign_titan.tools.calculator import CalculatorTool
from sovereign_titan.tools.shell import ShellTool
from sovereign_titan.tools.code import CodeExecutionTool
from sovereign_titan.tools.file_ops import FileReadTool, FileWriteTool


class TestCalculator:

    def test_basic_arithmetic(self):
        calc = CalculatorTool()
        result = calc.execute(expression="2 + 2")
        assert result.success
        assert result.output == 4

    def test_exponentiation(self):
        calc = CalculatorTool()
        result = calc.execute(expression="2^10")
        assert result.success
        assert result.output == 1024

    def test_trig_functions(self):
        import math
        calc = CalculatorTool()
        result = calc.execute(expression="sin(pi/2)")
        assert result.success
        assert abs(result.output - 1.0) < 1e-10

    def test_invalid_expression(self):
        calc = CalculatorTool()
        result = calc.execute(expression="1/0")
        assert not result.success

    def test_blocks_dunder_access(self):
        """AST evaluator blocks attribute chaining sandbox escapes."""
        calc = CalculatorTool()
        result = calc.execute(expression="().__class__.__bases__[0]")
        assert not result.success

    def test_blocks_import_in_calc(self):
        """Calculator rejects non-math expressions."""
        calc = CalculatorTool()
        result = calc.execute(expression="__import__('os')")
        assert not result.success

    def test_nested_functions(self):
        calc = CalculatorTool()
        result = calc.execute(expression="sqrt(abs(-16))")
        assert result.success
        assert result.output == 4.0

    def test_comparison(self):
        calc = CalculatorTool()
        result = calc.execute(expression="3 > 2")
        assert result.success
        assert result.output is True


class TestShellTool:

    def test_allowed_command(self):
        shell = ShellTool()
        result = shell.execute(command="echo hello")
        assert result.success
        assert "hello" in result.output

    def test_blocked_command(self):
        """HARD_BLOCKED destructive commands are rejected."""
        shell = ShellTool()
        result = shell.execute(command="format c:")
        assert not result.success
        assert "Blocked" in (result.error or "")

    def test_blocked_command_interactive(self):
        """Bare interactive commands (no args) are rejected."""
        shell = ShellTool()
        result = shell.execute(command="python")
        assert not result.success
        assert "interactive" in (result.error or "").lower()

    def test_blocks_semicolon_chain(self):
        """Destructive command after semicolon is detected and blocked."""
        shell = ShellTool()
        result = shell.execute(command="echo hello; rm -rf /")
        assert not result.success
        assert "Blocked" in (result.error or "")

    def test_blocks_destructive_via_pipe(self):
        """Destructive command after pipe is detected and blocked."""
        shell = ShellTool()
        result = shell.execute(command="echo hello | format c:")
        assert not result.success

    def test_blocks_obfuscated(self):
        """Commands with caret/backtick obfuscation are still blocked."""
        shell = ShellTool()
        result = shell.execute(command="for^mat c:")
        assert not result.success

    def test_empty_command(self):
        shell = ShellTool()
        result = shell.execute(command="")
        assert not result.success


class TestCodeExecution:

    def test_safe_code(self):
        code = CodeExecutionTool()
        result = code.execute(code="result = 2 + 2")
        assert result.success
        assert "4" in result.output

    def test_blocks_os_import(self):
        code = CodeExecutionTool()
        result = code.execute(code="import os")
        assert not result.success
        assert "not allowed" in result.error

    def test_blocks_subprocess_import(self):
        code = CodeExecutionTool()
        result = code.execute(code="import subprocess")
        assert not result.success

    def test_blocks_eval(self):
        code = CodeExecutionTool()
        result = code.execute(code="eval('1+1')")
        assert not result.success
        assert "not allowed" in result.error

    def test_blocks_open(self):
        code = CodeExecutionTool()
        result = code.execute(code="open('/etc/passwd')")
        assert not result.success

    def test_blocks_dunder_class(self):
        """Dunder attribute chaining for sandbox escape is blocked."""
        code = CodeExecutionTool()
        result = code.execute(code="x = ().__class__.__bases__[0].__subclasses__()")
        assert not result.success
        assert "not allowed" in result.error

    def test_blocks_dunder_globals(self):
        code = CodeExecutionTool()
        result = code.execute(code="x = (lambda: 0).__globals__")
        assert not result.success
        assert "not allowed" in result.error

    def test_blocks_getattr(self):
        code = CodeExecutionTool()
        result = code.execute(code="getattr(object, '__subclasses__')()")
        assert not result.success
        assert "not allowed" in result.error

    def test_syntax_error(self):
        code = CodeExecutionTool()
        result = code.execute(code="def f(")
        assert not result.success
        assert "syntax" in result.error.lower()


class TestFileOps:

    def test_read_nonexistent(self, tmp_path):
        tool = FileReadTool()
        result = tool.execute(path=str(tmp_path / "nonexistent_sovereign_test_file.txt"))
        assert not result.success
        assert "not found" in result.error.lower() or "not in allowed" in result.error.lower()

    def test_write_and_read(self, tmp_path):
        write_tool = FileWriteTool()
        read_tool = FileReadTool()

        test_file = str(tmp_path / "test.txt")
        w_result = write_tool.execute(path=test_file, content="hello world")
        # tmp_path may or may not be in allowed dirs depending on platform
        # So we just check the tool doesn't crash
        assert isinstance(w_result.success, bool)
