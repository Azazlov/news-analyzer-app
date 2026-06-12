from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import joblib
import os
from flask import current_app


def _get_model_dir():
    try:
        return current_app.config.get('MODEL_DIR', os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models'))
    except RuntimeError:
        return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')


def train_naive_bayes(X_train, y_train):
    model = MultinomialNB()
    model.fit(X_train, y_train)
    return model


def train_logistic_regression(X_train, y_train):
    model = LogisticRegression(max_iter=1000, random_state=42)
    model.fit(X_train, y_train)
    return model


def evaluate_model(model, X_test, y_test):
    y_pred = model.predict(X_test)
    return {
        'accuracy': accuracy_score(y_test, y_pred),
        'precision': precision_score(y_test, y_pred, pos_label='real'),
        'recall': recall_score(y_test, y_pred, pos_label='real'),
        'f1_score': f1_score(y_test, y_pred, pos_label='real'),
        'confusion_matrix': confusion_matrix(y_test, y_pred).tolist()
    }


def cross_validate(model, X, y, n_splits=5):
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring='accuracy')
    return {
        'mean_accuracy': scores.mean(),
        'std_accuracy': scores.std(),
        'scores': scores.tolist()
    }


def save_model(model, name='nb'):
    model_dir = _get_model_dir()
    os.makedirs(model_dir, exist_ok=True)
    path = os.path.join(model_dir, f'model_{name}.pkl')
    joblib.dump(model, path)
    return path


def load_model(name='nb'):
    model_dir = _get_model_dir()
    path = os.path.join(model_dir, f'model_{name}.pkl')
    return joblib.load(path)
