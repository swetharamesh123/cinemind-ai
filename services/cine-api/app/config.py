import os
class Settings:
    database_url=os.getenv("DATABASE_URL","sqlite:///./cinemind.db")
    jwt_secret=os.getenv("JWT_SECRET","dev-only-change-me")
    cors_origins=[o.strip() for o in os.getenv("CORS_ORIGINS","http://localhost:3000").split(",") if o.strip()]
    demo_admin_email=os.getenv("DEMO_ADMIN_EMAIL","admin@cinemind.ai")
    demo_admin_password=os.getenv("DEMO_ADMIN_PASSWORD","demo1234")
    openai_api_key=os.getenv("OPENAI_API_KEY","")
    openai_base_url=os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1")
    openai_model=os.getenv("OPENAI_MODEL","gpt-4o-mini")
    tmdb_api_key=os.getenv("TMDB_API_KEY","")
    @property
    def provider(self): return "openai-compatible" if self.openai_api_key else "mock"
    @property
    def demo_mode(self): return not self.openai_api_key
settings=Settings()
