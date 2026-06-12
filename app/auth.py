from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from app.database import get_db
from app.models import User
from app import login_manager

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@login_manager.user_loader
def load_user(user_id):
    return User.get(int(user_id))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_input = request.form.get('login')
        password = request.form.get('password')
        conn = get_db()
        user_row = conn.execute(
            "SELECT id, login, password_hash, role FROM users WHERE login = ?",
            (login_input,)
        ).fetchone()
        conn.close()

        if user_row and check_password_hash(user_row['password_hash'], password):
            user = User(user_row['id'], user_row['login'], user_row['role'])
            login_user(user)

            conn = get_db()
            conn.execute(
                "INSERT INTO audit_log (user_id, action, object_type, object_id) VALUES (?, ?, ?, ?)",
                (user.id, 'login', 'auth', None)
            )
            conn.commit()
            conn.close()

            return redirect(url_for('main.index'))
        flash('Invalid credentials')
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    conn = get_db()
    conn.execute(
        "INSERT INTO audit_log (user_id, action, object_type, object_id) VALUES (?, ?, ?, ?)",
        (current_user.id, 'logout', 'auth', None)
    )
    conn.commit()
    conn.close()
    logout_user()
    return redirect(url_for('auth.login'))
