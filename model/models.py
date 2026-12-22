import os


class User:
    def __init__(self, email, password):
        self.email = email
        self.password = password

    @staticmethod
    def get_login_info():
        """ログインアカウントは .env の LOGIN_EMAIL・LOGIN_PASSWORD から読む。"""
        return User(os.environ.get("LOGIN_EMAIL", "demo@example.com"),
                    os.environ.get("LOGIN_PASSWORD", "demo1234"))
