"""
Configuration management for the SRB RAG system.
Uses pydantic-settings to load configuration from environment variables.
"""

from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    # API Keys
    voyage_api_key: str = Field(..., description="Voyage AI API key for embeddings")
    gemini_api_key: str = Field(..., description="Google Gemini API key for LLM")
    jina_api_key: str = Field(..., description="Jina AI API key for reranking")
    qdrant_url: str = Field(..., description="Qdrant Cloud cluster URL")
    qdrant_api_key: str = Field(..., description="Qdrant Cloud API key")

    # Neo4j Knowledge Graph
    neo4j_uri: str = Field(..., description="Neo4j AuraDB URI (neo4j+s://...)")
    neo4j_username: str = Field(default="neo4j", description="Neo4j username")
    neo4j_password: str = Field(..., description="Neo4j password")
    neo4j_database: str = Field(default="neo4j", description="Neo4j database name")

    # Model Configuration
    voyage_model: str = Field(default="voyage-3-large", description="Voyage embedding model")
    gemini_model: str = Field(default="gemini-2.5-pro", description="Gemini model name")
    jina_model: str = Field(default="jina-reranker-v2-base-multilingual", description="Jina reranker model")

    # Vector Database Configuration
    vector_dimension: int = Field(default=1024, description="Voyage-3-Large embedding dimension")

    # Collection Names
    course_tables_collection: str = Field(default="srb_course_tables", description="Qdrant collection for course tables")
    text_chunks_collection: str = Field(default="srb_text_chunks", description="Qdrant collection for text chunks")

    # Chunking Configuration
    chunk_size: int = Field(default=800, description="Target chunk size in tokens")
    chunk_overlap: int = Field(default=150, description="Overlap between chunks in tokens")

    # Retrieval Configuration
    retrieval_top_k: int = Field(default=10, description="Number of chunks to retrieve")
    rerank_top_k: int = Field(default=5, description="Number of chunks after reranking")

    # LLM Configuration
    llm_temperature: float = Field(default=0.7, description="Temperature for LLM generation")
    llm_max_tokens: int = Field(default=2048, description="Max tokens for LLM response")

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")

    # Paths
    project_root: Path = Field(default_factory=lambda: Path(__file__).parent.parent)
    data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data")
    raw_data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data" / "raw")
    processed_data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data" / "processed")

    # PDF Configuration
    pdf_filename: str = Field(default="SRB.pdf", description="Name of the PDF file to process")
    llamaindex_json_filename: str = Field(default="SRB.json", description="LlamaIndex parsed JSON file")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @property
    def pdf_path(self) -> Path:
        """Get the full path to the PDF file."""
        return self.raw_data_dir / self.pdf_filename

    @property
    def llamaindex_json_path(self) -> Path:
        """Get the full path to the LlamaIndex JSON file."""
        return self.processed_data_dir / self.llamaindex_json_filename

    @property
    def chunks_output_path(self) -> Path:
        """Get the path for chunks.json output."""
        return self.processed_data_dir / "chunks.json"

    @property
    def tables_output_path(self) -> Path:
        """Get the path for tables.json output."""
        return self.processed_data_dir / "tables.json"

    @property
    def graph_export_path(self) -> Path:
        """Get the path for graph export Cypher file."""
        return self.processed_data_dir / "graph_export.cypher"

    def validate_paths(self) -> None:
        """Ensure all required directories exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.raw_data_dir.mkdir(parents=True, exist_ok=True)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)

    def validate_pdf_exists(self) -> bool:
        """Check if the PDF file exists."""
        return self.pdf_path.exists()


# Global settings instance
# This will be initialized when the module is imported
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get the global settings instance.
    Creates it if it doesn't exist.

    Returns:
        Settings: The application settings

    Raises:
        ValueError: If required environment variables are missing
    """
    global _settings
    if _settings is None:
        try:
            _settings = Settings()
            _settings.validate_paths()
        except Exception as e:
            raise ValueError(
                f"Failed to load settings. Please ensure .env file exists with all required variables. "
                f"Error: {str(e)}"
            )
    return _settings


def reload_settings() -> Settings:
    """
    Force reload of settings from environment.
    Useful for testing or when environment changes.

    Returns:
        Settings: The reloaded settings
    """
    global _settings
    _settings = None
    return get_settings()
