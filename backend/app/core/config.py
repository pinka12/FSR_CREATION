import os

class Settings:
    def __init__(self) -> None:
        self.mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.mongo_db = os.getenv("MONGODB_DATABASE", "insurance_claims")
        self.api_base_url = os.getenv("API_BASE_URL", "http://localhost:8000")
        self.jwt_secret = os.getenv("JWT_SECRET", "change-me")

        self.razorpay_key_id = os.getenv("RAZORPAY_KEY_ID", "")
        self.razorpay_key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
        self.razorpay_webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
        self.max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "20"))

settings = Settings()