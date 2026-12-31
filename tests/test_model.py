"""The model in the app must give the scores of the study. Needs the files in model/."""

import pandas as pd
import pytest
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from app.config import BASE_DIR, Config
from app.services.inference import Predictor
from app.services.preprocessing import normalize_text


def test_normalisation():
    assert normalize_text("Tak dpt 😂😂 @user12 https://a.my") == "tidak dapat [gelak] [gelak]"


@pytest.mark.skipif(not (Config.MODEL_DIR / "model_weights.pt").exists(), reason="model files not downloaded")
def test_scores_on_the_test_split():
    data = pd.read_csv(BASE_DIR / "data" / "labelled" / "budi95_dataset.csv")
    _, test = train_test_split(
        data, test_size=0.15, random_state=42, stratify=data["aspect"] + "_" + data["sentiment"]
    )
    predictions = Predictor(Config.MODEL_DIR).predict(test["comment"].tolist())
    aspect = f1_score(test["aspect"], [p["aspect"] for p in predictions], average="macro")
    sentiment = f1_score(test["sentiment"], [p["sentiment"] for p in predictions], average="macro")
    assert len(test) == 450
    assert aspect == pytest.approx(0.7381, abs=0.002)
    assert sentiment == pytest.approx(0.6870, abs=0.002)
