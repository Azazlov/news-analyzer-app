import os
import csv
import pandas as pd
from io import TextIOWrapper
from datetime import datetime

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app.database import get_db
from app.integrity import generate_hash, verify_integrity
from app.preprocess import clean_text
from app.predict import predict_text
from app.reports import generate_all_reports
from app.eda import generate_all_plots
from app.error_analysis import plot_confusion_matrix, analyze_errors
from app.vectorizer import get_tfidf_vectorizer, get_count_vectorizer, save_vectorizer
from sklearn.model_selection import train_test_split
from app.train import (
    train_naive_bayes, train_logistic_regression,
    evaluate_model, cross_validate, save_model
)

main_bp = Blueprint('main', __name__)
api_bp = Blueprint('api', __name__, url_prefix='/api')


def log_audit(action, object_type=None, object_id=None):
    if current_user.is_authenticated:
        conn = get_db()
        conn.execute(
            "INSERT INTO audit_log (user_id, action, object_type, object_id) VALUES (?, ?, ?, ?)",
            (current_user.id, action, object_type, object_id)
        )
        conn.commit()
        conn.close()


def require_role(*roles):
    if current_user.role not in roles:
        flash('Access denied')
        return False
    return True


@main_bp.route('/')
@login_required
def index():
    conn = get_db()
    total_news = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
    total_fake = conn.execute("SELECT COUNT(*) FROM news WHERE real_label = 'fake'").fetchone()[0]
    total_real = conn.execute("SELECT COUNT(*) FROM news WHERE real_label = 'real'").fetchone()[0]
    predicted = conn.execute("SELECT COUNT(*) FROM news WHERE predicted_label IS NOT NULL").fetchone()[0]

    status = request.args.get('status')
    search = request.args.get('search')
    page = int(request.args.get('page', 1))
    per_page = 50
    offset = (page - 1) * per_page

    query = "SELECT * FROM news"
    count_query = "SELECT COUNT(*) FROM news"
    params = []
    conditions = []

    if status:
        conditions.append("real_label = ?")
        params.append(status)

    if search:
        conditions.append("(title LIKE ? OR text LIKE ?)")
        params.extend([f'%{search}%', f'%{search}%'])

    if conditions:
        where = " WHERE " + " AND ".join(conditions)
        query += where
        count_query += where

    total = conn.execute(count_query, params).fetchone()[0]

    query += " ORDER BY id DESC LIMIT ? OFFSET ?"
    params.extend([per_page, offset])

    rows = conn.execute(query, params).fetchall()
    conn.close()

    total_pages = max(1, (total + per_page - 1) // per_page)

    return render_template('index.html', total_news=total_news, total_fake=total_fake,
                           total_real=total_real, predicted=predicted,
                           news=rows, page=page, total_pages=total_pages,
                           status=status, search=search)


@main_bp.route('/news')
@login_required
def news_list():
    return redirect(url_for('main.index'))


@main_bp.route('/predict', methods=['GET', 'POST'])
@login_required
def predict_page():
    result = None
    if request.method == 'POST':
        title = request.form.get('title', '')
        text = request.form.get('text', '')
        if not text:
            flash('Enter news text')
            return render_template('predict.html', result=None)

        try:
            prediction = predict_text(text)
            result = {
                'title': title,
                'text': text,
                'label': prediction['label'],
                'confidence': prediction['confidence'],
            }

            conn = get_db()
            hash_val = generate_hash(text)
            conn.execute(
                "INSERT INTO news (title, text, predicted_label, confidence, hash_value) VALUES (?, ?, ?, ?, ?)",
                (title, text, prediction['label'], prediction['confidence'], hash_val)
            )
            news_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            conn.execute(
                "INSERT INTO verification_logs (news_id, verifier, verdict) VALUES (?, ?, ?)",
                (news_id, current_user.login, prediction['label'])
            )
            conn.commit()
            log_audit('predict', 'news', news_id)
            conn.close()
        except FileNotFoundError as e:
            flash(str(e))
        except Exception as e:
            flash(f'Prediction error: {str(e)}')

    return render_template('predict.html', result=result)


@main_bp.route('/analytics')
@login_required
def analytics():
    reports = generate_all_reports()
    return render_template('analytics.html', reports=reports)


@main_bp.route('/users')
@login_required
def users_page():
    if not require_role('admin'):
        return redirect(url_for('main.index'))
    conn = get_db()
    users = conn.execute("SELECT id, login, role FROM users").fetchall()
    logs = conn.execute("""
        SELECT a.*, u.login as user_login
        FROM audit_log a
        LEFT JOIN users u ON a.user_id = u.id
        ORDER BY a.timestamp DESC LIMIT 200
    """).fetchall()
    conn.close()
    return render_template('users.html', users=users, logs=logs)


@main_bp.route('/import', methods=['GET', 'POST'])
@login_required
def import_csv():
    if not require_role('admin', 'moderator'):
        return redirect(url_for('main.index'))

    imported = 0
    errors = []
    result = None

    if request.method == 'POST':
        if 'file' in request.files and request.files['file'].filename:
            file = request.files.get('file')
            if not file.filename.endswith('.csv'):
                flash('Please upload a CSV file')
                return render_template('import.html')

            stream = TextIOWrapper(file.stream, encoding='utf-8')
            reader = csv.DictReader(stream)

            required = {'title', 'text'}
            if not required.issubset(reader.fieldnames or []):
                flash('CSV must contain at least "title" and "text" columns')
                return render_template('import.html')

            conn = get_db()
            for row in reader:
                try:
                    text = row.get('text', '').strip()
                    if not text:
                        continue
                    hash_val = generate_hash(text)

                    existing = conn.execute(
                        "SELECT id FROM news WHERE hash_value = ?", (hash_val,)
                    ).fetchone()
                    if existing:
                        continue

                    conn.execute(
                        """INSERT INTO news (title, text, source, publish_date, real_label, hash_value)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (
                            row.get('title', '').strip(),
                            text,
                            row.get('source', '').strip(),
                            row.get('publish_date', None),
                            row.get('label', '').strip().lower(),
                            hash_val
                        )
                    )
                    imported += 1
                except Exception as e:
                    errors.append(str(e))

            conn.commit()
            log_audit('import_csv', 'news', imported)
            conn.close()
            flash(f'Imported {imported} news items')
            if errors:
                flash(f'Errors: {len(errors)}')

        elif 'train' in request.form:
            vec_type = request.form.get('vectorizer', 'tfidf')
            model_type = request.form.get('model', 'nb')

            conn = get_db()
            rows = conn.execute(
                "SELECT id, text, real_label FROM news WHERE real_label IS NOT NULL"
            ).fetchall()
            conn.close()

            if len(rows) < 100:
                flash(f'Not enough labeled data: {len(rows)} samples (need min 100)')
                return render_template('import.html')

            df = pd.DataFrame(rows, columns=['id', 'text', 'real_label'])
            df['cleaned'] = df['text'].apply(clean_text)

            train_df, test_df = train_test_split(
                df, test_size=0.2, random_state=42, stratify=df['real_label']
            )

            if vec_type == 'tfidf':
                vectorizer = get_tfidf_vectorizer()
            else:
                vectorizer = get_count_vectorizer()

            X_train = vectorizer.fit_transform(train_df['cleaned'])
            X_test = vectorizer.transform(test_df['cleaned'])
            y_train = train_df['real_label'].values
            y_test = test_df['real_label'].values

            if model_type == 'nb':
                model = train_naive_bayes(X_train, y_train)
                model_name = 'nb'
            else:
                model = train_logistic_regression(X_train, y_train)
                model_name = 'lr'

            metrics = evaluate_model(model, X_test, y_test)
            cv_results = cross_validate(model, X_train, y_train)

            X_all = vectorizer.fit_transform(df['cleaned'])
            final_model = train_naive_bayes(X_all, df['real_label'].values) if model_type == 'nb' else train_logistic_regression(X_all, df['real_label'].values)
            save_model(final_model, model_name)
            save_vectorizer(vectorizer, vec_type)

            proba = final_model.predict_proba(X_all)
            df['predicted_label'] = final_model.predict(X_all)
            df['confidence'] = [max(p) for p in proba]

            conn = get_db()
            for _, row in df.iterrows():
                conn.execute(
                    "UPDATE news SET predicted_label = ?, confidence = ? WHERE id = ?",
                    (row['predicted_label'], row['confidence'], row['id'])
                )
            conn.commit()
            conn.close()

            error_analysis = analyze_errors(df)

            labels = sorted(set(y_test))
            cm_path = plot_confusion_matrix(metrics['confusion_matrix'], labels)

            result = {
                'model': model_name,
                'vectorizer': vec_type,
                'samples': len(df),
                'metrics': metrics,
                'cv': cv_results,
                'error_analysis': error_analysis,
                'cm_plot': cm_path,
            }

            log_audit('train_model', 'model', 0)
            flash('Model trained successfully')

    return render_template('import.html', imported=imported, result=result)


@main_bp.route('/verify/<int:news_id>')
@login_required
def verify_news(news_id):
    if not require_role('admin', 'moderator'):
        return redirect(url_for('main.index'))

    conn = get_db()
    news = conn.execute("SELECT * FROM news WHERE id = ?", (news_id,)).fetchone()
    if not news:
        flash('News not found')
        return redirect(url_for('main.news_list'))

    is_valid, current_hash = verify_integrity(news['text'], news['hash_value'])
    conn.close()
    return render_template('verify.html', news=news, is_valid=is_valid, current_hash=current_hash)


@main_bp.route('/update_verdict/<int:news_id>', methods=['POST'])
@login_required
def update_verdict(news_id):
    if not require_role('admin', 'moderator'):
        flash('Access denied')
        return redirect(url_for('main.index'))

    new_verdict = request.form.get('verdict')
    if new_verdict not in ('fake', 'real'):
        flash('Invalid verdict')
        return redirect(url_for('main.verify_news', news_id=news_id))

    conn = get_db()
    conn.execute(
        "UPDATE news SET predicted_label = ? WHERE id = ?",
        (new_verdict, news_id)
    )
    conn.execute(
        "INSERT INTO verification_logs (news_id, verifier, verdict) VALUES (?, ?, ?)",
        (news_id, current_user.login, new_verdict)
    )
    conn.commit()
    log_audit('update_verdict', 'news', news_id)
    conn.close()
    flash('Verdict updated')
    return redirect(url_for('main.verify_news', news_id=news_id))


@main_bp.route('/user/<int:user_id>/role', methods=['POST'])
@login_required
def update_role(user_id):
    if not require_role('admin'):
        flash('Access denied')
        return redirect(url_for('main.index'))

    new_role = request.form.get('role')
    if new_role not in ('viewer', 'moderator', 'admin'):
        flash('Invalid role')
        return redirect(url_for('main.users_page'))

    conn = get_db()
    conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
    conn.commit()
    log_audit('update_role', 'user', user_id)
    conn.close()
    flash('Role updated')
    return redirect(url_for('main.users_page'))


@main_bp.route('/reports')
@login_required
def reports_page():
    return redirect(url_for('main.analytics'))


@main_bp.route('/audit')
@login_required
def audit_page():
    return redirect(url_for('main.users_page'))


@main_bp.route('/train', methods=['GET', 'POST'])
@login_required
def train_page():
    return redirect(url_for('main.import_csv'))


@main_bp.route('/export')
@login_required
def export_plots():
    conn = get_db()
    rows = conn.execute(
        "SELECT text, real_label, predicted_label, source FROM news WHERE real_label IS NOT NULL"
    ).fetchall()
    conn.close()

    if not rows:
        flash('No data for EDA')
        return redirect(url_for('main.analytics'))

    df = pd.DataFrame(rows, columns=['text', 'real_label', 'predicted_label', 'source'])
    df['cleaned'] = df['text'].apply(clean_text)
    plots = generate_all_plots(df)
    reports = generate_all_reports()
    return render_template('analytics.html', plots=plots, reports=reports)


# --- API ---

@api_bp.route('/predict', methods=['POST'])
def api_predict():
    data = request.get_json()
    if not data or 'text' not in data:
        return jsonify({'error': 'Missing text field'}), 400
    try:
        result = predict_text(data['text'])
        return jsonify({
            'label': result['label'],
            'confidence': result['confidence']
        })
    except FileNotFoundError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/news', methods=['GET'])
def api_news():
    conn = get_db()
    status = request.args.get('status')
    query = "SELECT id, title, source, publish_date, real_label, predicted_label, confidence, hash_value FROM news"
    params = []
    if status:
        query += " WHERE real_label = ?"
        params.append(status)
    query += " ORDER BY id DESC LIMIT 100"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@api_bp.route('/audit', methods=['GET'])
def api_audit():
    conn = get_db()
    rows = conn.execute("""
        SELECT a.*, u.login as user_login
        FROM audit_log a
        LEFT JOIN users u ON a.user_id = u.id
        ORDER BY a.timestamp DESC LIMIT 100
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
