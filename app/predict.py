import os
import joblib
from flask import current_app


def _get_model_dir():
    try:
        return current_app.config.get('MODEL_DIR', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models'))
    except RuntimeError:
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')


def predict_text(text, model_name='nb', vectorizer_name='tfidf'):
    model_dir = _get_model_dir()
    vec_path = os.path.join(model_dir, f'vectorizer_{vectorizer_name}.pkl')
    model_path = os.path.join(model_dir, f'model_{model_name}.pkl')

    if not os.path.exists(vec_path) or not os.path.exists(model_path):
        raise FileNotFoundError("Model or vectorizer not found. Train first.")

    vectorizer = joblib.load(vec_path)
    model = joblib.load(model_path)

    from app.preprocess import clean_text
    cleaned = clean_text(text)
    X = vectorizer.transform([cleaned])
    prediction = model.predict(X)[0]
    proba = model.predict_proba(X)[0]
    classes = model.classes_

    confidence = max(proba)
    label = prediction

    return {
        'label': label,
        'confidence': round(float(confidence), 4),
        'cleaned_text': cleaned
    }
