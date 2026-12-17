"""测试 GUI 如何传递检索参数和展示真实的反馈记录，不创建窗口。"""

import importlib.util
from pathlib import Path
import unittest

if importlib.util.find_spec("tkinter"):
    from research_agent.desktop import TARGET, VOLUMES, command, process_text


@unittest.skipUnless(importlib.util.find_spec("tkinter"), "未安装可选窗口组件 Tkinter")
class DesktopTest(unittest.TestCase):
    def test_preset_and_offline(self):
        args = command(TARGET, True, Path("runs/new"))
        self.assertIn("--demo", args)
        self.assertIn("--local", args)
        self.assertEqual(args[args.index("--source"):], ["--source", "pmlr", "--volumes", *VOLUMES])

    def test_custom_question_is_one_argument(self):
        topic = 'Methods for "graph learning" & optimization'
        args = command(topic, False, Path("runs/new"))
        self.assertIn("--topic=" + topic, args)
        self.assertNotIn("--demo", args)

    def test_feedback_shows_gap_and_stop(self):
        data = dict(topic="graph learning", plan={"model_suggestions": ["graphs"]},
                    rounds=[{"round": 1, "actions": [], "relevant": 0,
                             "decision": "达到轮次上限", "gaps": ["delays"]}])
        result = process_text(data)
        self.assertIn("delays", result)
        self.assertIn("达到轮次上限", result)
