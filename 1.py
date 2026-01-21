from src.db.repositories.user_repository import UserRepository
user_repo = UserRepository()
user_repo.create_user("temp@test.com", "passwordTest123")


# pyinstaller main.spec --clean
