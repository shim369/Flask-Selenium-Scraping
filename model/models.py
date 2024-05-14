class User:
    def __init__(self, email, password):
        self.email = email
        self.password = password

    @staticmethod
    def get_login_info():
        return User("demo@example.com", "demo1234")
