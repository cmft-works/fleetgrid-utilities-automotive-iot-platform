from pathlib import Path
import sys, pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT/'src'))
from quality_engine import quality_score
def test_quality_score_math():
    assert quality_score(pd.DataFrame([{'status':'PASS'},{'status':'FAIL'}])) == 50.0
