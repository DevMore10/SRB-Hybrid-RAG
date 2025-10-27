"""
Gemini LLM client for response generation.
"""

from typing import Generator, Optional, Dict, Any
from loguru import logger
import google.generativeai as genai


class GeminiClient:
    """
    Google Gemini LLM client for RAG response generation.

    Features:
    - Streaming and non-streaming generation
    - Context-aware responses
    - Citation support
    - Temperature and parameter control
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash-exp",
        temperature: float = 0.3,
        top_p: float = 0.95,
        top_k: int = 40,
        max_output_tokens: int = 2048
    ):
        """
        Initialize Gemini client.

        Args:
            api_key: Google API key
            model: Gemini model name
            temperature: Sampling temperature (0-1, lower = more deterministic)
            top_p: Nucleus sampling parameter
            top_k: Top-k sampling parameter
            max_output_tokens: Maximum tokens in response
        """
        genai.configure(api_key=api_key)

        self.model_name = model
        self.temperature = temperature
        self.top_p = top_p
        self.top_k = top_k
        self.max_output_tokens = max_output_tokens

        # Initialize model with generation config
        self.generation_config = {
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "max_output_tokens": max_output_tokens,
        }

        self.model = genai.GenerativeModel(
            model_name=model,
            generation_config=self.generation_config
        )

        logger.info(f"GeminiClient initialized with {model} (temp={temperature})")

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None
    ) -> str:
        """
        Generate response (non-streaming).

        Args:
            prompt: User prompt with context
            system_instruction: Optional system instruction

        Returns:
            Generated response text
        """
        try:
            # Create chat session
            chat = self.model.start_chat(history=[])

            # Add system instruction if provided
            if system_instruction:
                full_prompt = f"{system_instruction}\n\n{prompt}"
            else:
                full_prompt = prompt

            # Generate response
            response = chat.send_message(full_prompt)

            logger.info(f"Generated response ({len(response.text)} chars)")
            return response.text

        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            raise

    def generate_stream(
        self,
        prompt: str,
        system_instruction: Optional[str] = None
    ) -> Generator[str, None, None]:
        """
        Generate response with streaming.

        Args:
            prompt: User prompt with context
            system_instruction: Optional system instruction

        Yields:
            Response chunks as they're generated
        """
        try:
            # Create chat session
            chat = self.model.start_chat(history=[])

            # Add system instruction if provided
            if system_instruction:
                full_prompt = f"{system_instruction}\n\n{prompt}"
            else:
                full_prompt = prompt

            # Generate response with streaming
            response = chat.send_message(full_prompt, stream=True)

            token_count = 0
            for chunk in response:
                if chunk.text:
                    token_count += len(chunk.text.split())
                    yield chunk.text

            logger.info(f"Streamed response (~{token_count} tokens)")

        except Exception as e:
            logger.error(f"Gemini streaming error: {e}")
            raise

    def generate_with_context(
        self,
        query: str,
        context: str,
        system_instruction: str,
        stream: bool = False
    ) -> str | Generator[str, None, None]:
        """
        Generate response with retrieval context.

        Args:
            query: User query
            context: Retrieved context (formatted)
            system_instruction: System instruction for the assistant
            stream: Whether to stream the response

        Returns:
            Generated response (str) or streaming generator
        """
        # Build full prompt
        full_prompt = f"""CONTEXT:
{context}

QUESTION:
{query}

Please answer the question using only the information provided in the context above.
Include citations using [Page X] format when referencing specific information.
"""

        if stream:
            return self.generate_stream(full_prompt, system_instruction)
        else:
            return self.generate(full_prompt, system_instruction)

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Text to count

        Returns:
            Approximate token count
        """
        try:
            result = self.model.count_tokens(text)
            return result.total_tokens
        except Exception as e:
            logger.warning(f"Token counting failed: {e}")
            # Fallback: rough approximation (1 token ≈ 4 chars)
            return len(text) // 4
