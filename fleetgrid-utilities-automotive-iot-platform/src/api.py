from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title='Domain Scoring API', version='1.0.0')

class ScoreRequest(BaseModel):
    value: float
    secondary_value: float = 0
    risk_context: str = 'LOW'

@app.post('/score')
def score(req: ScoreRequest):
    points = req.value / 10000 + req.secondary_value
    if req.risk_context.upper() == 'HIGH':
        points += 5
    band = 'HIGH' if points >= 10 else 'MEDIUM' if points >= 5 else 'LOW'
    return {'score': round(points, 2), 'risk_band': band}
