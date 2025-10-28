"""
Centralized AI Model Configuration.

Update model versions here instead of scattered across codebase.
"""

from typing import Dict, Any


class ModelConfig:
    """AI model configuration and version management."""
    
    # === Gemini Models ===
    GEMINI_PRO = "gemini-exp-1206"           # Gemini 2.5 Pro (experimental)
    GEMINI_FLASH = "gemini-2.0-flash-exp-1206"  # Gemini 2.0 Flash (latest)
    GEMINI_FLASH_THINKING = "gemini-2.0-flash-thinking-exp-1219"  # With reasoning
    
    # === Voyage Models ===
    VOYAGE_LARGE = "voyage-3-large"          # 1024 dimensions
    VOYAGE_LITE = "voyage-3-lite"            # 512 dimensions (faster)
    
    # === Jina Models ===
    JINA_RERANKER = "jina-reranker-v2-base-multilingual"
    JINA_EMBEDDINGS = "jina-embeddings-v3"
    
    # === Model Selection for Tasks ===
    
    @staticmethod
    def get_graph_building_model() -> str:
        """
        Model for knowledge graph construction.
        Requires: Strong reasoning, entity extraction, relationship detection.
        """
        return ModelConfig.GEMINI_PRO  # Use Pro for complex graph building
    
    @staticmethod
    def get_rag_generation_model() -> str:
        """
        Model for RAG answer generation.
        Requires: Fast, accurate, good instruction following.
        """
        return ModelConfig.GEMINI_FLASH  # Flash is good enough + faster
    
    @staticmethod
    def get_embedding_model() -> str:
        """
        Model for text embeddings.
        Requires: High quality, good retrieval performance.
        """
        return ModelConfig.VOYAGE_LARGE  # Best quality
    
    @staticmethod
    def get_reranking_model() -> str:
        """
        Model for reranking retrieved results.
        Requires: Cross-encoder, multilingual support.
        """
        return ModelConfig.JINA_RERANKER
    
    # === Model Parameters ===
    
    @staticmethod
    def get_graph_building_params() -> Dict[str, Any]:
        """Parameters for graph building LLM."""
        return {
            "temperature": 0,      # Deterministic
            "max_tokens": 4096,    # Complex outputs
            "top_p": 1.0,
        }
    
    @staticmethod
    def get_rag_generation_params() -> Dict[str, Any]:
        """Parameters for RAG generation LLM."""
        return {
            "temperature": 0.7,    # Slightly creative
            "max_tokens": 2048,    # Concise answers
            "top_p": 0.95,
        }
    
    @staticmethod
    def get_embedding_params() -> Dict[str, Any]:
        """Parameters for embeddings."""
        return {
            "input_type": "document",  # For indexing
            "truncation": True,
        }


# === Convenience Functions ===

def get_model_for_task(task: str) -> str:
    """
    Get recommended model for a specific task.
    
    Args:
        task: One of: graph_building, rag_generation, embeddings, reranking
        
    Returns:
        Model name/ID
    """
    task_map = {
        "graph_building": ModelConfig.get_graph_building_model(),
        "rag_generation": ModelConfig.get_rag_generation_model(),
        "embeddings": ModelConfig.get_embedding_model(),
        "reranking": ModelConfig.get_reranking_model(),
    }
    
    return task_map.get(task, ModelConfig.GEMINI_FLASH)


def get_params_for_task(task: str) -> Dict[str, Any]:
    """
    Get recommended parameters for a specific task.
    
    Args:
        task: One of: graph_building, rag_generation, embeddings
        
    Returns:
        Parameter dictionary
    """
    params_map = {
        "graph_building": ModelConfig.get_graph_building_params(),
        "rag_generation": ModelConfig.get_rag_generation_params(),
        "embeddings": ModelConfig.get_embedding_params(),
    }
    
    return params_map.get(task, {})


# === Model Info ===

MODEL_INFO = {
    ModelConfig.GEMINI_PRO: {
        "name": "Gemini 2.5 Pro",
        "provider": "Google",
        "context_window": 2_000_000,
        "cost_per_1k_input": 0.00125,
        "cost_per_1k_output": 0.005,
        "best_for": "Complex reasoning, graph building, analysis",
    },
    ModelConfig.GEMINI_FLASH: {
        "name": "Gemini 2.0 Flash",
        "provider": "Google",
        "context_window": 1_000_000,
        "cost_per_1k_input": 0.0,  # Free tier available
        "cost_per_1k_output": 0.0,
        "best_for": "Fast generation, RAG, high throughput",
    },
    ModelConfig.VOYAGE_LARGE: {
        "name": "Voyage 3 Large",
        "provider": "Voyage AI",
        "dimensions": 1024,
        "cost_per_1m_tokens": 0.12,
        "best_for": "High-quality embeddings, retrieval",
    },
}


def print_model_info():
    """Print information about all configured models."""
    print("🤖 AI Model Configuration")
    print("=" * 60)
    print("")
    
    print("Graph Building:", ModelConfig.get_graph_building_model())
    print("RAG Generation:", ModelConfig.get_rag_generation_model())
    print("Embeddings:    ", ModelConfig.get_embedding_model())
    print("Reranking:     ", ModelConfig.get_reranking_model())
    print("")
    
    print("Detailed Info:")
    for model_id, info in MODEL_INFO.items():
        print(f"\n{info['name']} ({model_id})")
        print(f"  Provider: {info['provider']}")
        if 'context_window' in info:
            print(f"  Context: {info['context_window']:,} tokens")
        if 'dimensions' in info:
            print(f"  Dimensions: {info['dimensions']}")
        print(f"  Best for: {info['best_for']}")


if __name__ == "__main__":
    print_model_info()
