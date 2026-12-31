"""ABSA model inference: the fine-tuned IndoBERT with two classification heads."""

import json
from pathlib import Path
from threading import Lock

import torch
from flask import current_app
from torch import nn
from transformers import AutoConfig, AutoModel, AutoTokenizer

from app.services.preprocessing import normalize_text
from app.taxonomy import ASPECTS, SENTIMENTS

BATCH_SIZE = 32
_lock = Lock()


class ModelUnavailable(RuntimeError):
    """The model files are missing or cannot be loaded."""


class ABSAModel(nn.Module):
    def __init__(self, encoder_config, dropout):
        super().__init__()
        self.encoder = AutoModel.from_config(encoder_config)
        self.dropout = nn.Dropout(dropout)
        self.aspect_classifier = nn.Linear(encoder_config.hidden_size, len(ASPECTS))
        self.sentiment_classifier = nn.Linear(encoder_config.hidden_size, len(SENTIMENTS))

    def forward(self, input_ids, attention_mask):
        output = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        # Training used the raw [CLS] vector, not the pooler output.
        cls = self.dropout(output.last_hidden_state[:, 0, :])
        return self.aspect_classifier(cls), self.sentiment_classifier(cls)


class Predictor:
    def __init__(self, model_dir):
        model_dir = Path(model_dir)
        settings = json.loads((model_dir / "model_config.json").read_text(encoding="utf-8"))
        if settings["aspect_classes"] != ASPECTS or settings["sentiment_classes"] != SENTIMENTS:
            raise ValueError("The classes in model_config.json do not match app/taxonomy.py")

        self.name = settings["model_name"]
        self.max_length = settings["max_length"]
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = ABSAModel(AutoConfig.from_pretrained(model_dir), settings["dropout_rate"])
        weights = torch.load(model_dir / "model_weights.pt", map_location="cpu", weights_only=True)
        self.model.load_state_dict(weights)
        self.model.to(self.device).eval()

    @torch.inference_mode()
    def predict(self, texts):
        results = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start:start + BATCH_SIZE]
            # Normalisation can empty a comment that is only a URL or a mention.
            tokens = self.tokenizer(
                [normalize_text(text) or text for text in batch],
                max_length=self.max_length, padding=True, truncation=True, return_tensors="pt",
            ).to(self.device)
            logits = self.model(tokens["input_ids"], tokens["attention_mask"])
            aspects, sentiments = (torch.softmax(head, dim=-1).max(dim=-1) for head in logits)
            for i in range(len(batch)):
                results.append({
                    "aspect": ASPECTS[aspects.indices[i]],
                    "sentiment": SENTIMENTS[sentiments.indices[i]],
                    "aspect_confidence": float(aspects.values[i]),
                    "sentiment_confidence": float(sentiments.values[i]),
                })
        return results


def get_predictor():
    """Load the model on first use and keep it for the life of the process."""
    with _lock:
        if "absa_predictor" not in current_app.extensions:
            model_dir = current_app.config["MODEL_DIR"]
            try:
                current_app.extensions["absa_predictor"] = Predictor(model_dir)
            except Exception as error:
                current_app.logger.exception("The ABSA model could not be loaded")
                raise ModelUnavailable(
                    "The ABSA model is not available, so no analysis was run. "
                    f'Check the files in the "{Path(model_dir).name}" folder.'
                ) from error
        return current_app.extensions["absa_predictor"]
