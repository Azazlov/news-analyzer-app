from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
import joblib
import os
from flask import current_app


def _get_model_dir():
    try:
        return current_app.config.get('MODEL_DIR', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models'))
    except RuntimeError:
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')


def get_tfidf_vectorizer():
    return TfidfVectorizer(
        max_features=15000,
        min_df=5,
        max_df=0.9,
        ngram_range=(1, 2)
    )


def get_count_vectorizer():
    return CountVectorizer(
        max_features=15000,
        ngram_range=(1, 2)
    )


def save_vectorizer(vectorizer, name='tfidf'):
    model_dir = _get_model_dir()
    os.makedirs(model_dir, exist_ok=True)
    path = os.path.join(model_dir, f'vectorizer_{name}.pkl')
    joblib.dump(vectorizer, path)
    return path


def load_vectorizer(name='tfidf'):
    model_dir = _get_model_dir()
    path = os.path.join(model_dir, f'vectorizer_{name}.pkl')
    return joblib.load(path)
