"""
Advanced Hybrid LLM Service - Production Version
Uses REST API (no AFC) for text generation tasks
"""

from config import client, GOOGLE_API_KEY
from prompts import PROMPTS
from google.genai import types
import requests
import logging
from typing import Optional, Dict, Any

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class HybridGeminiService:
    """Intelligent LLM service that chooses between SDK and REST API"""
    
    def __init__(self, api_key: str, sdk_client):
        self.api_key = api_key
        self.client = sdk_client
        self.model_name = "gemini-2.5-flash"
        self.rest_endpoint = (
            f"https://generativelanguage.googleapis.com/v1/models/"
            f"{self.model_name}:generateContent"
        )
        logger.info(f"✅ HybridGeminiService initialized with model: {self.model_name}")
    
    def generate(
        self, 
        prompt_key: str, 
        context_vars: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        force_mode: Optional[str] = None
    ) -> str:
        """Generate content with intelligent mode selection"""
        try:
            if prompt_key not in PROMPTS:
                logger.error(f"Prompt key '{prompt_key}' not found")
                return f"⚠️ Prompt key '{prompt_key}' not found."

            prompt_config = PROMPTS[prompt_key]
            prompt_template = prompt_config["prompt"]
            final_prompt = (
                prompt_template.format(**context_vars) 
                if context_vars 
                else prompt_template
            )
            
            max_output_tokens = max_tokens or prompt_config.get("max_tokens", 2048)
            
            use_rest = self._should_use_rest(prompt_key, force_mode)
            mode = "REST API" if use_rest else "SDK"
            
            logger.info(
                f"🚀 Generating '{prompt_key}' | "
                f"Mode: {mode} | "
                f"Tokens: {max_output_tokens}"
            )
            
            if use_rest:
                return self._generate_rest(final_prompt, max_output_tokens)
            else:
                return self._generate_sdk(final_prompt, max_output_tokens)
                
        except Exception as e:
            logger.error(f"❌ Generation failed: {e}", exc_info=True)
            return f"⚠️ Gemini Error: {e}"
    
    def _should_use_rest(self, prompt_key: str, force_mode: Optional[str]) -> bool:
        """Decide whether to use REST API or SDK"""
        if force_mode == "rest":
            return True
        if force_mode == "sdk":
            return False
        
        # Use REST for text-only tasks (avoids AFC in v1beta)
        text_generation_tasks = [
            "summary",
            "question_answering", 
            "suggest_topics",
            "generate_titles",
            "generate_blog_ideas",
            "generate_article"
        ]
        
        return prompt_key in text_generation_tasks
    
    def _generate_rest(self, prompt: str, max_tokens: int) -> str:
        """Generate using REST API (v1 endpoint - no AFC)"""
        try:
            url = f"{self.rest_endpoint}?key={self.api_key}"
            
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "temperature": 0.3,
                    "topP": 1.0,
                    "topK": 40
                }
            }
            
            headers = {"Content-Type": "application/json"}
            
            response = requests.post(
                url, 
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            return self._extract_text_rest(result)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"REST API request failed: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            raise
    
    def _generate_sdk(self, prompt: str, max_tokens: int) -> str:
        """Generate using Google GenAI SDK (for future advanced features)"""
        try:
            config = types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=max_tokens,
                top_p=1.0,
                top_k=40,
            )
            
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config
            )
            
            return self._extract_text_sdk(response)
            
        except Exception as e:
            logger.error(f"SDK request failed: {e}")
            raise
    
    def _extract_text_rest(self, response_json: dict) -> str:
        """Extract text from REST API JSON response"""
        full_text = ""
        finish_reason = "UNKNOWN"
        
        if "candidates" in response_json:
            for candidate in response_json["candidates"]:
                finish_reason = candidate.get("finishReason", "UNKNOWN")
                
                if "content" in candidate and "parts" in candidate["content"]:
                    for part in candidate["content"]["parts"]:
                        if "text" in part:
                            full_text += part["text"]
        
        logger.info(
            f"✅ REST Response | "
            f"{len(full_text)} chars | "
            f"Finish: {finish_reason}"
        )
        
        if not full_text:
            logger.warning("No text extracted from REST response")
            return "No response generated"
        
        return full_text.strip()
    
    def _extract_text_sdk(self, response) -> str:
        """Extract text from SDK response object"""
        full_text = ""
        finish_reason = "UNKNOWN"
        
        if hasattr(response, 'candidates') and response.candidates:
            for candidate in response.candidates:
                finish_reason = str(getattr(candidate, 'finish_reason', 'UNKNOWN'))
                
                if hasattr(candidate, 'content') and candidate.content:
                    parts = getattr(candidate.content, 'parts', [])
                    for part in parts:
                        if hasattr(part, 'text'):
                            full_text += part.text
        
        logger.info(
            f"✅ SDK Response | "
            f"{len(full_text)} chars | "
            f"Finish: {finish_reason}"
        )
        
        if not full_text:
            logger.warning("No text extracted from SDK response")
            return "No response generated"
        
        return full_text.strip()


# Initialize the hybrid service
_hybrid_service = HybridGeminiService(
    api_key=GOOGLE_API_KEY,
    sdk_client=client
)


def call_gemini(prompt_key, context_vars=None, max_tok=None):
    """Main entry point - maintains backward compatibility"""
    return _hybrid_service.generate(
        prompt_key=prompt_key,
        context_vars=context_vars,
        max_tokens=max_tok
    )


def get_service() -> HybridGeminiService:
    """Get the hybrid service instance for advanced usage"""
    return _hybrid_service
