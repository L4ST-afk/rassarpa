"""静态降级判据：没有引擎读数时，三条不变式仍要能判死、且不冒充主闸。

跑法：python3 tests/test_static_engines.py
"""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import static_engines  # noqa: E402


class StaticEngines(unittest.TestCase):
    def test_three_invariants_pass_on_shipped_css(self):
        result = static_engines.run()
        self.assertTrue(result["ok"], result["problems"])
        self.assertEqual(len(result["checked"]), 3)

    def test_reports_what_it_cannot_judge(self):
        # 降级必须自报丢了什么，⛔ 不许让调用方以为「全过了」。
        result = static_engines.run()
        lost = " ".join(result["lost"])
        self.assertIn("gap_em", lost)
        self.assertIn("element_delta", lost)

    def test_broken_mx_width_is_caught(self):
        css = (TOOLS / "cjk-typo.css").read_text(encoding="utf-8")
        broken = css.replace("width: .25em; height: 0;", "width: .5em; height: 0;", 1)
        self.assertNotEqual(broken, css, "变异没落上，用例失去区分力")
        result = static_engines.run(broken)
        self.assertFalse(result["ok"])
        self.assertTrue(any("③" in p for p in result["problems"]))

    def test_missing_no_autospace_is_caught(self):
        css = (TOOLS / "cjk-typo.css").read_text(encoding="utf-8")
        broken = css.replace("text-autospace: no-autospace;", "", 1)
        self.assertNotEqual(broken, css)
        result = static_engines.run(broken)
        self.assertFalse(result["ok"])
        self.assertTrue(any("①" in p for p in result["problems"]))

    def test_commented_out_declaration_does_not_count(self):
        # 注释里的示例值不是声明——判据不能被一段说明文字喂饱。
        css = (TOOLS / "cjk-typo.css").read_text(encoding="utf-8")
        broken = css.replace(
            "text-autospace: no-autospace;",
            "/* text-autospace: no-autospace; */",
            1,
        )
        result = static_engines.run(broken)
        self.assertFalse(result["ok"])

    def test_check_engines_degrades_instead_of_crashing(self):
        # 主闸缺读数时转静态降级，且退出码仍表达「静态三条是否全过」。
        with self.subTest("empty results dir"):
            import tempfile
            with tempfile.TemporaryDirectory() as td:
                r = subprocess.run(
                    [sys.executable, str(TOOLS / "check_engines.py"), td],
                    capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("静态降级", r.stdout)
                self.assertIn("判不了", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
