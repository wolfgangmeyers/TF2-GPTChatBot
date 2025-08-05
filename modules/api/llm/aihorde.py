import asyncio
import hashlib
import time
from typing import Dict, Optional, List
import aiohttp
import requests
from dataclasses import dataclass

from config import config
from modules.api.llm.base import LLMProvider
from modules.logs import main_logger
from modules.typing import MessageHistory

@dataclass
class AIHordeRequest:
    """Represents an AI Horde generation request"""
    id: str
    kudos: float
    eta: Optional[int] = None
    queue_position: Optional[int] = None
    
@dataclass
class AIHordeResponse:
    """Represents a completed AI Horde generation"""
    text: str
    model: str
    worker_name: str
    kudos_cost: float

class AIHordeLLMProvider(LLMProvider):
    """AI Horde LLM Provider implementation"""
    
    BASE_URL = "https://aihorde.net/api/v2"
    POLL_INTERVAL = 2  # Poll every 2 seconds
    
    @staticmethod
    def get_completion_text(
        message_array: MessageHistory, 
        username: str, 
        model: str, 
        settings: Optional[Dict]
    ) -> str:
        """
        Main entry point for text generation via AI Horde.
        Implements async request/poll/retrieve pattern.
        """
        # Convert message history to single prompt
        prompt = AIHordeLLMProvider._build_prompt(message_array)
        
        # Submit request
        request = AIHordeLLMProvider._submit_request(prompt, username, model, settings)
        if not request:
            return "Error: Failed to submit request to AI Horde"
        
        # Poll for completion
        response = AIHordeLLMProvider._poll_for_completion(request.id)
        if not response:
            return "Error: Request timed out or failed"
        
        # Log usage
        main_logger.info(
            f"AI Horde generation complete - Model: {response.model}, "
            f"Worker: {response.worker_name}, Kudos: {response.kudos_cost}"
        )
        
        return response.text
    
    @staticmethod
    def _build_prompt(message_array: MessageHistory) -> str:
        """Convert message history to a single prompt string"""
        prompt_parts = []
        
        for message in message_array:
            role = message.get("role", "")
            content = message.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"User: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        # Add final "Assistant:" to prompt completion
        prompt_parts.append("Assistant:")
        
        return "\n\n".join(prompt_parts)
    
    @staticmethod
    def _submit_request(
        prompt: str, 
        username: str, 
        model: str, 
        settings: Optional[Dict]
    ) -> Optional[AIHordeRequest]:
        """Submit generation request to AI Horde"""
        
        # Get API key from config
        api_key = getattr(config, 'AIHORDE_API_KEY', '0000000000')
        
        # Build request payload
        payload = {
            "prompt": prompt,
            "params": AIHordeLLMProvider._build_params(settings),
            "models": [model] if model else [],
            "trusted_workers": False,
            "slow_workers": True,
            "workers": []
        }
        
        # Add webhook if configured
        webhook_url = settings.get("webhook") if settings else None
        if webhook_url:
            payload["webhook"] = webhook_url
        
        headers = {
            "apikey": api_key,
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                f"{AIHordeLLMProvider.BASE_URL}/generate/text/async",
                json=payload,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            return AIHordeRequest(
                id=data["id"],
                kudos=data.get("kudos", 0),
                queue_position=data.get("queue_position")
            )
            
        except requests.exceptions.RequestException as e:
            main_logger.error(f"Failed to submit AI Horde request: {e}")
            return None
    
    @staticmethod
    def _build_params(settings: Optional[Dict]) -> Dict:
        """Build generation parameters from settings"""
        default_params = {
            "n": 1,
            "max_length": 256,
            "max_context_length": 2048,
            "temperature": 0.7,
            "top_p": 0.9,
            "top_k": 40,
            "repetition_penalty": 1.1,
            "use_default_badwordsids": True,
            "stop_sequence": ["\\n\\n", "User:", "###"]
        }
        
        if settings:
            # Map common settings to AI Horde params
            if "max_tokens" in settings:
                default_params["max_length"] = settings["max_tokens"]
            if "temperature" in settings:
                default_params["temperature"] = settings["temperature"]
            if "top_p" in settings:
                default_params["top_p"] = settings["top_p"]
            if "stop" in settings:
                default_params["stop_sequence"] = settings["stop"]
            
            # Allow direct param overrides
            if "aihorde_params" in settings:
                default_params.update(settings["aihorde_params"])
        
        return default_params
    
    @staticmethod
    def _poll_for_completion(request_id: str) -> Optional[AIHordeResponse]:
        """Poll AI Horde for request completion"""
        api_key = getattr(config, 'AIHORDE_API_KEY', '0000000000')
        headers = {"apikey": api_key}
        
        start_time = time.time()
        last_queue_position = None
        timeout = getattr(config, 'AIHORDE_TIMEOUT', 120)
        
        while time.time() - start_time < timeout:
            try:
                response = requests.get(
                    f"{AIHordeLLMProvider.BASE_URL}/generate/text/status/{request_id}",
                    headers=headers,
                    timeout=10
                )
                response.raise_for_status()
                
                data = response.json()
                
                # Check if request is done
                if data.get("done"):
                    generations = data.get("generations", [])
                    if generations:
                        gen = generations[0]
                        return AIHordeResponse(
                            text=gen["text"],
                            model=gen["model"],
                            worker_name=gen["worker_name"],
                            kudos_cost=data.get("kudos", 0)
                        )
                
                # Check if request faulted
                if data.get("faulted"):
                    main_logger.error("AI Horde request faulted")
                    return None
                
                # Log queue position if changed
                queue_pos = data.get("queue_position")
                if queue_pos and queue_pos != last_queue_position:
                    main_logger.debug(f"AI Horde queue position: {queue_pos}")
                    last_queue_position = queue_pos
                
                # Wait before next poll
                time.sleep(AIHordeLLMProvider.POLL_INTERVAL)
                
            except requests.exceptions.RequestException as e:
                main_logger.error(f"Error polling AI Horde status: {e}")
                time.sleep(AIHordeLLMProvider.POLL_INTERVAL)
        
        main_logger.error(f"AI Horde request timed out after {timeout}s")
        return None

    @staticmethod
    async def get_available_models() -> List[Dict]:
        """Get list of available models from AI Horde"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{AIHordeLLMProvider.BASE_URL}/status/models?type=text"
                ) as response:
                    if response.status == 200:
                        models = await response.json()
                        # Sort by worker count (availability)
                        return sorted(models, key=lambda x: x.get("count", 0), reverse=True)
        except Exception as e:
            main_logger.error(f"Failed to fetch AI Horde models: {e}")
        
        return []

    @staticmethod
    async def get_worker_stats() -> Dict:
        """Get aggregate worker statistics"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{AIHordeLLMProvider.BASE_URL}/workers?type=text"
                ) as response:
                    if response.status == 200:
                        workers = await response.json()
                        
                        # Calculate aggregate stats
                        online_workers = [w for w in workers if w.get("online")]
                        total_threads = sum(w.get("threads", 0) for w in online_workers)
                        total_models = set()
                        for w in online_workers:
                            total_models.update(w.get("models", []))
                        
                        return {
                            "online_workers": len(online_workers),
                            "total_threads": total_threads,
                            "unique_models": len(total_models),
                            "models": list(total_models)
                        }
        except Exception as e:
            main_logger.error(f"Failed to fetch AI Horde workers: {e}")
        
        return {
            "online_workers": 0,
            "total_threads": 0,
            "unique_models": 0,
            "models": []
        }