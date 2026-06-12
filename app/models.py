from flask_login import UserMixin


class User(UserMixin):
    def __init__(self, id, login, role):
        self.id = id
        self.login = login
        self.role = role

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_moderator(self):
        return self.role in ('admin', 'moderator')

    @staticmethod
    def get(user_id):
        from app.database import get_db
        conn = get_db()
        user = conn.execute(
            "SELECT id, login, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        conn.close()
        if user:
            return User(user['id'], user['login'], user['role'])
        return None
