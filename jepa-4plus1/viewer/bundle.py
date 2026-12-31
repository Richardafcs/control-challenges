"""Pack a small offline evaluator with an explicit allowlist, excluding all Git metadata."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from summarize import summary

FILES=['LICENSE','NOTICE.md','requirements.txt','bench.py','case.py','crosscheck.py',
       'study.py','summarize.py','pack.py','policy_readable.py','docs/protocol.md',
       'assets/agilex_piper/LICENSE','assets/agilex_piper/piper.xml',
       'baseline/copula.py','eval/shifted.py','eval/holdout.py','history/sweep.py',
       'history/waypoint.py','history/replay.py','sim/env.py','sim/eval.py','sim/letters.py',
       'sim/policy.py','tests/test_controller.py','tests/test_summary.py','results/plan.json',
       'results/trials.jsonl','results/trials.jsonl.plan','results/summary.json','results/development.jsonl']
MEMBERS={'README.md':'docs/reproduce.md',**{name:name for name in FILES}}
PREFIX='jepa-evaluation/'

def bundle(path):
    r=summary(ROOT/'results/plan.json',ROOT/'results/trials.jsonl')
    if r!=json.loads((ROOT/'results/summary.json').read_text()):
        raise ValueError('regenerate summary first')
    path.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(path,'w') as z:
        for name,file in sorted(MEMBERS.items()):
            info=ZipInfo(PREFIX+name)
            info.external_attr=0o100644<<16
            z.writestr(info,(ROOT/file).read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=9)
    print('Evaluator bundle',path.stat().st_size,'bytes',len(MEMBERS),'files')

if __name__=='__main__':
    bundle(ROOT/'work/viewer/evaluation.zip')
