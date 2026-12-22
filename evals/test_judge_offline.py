"""Run from SanskritKaraoke root. Uses only synthetic pipeline results."""
import asyncio, json, os, runpy, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, Mock
from types import SimpleNamespace

root = Path(__file__).resolve().parents[1]
cases = json.loads((root / "evals/golden/cases.json").read_text(encoding="utf8"))
phases = [c["expected"]["phase"] for c in cases]
errors = ["", "Meter must be identified", "must not contain spaces", "",
          "Missing mandatory field: s2", "already exists", "Invalid characters", "Data validation error"]

async def reply(item, config):
    i = next(i for i,c in enumerate(cases) if c['input']==item)
    return dict(current_phase=phases[i], errors=[errors[i]],
                verse=dict(translation=dict(ru='а'*21), tags=['x','y']))

provider = Mock(side_effect=AssertionError("unexpected model call"))
modules = {"dotenv":SimpleNamespace(load_dotenv=lambda:None),
           "agents.teaching_pipeline.graph":SimpleNamespace(pipeline=SimpleNamespace(ainvoke=reply)),
           "agents.teaching_pipeline.llm":SimpleNamespace(call_llm=provider)}
class GoldenJudgeTest(unittest.TestCase):
    def test_scoring(self):
        cwd=Path.cwd()
        original_path = sys.path[:]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,modules), patch.dict(os.environ,{},clear=True):
            ns=runpy.run_path(str(root / 'evals/judge.py'))
            try:
                os.chdir(tmp)
                Path('evals/golden').mkdir(parents=True)
                def run(expected, skipped):
                    Path('evals/golden/cases.json').write_text(json.dumps(cases))
                    assert asyncio.run(ns['run_eval']())==expected
                    results=json.loads(Path('evals/report.json').read_text())
                    assert len(results)==8 and sum(x['pass'] is None for x in results)==skipped
                    assert sum(x['pass'] is False for x in results)==expected
                    provider.assert_not_called()
                run(0,2)
                os.environ['GEMINI_API_KEY']='fake'
                run(0,0)
                with patch.dict(cases[0]["expected"], phase="wrong"):
                    run(1,0)
                errors[1]='wrong'
                run(1,0)
                errors[1]="Meter must be identified"
                assert not ns['_run_check']('unknown',{})[0]
                assert not ns['_run_check'](cases[0]['expected']['checks'][1],{'verse':{'translation':{'ru':'а'*20}}})[0]
                print('PASS: keyed, unkeyed, mismatch, unknown check, length boundary')
            finally:
                os.chdir(cwd)
                sys.path[:] = original_path

if __name__ == "__main__":
    unittest.main()
