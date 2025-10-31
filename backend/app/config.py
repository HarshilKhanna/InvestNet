from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv
import os

# Load from both files if present
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"), override=False)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "env"), override=True)


class Settings(BaseSettings):
	neo4j_uri: str = Field(alias="NEO4J_URI", default="bolt://localhost:7687")
	neo4j_user: str = Field(alias="NEO4J_USER", default="neo4j")
	neo4j_password: str = Field(alias="NEO4J_PASSWORD", default="password")

	openai_api_key: str | None = Field(alias="OPENAI_API_KEY", default=None)
	azure_openai_api_key: str | None = Field(alias="AZURE_OPENAI_API_KEY", default=None)
	azure_openai_endpoint: str | None = Field(alias="AZURE_OPENAI_ENDPOINT", default=None)
	azure_openai_api_version: str | None = Field(alias="AZURE_OPENAI_API_VERSION", default=None)
	llm_deployment_name: str | None = Field(alias="LLM_DEPLOYMENT_NAME", default=None)

	embedding_model: str | None = Field(alias="EMBEDDING_MODEL", default=None)
	embedding_endpoint: str | None = Field(alias="EMBEDDING_ENDPOINT", default=None)
	embedding_api_version: str | None = Field(alias="EMBEDDING_API_VERSION", default=None)

	app_host: str = Field(alias="APP_HOST", default="0.0.0.0")
	app_port: int = Field(alias="APP_PORT", default=8000)
	app_reload: bool = Field(alias="APP_RELOAD", default=True)

	class Config:
		env_file = ".env"
		extra = "ignore"


settings = Settings()
