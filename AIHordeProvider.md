# AI Horde Provider Implementation Plan

## Overview

This document provides an exhaustive implementation plan for integrating AI Horde as a new LLM provider in the TF2-GPTChatBot system. AI Horde is a crowdsourced distributed cluster for text generation that operates on an asynchronous request model with a kudos-based priority system.

## Table of Contents

1. [System Architecture](#system-architecture)
2. [API Integration Details](#api-integration-details)
3. [Provider Implementation](#provider-implementation)
4. [Command Line Utilities](#command-line-utilities)
5. [Configuration](#configuration)
6. [Error Handling](#error-handling)
7. [Testing Strategy](#testing-strategy)
8. [Security Considerations](#security-considerations)
9. [Performance Optimization](#performance-optimization)
10. [Deployment](#deployment)

## System Architecture

### AI Horde Overview

AI Horde operates differently from traditional synchronous APIs like OpenAI or Groq:

1. **Asynchronous Request Model**: 
   - Submit request → Receive request ID → Poll status → Retrieve result
   - Requests enter a queue prioritized by kudos
   - Workers pick up jobs when available

2. **Kudos System**:
   - Priority mechanism (not currency)
   - Anonymous users: API key = "0000000000" (lowest priority)
   - Registered users: Get unique API key with higher priority
   - Earned by running workers or community contributions

3. **Model Distribution**:
   - Models hosted by volunteer workers
   - Dynamic availability based on online workers
   - Support for various LLMs (Llama, Pygmalion, etc.)

### Integration Architecture

```
TF2 Chat Message
    ↓
Command Controller
    ↓
AI Horde Provider
    ↓
┌─────────────────────────────────────┐
│  1. Submit Generation Request       │
│     POST /api/v2/generate/text/async│
│     → Returns request_id            │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│  2. Poll Status (with caching)      │
│     GET /api/v2/generate/text/status│
│     → Check every 1-2 seconds       │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│  3. Retrieve Generated Text         │
│     → Extract from status response  │
└─────────────────────────────────────┘
    ↓
Return to TF2 Chat
```

## API Integration Details

### Base URL
```
https://aihorde.net
```

### Authentication
- Header: `apikey: YOUR_API_KEY`
- Anonymous access: Use `apikey: 0000000000`

### Endpoints

#### 1. Submit Text Generation Request

**Endpoint**: `POST /api/v2/generate/text/async`

**Request Payload**:
```json
{
    "prompt": "string",
    "params": {
        "n": 1,
        "max_length": 512,
        "max_context_length": 2048,
        "temperature": 0.7,
        "top_p": 0.9,
        "top_k": 40,
        "repetition_penalty": 1.1,
        "typical_p": 1.0,
        "tfs": 1.0,
        "top_a": 0.0,
        "use_default_badwordsids": true,
        "stop_sequence": ["\\n", "###"],
        "min_p": 0.0,
        "smoothing_factor": 0.0,
        "dynatemp_range": 0.0,
        "dynatemp_exponent": 1.0
    },
    "models": ["model_name"],
    "workers": [],
    "worker_blacklist": false,
    "trusted_workers": false,
    "slow_workers": true,
    "allow_downgrade": false,
    "disable_batching": false,
    "webhook": null,
    "extra_source_images": [],
    "dry_run": false
}
```

**Response**:
```json
{
    "id": "request_uuid",
    "kudos": 10.5,
    "message": "Request accepted",
    "warnings": []
}
```

#### 2. Check Generation Status

**Endpoint**: `GET /api/v2/generate/text/status/{request_id}`

**Response (In Progress)**:
```json
{
    "done": false,
    "faulted": false,
    "finished": 0,
    "processing": 1,
    "restarted": 0,
    "waiting": 0,
    "queue_position": 5,
    "kudos": 10.5,
    "is_possible": true
}
```

**Response (Complete)**:
```json
{
    "done": true,
    "faulted": false,
    "finished": 1,
    "generations": [
        {
            "worker_id": "worker_uuid",
            "worker_name": "WorkerName",
            "model": "model_used",
            "state": "ok",
            "text": "Generated text response here...",
            "seed": 12345,
            "gen_metadata": []
        }
    ],
    "kudos": 10.5,
    "is_possible": true
}
```

#### 3. Get Available Models

**Endpoint**: `GET /api/v2/status/models?type=text`

**Response**:
```json
[
    {
        "name": "koboldcpp/LLaMA2-13B",
        "count": 5,
        "performance": 150.5,
        "queued": 2,
        "jobs": 100,
        "eta": 10,
        "type": "text"
    }
]
```

#### 4. Get Worker Status

**Endpoint**: `GET /api/v2/workers?type=text`

**Response**:
```json
[
    {
        "id": "worker_uuid",
        "name": "WorkerName",
        "type": "text",
        "models": ["model1", "model2"],
        "max_length": 512,
        "max_context_length": 2048,
        "requests_fulfilled": 1000,
        "kudos_rewards": 50000,
        "performance": "tokens per second",
        "threads": 1,
        "uptime": 3600,
        "maintenance_mode": false,
        "online": true
    }
]
```

### Rate Limiting
- Status endpoint has 1-second cache
- No point polling more frequently than once per second
- Implement exponential backoff for long-running requests

## Provider Implementation

### File Structure
```
modules/api/llm/aihorde.py
modules/commands/aihorde_utils.py
tests/test_aihorde_provider.py
```

### AIHordeLLMProvider Class

```python
# modules/api/llm/aihorde.py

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
    DEFAULT_TIMEOUT = 120  # 2 minutes max wait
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
        
        while time.time() - start_time < AIHordeLLMProvider.DEFAULT_TIMEOUT:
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
        
        main_logger.error(f"AI Horde request timed out after {AIHordeLLMProvider.DEFAULT_TIMEOUT}s")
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
```

### Integration with Command System

Update `modules/builder/loaders.py`:

```python
# Add to imports
from modules.api.llm.aihorde import AIHordeLLMProvider

# Add to LLM_PROVIDERS dict
LLM_PROVIDERS = {
    "open-ai": OpenAILLMProvider,
    "groq-cloud": GroqCloudLLMProvider,
    "text-generation-webui": TextGenerationWebUILLMProvider,
    "ai-horde": AIHordeLLMProvider,  # New provider
}
```

## Command Line Utilities

### AI Horde Model Discovery Tool

Create `modules/commands/aihorde_utils.py`:

```python
#!/usr/bin/env python3
"""
AI Horde utility commands for model discovery and management
"""

import asyncio
import argparse
from tabulate import tabulate
from typing import Optional

from modules.api.llm.aihorde import AIHordeLLMProvider
from modules.logs import setup_logging, main_logger

async def list_models(min_workers: int = 1, show_all: bool = False):
    """List available AI Horde models"""
    models = await AIHordeLLMProvider.get_available_models()
    
    if not show_all:
        models = [m for m in models if m.get("count", 0) >= min_workers]
    
    if not models:
        print("No models found matching criteria")
        return
    
    # Prepare table data
    table_data = []
    for model in models:
        table_data.append([
            model.get("name", "Unknown"),
            model.get("count", 0),
            f"{model.get('performance', 0):.1f}",
            model.get("queued", 0),
            model.get("eta", "N/A")
        ])
    
    headers = ["Model Name", "Workers", "Perf (t/s)", "Queued", "ETA (s)"]
    print("\n=== Available AI Horde Text Models ===")
    print(tabulate(table_data, headers=headers, tablefmt="grid"))

async def show_worker_stats():
    """Show aggregate worker statistics"""
    stats = await AIHordeLLMProvider.get_worker_stats()
    
    print("\n=== AI Horde Worker Statistics ===")
    print(f"Online Workers: {stats['online_workers']}")
    print(f"Total Threads: {stats['total_threads']}")
    print(f"Unique Models: {stats['unique_models']}")
    
    if stats['models']:
        print("\nAvailable Model Types:")
        for i, model in enumerate(sorted(stats['models'])[:20], 1):
            print(f"  {i}. {model}")
        
        if len(stats['models']) > 20:
            print(f"  ... and {len(stats['models']) - 20} more")

async def test_generation(model: Optional[str] = None, prompt: Optional[str] = None):
    """Test text generation with AI Horde"""
    if not prompt:
        prompt = "Hello! Please respond with a friendly greeting."
    
    print(f"\n=== Testing AI Horde Generation ===")
    print(f"Model: {model or 'Auto-select'}")
    print(f"Prompt: {prompt}")
    print("\nSubmitting request...")
    
    # Create message history
    messages = [
        {"role": "user", "content": prompt}
    ]
    
    settings = {
        "max_tokens": 100,
        "temperature": 0.7
    }
    
    try:
        response = AIHordeLLMProvider.get_completion_text(
            messages, 
            "test_user", 
            model or "", 
            settings
        )
        
        print(f"\nResponse: {response}")
    except Exception as e:
        print(f"\nError: {e}")

async def main():
    """Main entry point for CLI"""
    parser = argparse.ArgumentParser(
        description="AI Horde utility for TF2-GPTChatBot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all available models
  python -m modules.commands.aihorde_utils models
  
  # List models with at least 3 workers
  python -m modules.commands.aihorde_utils models --min-workers 3
  
  # Show worker statistics
  python -m modules.commands.aihorde_utils stats
  
  # Test generation with auto-selected model
  python -m modules.commands.aihorde_utils test
  
  # Test with specific model
  python -m modules.commands.aihorde_utils test --model "koboldcpp/LLaMA2-13B"
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Models command
    models_parser = subparsers.add_parser("models", help="List available models")
    models_parser.add_argument(
        "--min-workers", 
        type=int, 
        default=1,
        help="Minimum number of workers (default: 1)"
    )
    models_parser.add_argument(
        "--all", 
        action="store_true",
        help="Show all models regardless of availability"
    )
    
    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show worker statistics")
    
    # Test command
    test_parser = subparsers.add_parser("test", help="Test text generation")
    test_parser.add_argument(
        "--model",
        type=str,
        help="Specific model to use"
    )
    test_parser.add_argument(
        "--prompt",
        type=str,
        help="Custom prompt to test"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging()
    
    if args.command == "models":
        await list_models(args.min_workers, args.all)
    elif args.command == "stats":
        await show_worker_stats()
    elif args.command == "test":
        await test_generation(args.model, args.prompt)
    else:
        parser.print_help()

if __name__ == "__main__":
    asyncio.run(main())
```

### Makefile Integration

Add to `Makefile`:

```makefile
# AI Horde utilities
aihorde-models:
	python -m modules.commands.aihorde_utils models

aihorde-stats:
	python -m modules.commands.aihorde_utils stats

aihorde-test:
	python -m modules.commands.aihorde_utils test

.PHONY: aihorde-models aihorde-stats aihorde-test
```

## Configuration

### Config File Updates

Add to `cfg/config.ini`:

```ini
# AI Horde Settings
AIHORDE_API_KEY=0000000000  # Use registered API key for better priority
AIHORDE_DEFAULT_MODEL=  # Leave empty for auto-selection
AIHORDE_TIMEOUT=120  # Maximum wait time in seconds
AIHORDE_TRUSTED_WORKERS_ONLY=False
AIHORDE_ALLOW_SLOW_WORKERS=True
```

### Command Configuration

Add to `commands.yaml`:

```yaml
# AI Horde Quick Query
- name: horde
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: ""  # Auto-select based on availability
  settings:
    max_tokens: 256
    temperature: 0.7
    aihorde_params:
      repetition_penalty: 1.1
      top_k: 40

# AI Horde with specific model
- name: llama
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: "koboldcpp/LLaMA2-13B"
  settings:
    max_tokens: 512
    temperature: 0.8

# AI Horde chat command
- name: hordechat
  prefix: '!'
  provider: ai-horde
  type: command-global
  model: ""
  settings:
    max_tokens: 256
    enable-hard-limit: true
    hard-limit-length: 2000
```

### Config Validation

Update `config.py` to add AI Horde settings:

```python
# Add to Config class
AIHORDE_API_KEY: str = "0000000000"
AIHORDE_DEFAULT_MODEL: str = ""
AIHORDE_TIMEOUT: int = 120
AIHORDE_TRUSTED_WORKERS_ONLY: bool = False
AIHORDE_ALLOW_SLOW_WORKERS: bool = True

# Add to ValidatableConfig validators
@validator("AIHORDE_API_KEY")
def validate_aihorde_key(cls, v):
    if not v:
        return "0000000000"  # Default to anonymous
    if not isinstance(v, str) or len(v) < 10:
        raise ValueError("Invalid AI Horde API key format")
    return v

@validator("AIHORDE_TIMEOUT")
def validate_aihorde_timeout(cls, v):
    if v < 10 or v > 600:
        raise ValueError("AI Horde timeout must be between 10 and 600 seconds")
    return v
```

## Error Handling

### Request Failures

```python
class AIHordeError(Exception):
    """Base exception for AI Horde errors"""
    pass

class AIHordeRequestError(AIHordeError):
    """Failed to submit request"""
    pass

class AIHordeTimeoutError(AIHordeError):
    """Request timed out"""
    pass

class AIHordeNoWorkersError(AIHordeError):
    """No workers available for requested model"""
    pass
```

### Retry Logic

Implement exponential backoff for transient failures:

```python
def retry_with_backoff(func, max_retries=3, base_delay=1):
    """Retry function with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return func()
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise
            
            delay = base_delay * (2 ** attempt)
            main_logger.warning(f"Request failed, retrying in {delay}s: {e}")
            time.sleep(delay)
```

### Graceful Degradation

1. **Model Fallback**: If requested model unavailable, auto-select alternative
2. **Anonymous Fallback**: If API key invalid, fall back to anonymous access
3. **Timeout Handling**: Return partial response if available
4. **Queue Position Updates**: Show progress to user if wait is long

## Testing Strategy

### Unit Tests

Create `tests/test_aihorde_provider.py`:

```python
import pytest
from unittest.mock import patch, MagicMock
from modules.api.llm.aihorde import AIHordeLLMProvider, AIHordeRequest, AIHordeResponse

class TestAIHordeProvider:
    
    def test_build_prompt_simple(self):
        """Test prompt building from message history"""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
            {"role": "user", "content": "How are you?"}
        ]
        
        prompt = AIHordeLLMProvider._build_prompt(messages)
        expected = "User: Hello\n\nAssistant: Hi there!\n\nUser: How are you?\n\nAssistant:"
        
        assert prompt == expected
    
    def test_build_prompt_with_system(self):
        """Test prompt building with system message"""
        messages = [
            {"role": "system", "content": "You are helpful"},
            {"role": "user", "content": "Hello"}
        ]
        
        prompt = AIHordeLLMProvider._build_prompt(messages)
        expected = "System: You are helpful\n\nUser: Hello\n\nAssistant:"
        
        assert prompt == expected
    
    def test_build_params_defaults(self):
        """Test parameter building with defaults"""
        params = AIHordeLLMProvider._build_params(None)
        
        assert params["max_length"] == 256
        assert params["temperature"] == 0.7
        assert params["top_p"] == 0.9
        assert "stop_sequence" in params
    
    def test_build_params_with_settings(self):
        """Test parameter building with custom settings"""
        settings = {
            "max_tokens": 512,
            "temperature": 0.5,
            "aihorde_params": {
                "top_k": 50,
                "custom_param": "value"
            }
        }
        
        params = AIHordeLLMProvider._build_params(settings)
        
        assert params["max_length"] == 512
        assert params["temperature"] == 0.5
        assert params["top_k"] == 50
        assert params["custom_param"] == "value"
    
    @patch('requests.post')
    def test_submit_request_success(self, mock_post):
        """Test successful request submission"""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "test-uuid",
            "kudos": 10.5,
            "queue_position": 3
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response
        
        request = AIHordeLLMProvider._submit_request(
            "Test prompt", 
            "testuser", 
            "test-model", 
            {}
        )
        
        assert request is not None
        assert request.id == "test-uuid"
        assert request.kudos == 10.5
        assert request.queue_position == 3
        
        # Verify API call
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "test-model" in call_args[1]["json"]["models"]
    
    @patch('requests.post')
    def test_submit_request_failure(self, mock_post):
        """Test request submission failure"""
        mock_post.side_effect = requests.exceptions.RequestException("API Error")
        
        request = AIHordeLLMProvider._submit_request(
            "Test prompt", 
            "testuser", 
            "test-model", 
            {}
        )
        
        assert request is None
    
    @patch('requests.get')
    @patch('time.time')
    @patch('time.sleep')
    def test_poll_for_completion_success(self, mock_sleep, mock_time, mock_get):
        """Test successful polling for completion"""
        # Mock time progression
        mock_time.side_effect = [0, 1, 2, 3]
        
        # Mock status responses
        mock_responses = [
            # First poll - still processing
            MagicMock(json=lambda: {
                "done": False,
                "queue_position": 2
            }),
            # Second poll - completed
            MagicMock(json=lambda: {
                "done": True,
                "kudos": 10.5,
                "generations": [{
                    "text": "Generated response",
                    "model": "test-model",
                    "worker_name": "TestWorker"
                }]
            })
        ]
        
        for r in mock_responses:
            r.raise_for_status = MagicMock()
        
        mock_get.side_effect = mock_responses
        
        response = AIHordeLLMProvider._poll_for_completion("test-id")
        
        assert response is not None
        assert response.text == "Generated response"
        assert response.model == "test-model"
        assert response.worker_name == "TestWorker"
        assert response.kudos_cost == 10.5
    
    @patch('requests.get')
    @patch('time.time')
    def test_poll_for_completion_timeout(self, mock_time, mock_get):
        """Test polling timeout"""
        # Mock time to exceed timeout
        mock_time.side_effect = [0, 150]  # Exceeds 120s timeout
        
        mock_response = MagicMock()
        mock_response.json.return_value = {"done": False}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        
        response = AIHordeLLMProvider._poll_for_completion("test-id")
        
        assert response is None
    
    @patch.object(AIHordeLLMProvider, '_submit_request')
    @patch.object(AIHordeLLMProvider, '_poll_for_completion')
    def test_get_completion_text_success(self, mock_poll, mock_submit):
        """Test complete text generation flow"""
        # Mock successful submission
        mock_submit.return_value = AIHordeRequest(
            id="test-id",
            kudos=10.5
        )
        
        # Mock successful completion
        mock_poll.return_value = AIHordeResponse(
            text="Hello from AI Horde!",
            model="test-model",
            worker_name="TestWorker",
            kudos_cost=10.5
        )
        
        messages = [{"role": "user", "content": "Hello"}]
        result = AIHordeLLMProvider.get_completion_text(
            messages,
            "testuser",
            "test-model",
            {}
        )
        
        assert result == "Hello from AI Horde!"
        mock_submit.assert_called_once()
        mock_poll.assert_called_once_with("test-id")
```

### Integration Tests

```python
# tests/test_aihorde_integration.py

@pytest.mark.integration
class TestAIHordeIntegration:
    
    @pytest.mark.asyncio
    async def test_get_available_models(self):
        """Test fetching available models from live API"""
        models = await AIHordeLLMProvider.get_available_models()
        
        assert isinstance(models, list)
        if models:  # API might return empty list
            assert "name" in models[0]
            assert "count" in models[0]
    
    @pytest.mark.asyncio
    async def test_get_worker_stats(self):
        """Test fetching worker statistics from live API"""
        stats = await AIHordeLLMProvider.get_worker_stats()
        
        assert isinstance(stats, dict)
        assert "online_workers" in stats
        assert "total_threads" in stats
        assert "unique_models" in stats
        assert "models" in stats
```

### End-to-End Tests

```python
# tests/test_aihorde_e2e.py

@pytest.mark.e2e
@pytest.mark.slow
def test_aihorde_command_integration():
    """Test AI Horde command through full pipeline"""
    from modules.commands.llm import QuickQueryLLMCommand
    from modules.typing import GameChatMessage, Player
    
    # Create command with AI Horde provider
    class TestHordeCommand(QuickQueryLLMCommand):
        name = "testhorde"
        prefix = "!"
        provider = AIHordeLLMProvider
        model = ""  # Auto-select
        settings = {"max_tokens": 50}
    
    # Create test message
    msg = GameChatMessage(
        username="TestUser",
        player=Player(name="TestUser", steamid3="[U:1:123]"),
        message="!testhorde Hello AI Horde!",
        prompt="Hello AI Horde!",
        is_team_message=False
    )
    
    # Get handler and execute
    handler = TestHordeCommand.get_handler()
    result = handler(msg, {})
    
    assert result is not None
    assert len(result) > 0
    assert "Error:" not in result  # Check for error messages
```

## Security Considerations

### API Key Management

1. **Storage**: 
   - Never commit API keys to version control
   - Store in config.ini with appropriate permissions
   - Support environment variable override: `AIHORDE_API_KEY`

2. **Validation**:
   - Validate API key format on startup
   - Handle invalid keys gracefully (fall back to anonymous)
   - Log API key usage (hash for privacy)

### Input Sanitization

```python
def sanitize_prompt(prompt: str) -> str:
    """Sanitize user prompt before sending to AI Horde"""
    # Remove potential injection attempts
    prompt = prompt.strip()
    
    # Limit length
    max_prompt_length = 4000
    if len(prompt) > max_prompt_length:
        prompt = prompt[:max_prompt_length]
    
    # Remove null bytes and control characters
    prompt = ''.join(char for char in prompt if ord(char) >= 32 or char in '\n\r\t')
    
    return prompt
```

### Rate Limiting

1. **Per-User Limits**: Track requests per user to prevent abuse
2. **Global Limits**: Respect AI Horde's rate limits
3. **Kudos Monitoring**: Alert when kudos are low

### Content Filtering

```python
def should_filter_response(text: str) -> bool:
    """Check if response should be filtered"""
    # Implement content filtering rules
    # Could integrate with OpenAI moderation API if available
    return False
```

## Performance Optimization

### Caching

```python
from functools import lru_cache
from datetime import datetime, timedelta

class ModelCache:
    """Cache for AI Horde model availability"""
    
    def __init__(self, ttl_seconds=300):
        self.ttl = timedelta(seconds=ttl_seconds)
        self._cache = {}
        self._timestamps = {}
    
    def get(self, key):
        if key in self._cache:
            if datetime.now() - self._timestamps[key] < self.ttl:
                return self._cache[key]
            else:
                del self._cache[key]
                del self._timestamps[key]
        return None
    
    def set(self, key, value):
        self._cache[key] = value
        self._timestamps[key] = datetime.now()

# Global cache instance
model_cache = ModelCache(ttl_seconds=300)  # 5 minute cache
```

### Connection Pooling

```python
# Use session for connection pooling
import aiohttp

class AIHordeSession:
    """Manages HTTP session for AI Horde API"""
    
    def __init__(self):
        self._session = None
    
    async def get_session(self):
        if self._session is None:
            timeout = aiohttp.ClientTimeout(total=30)
            connector = aiohttp.TCPConnector(limit=100, limit_per_host=10)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                connector=connector
            )
        return self._session
    
    async def close(self):
        if self._session:
            await self._session.close()

# Global session manager
horde_session = AIHordeSession()
```

### Async Processing

For better performance with multiple requests:

```python
async def process_multiple_requests(prompts: List[str], model: str = "") -> List[str]:
    """Process multiple prompts concurrently"""
    tasks = []
    
    for prompt in prompts:
        messages = [{"role": "user", "content": prompt}]
        task = asyncio.create_task(
            asyncio.to_thread(
                AIHordeLLMProvider.get_completion_text,
                messages,
                "batch_user",
                model,
                {}
            )
        )
        tasks.append(task)
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Handle results and exceptions
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            main_logger.error(f"Request {i} failed: {result}")
            processed_results.append(f"Error: Request failed")
        else:
            processed_results.append(result)
    
    return processed_results
```

### Webhook Support

For high-volume or long-running requests:

```python
from fastapi import FastAPI, Request
import uuid

# Webhook receiver endpoint
app = FastAPI()

pending_webhooks = {}  # request_id -> future

@app.post("/webhooks/aihorde/{request_id}")
async def receive_webhook(request_id: str, request: Request):
    """Receive AI Horde completion webhook"""
    data = await request.json()
    
    if request_id in pending_webhooks:
        future = pending_webhooks[request_id]
        future.set_result(data)
        del pending_webhooks[request_id]
    
    return {"status": "ok"}

# Modified submit with webhook
def submit_with_webhook(prompt, username, model, settings):
    request_id = str(uuid.uuid4())
    webhook_url = f"https://your-domain.com/webhooks/aihorde/{request_id}"
    
    # Create future for webhook result
    future = asyncio.Future()
    pending_webhooks[request_id] = future
    
    # Submit with webhook
    settings = settings or {}
    settings["webhook"] = webhook_url
    
    # ... rest of submission logic
```

## Deployment

### Requirements

Add to `requirements.txt`:

```
aiohttp>=3.8.0
tabulate>=0.9.0
```

### Environment Variables

Support environment variable configuration:

```python
# In config.py
import os

class Config:
    # ... existing config ...
    
    def __init__(self):
        # Load from environment if available
        self.AIHORDE_API_KEY = os.getenv('AIHORDE_API_KEY', self.AIHORDE_API_KEY)
        self.AIHORDE_DEFAULT_MODEL = os.getenv('AIHORDE_DEFAULT_MODEL', self.AIHORDE_DEFAULT_MODEL)
        self.AIHORDE_TIMEOUT = int(os.getenv('AIHORDE_TIMEOUT', self.AIHORDE_TIMEOUT))
```

### Docker Support

Add to Dockerfile:

```dockerfile
# AI Horde environment variables
ENV AIHORDE_API_KEY=0000000000
ENV AIHORDE_DEFAULT_MODEL=""
ENV AIHORDE_TIMEOUT=120
```

### Documentation Updates

1. Update README.md with AI Horde provider information
2. Add AI Horde section to CONFIGURATION_GUIDE.md
3. Update COMMAND_DEVELOPMENT.md with AI Horde examples
4. Create docs/AI_HORDE_GUIDE.md for detailed usage

### Monitoring

Add metrics collection:

```python
from prometheus_client import Counter, Histogram, Gauge

# Metrics
aihorde_requests_total = Counter(
    'aihorde_requests_total', 
    'Total AI Horde requests',
    ['model', 'status']
)

aihorde_request_duration = Histogram(
    'aihorde_request_duration_seconds',
    'AI Horde request duration',
    ['model']
)

aihorde_queue_position = Gauge(
    'aihorde_queue_position',
    'Current queue position for active requests'
)

aihorde_kudos_used = Counter(
    'aihorde_kudos_used_total',
    'Total kudos consumed'
)
```

## Migration Guide

For users migrating from other providers:

### Command Migration

```yaml
# Before (OpenAI)
- name: gpt
  provider: open-ai
  model: gpt-3.5-turbo

# After (AI Horde)
- name: gpt
  provider: ai-horde
  model: ""  # Auto-select best available
  settings:
    # AI Horde will respect max_tokens
    max_tokens: 256
```

### Feature Parity

| Feature | OpenAI | AI Horde | Notes |
|---------|---------|----------|-------|
| Sync Response | ✓ | ✗ | AI Horde is async only |
| Model Selection | ✓ | ✓ | Limited by availability |
| Streaming | ✓ | ✗ | Not supported |
| Function Calling | ✓ | ✗ | Not supported |
| Vision | ✓ | ✗ | Text only |
| Moderation | ✓ | ~ | Basic filtering only |

## Troubleshooting

### Common Issues

1. **"No workers available"**
   - Try without specifying model (auto-select)
   - Check model availability: `make aihorde-models`
   - Use `slow_workers: true` setting

2. **"Request timed out"**
   - Increase `AIHORDE_TIMEOUT` in config
   - Check queue position in logs
   - Consider using shorter prompts

3. **"Invalid API key"**
   - Verify key in config.ini
   - Try anonymous access (0000000000)
   - Register at https://aihorde.net

4. **"Request faulted"**
   - Check prompt for inappropriate content
   - Verify model compatibility
   - Check AI Horde status page

### Debug Logging

Enable debug logs for AI Horde:

```python
# In modules/logs.py
logging.getLogger("modules.api.llm.aihorde").setLevel(logging.DEBUG)
```

## Future Enhancements

1. **Kudos Management**
   - Track kudos balance
   - Warn when low
   - Automatic fallback to anonymous

2. **Model Preferences**
   - User-specific model preferences
   - Automatic model selection based on prompt
   - Model performance tracking

3. **Advanced Features**
   - Batch processing support
   - Webhook integration for async responses
   - Worker contribution mode

4. **UI Integration**
   - Web UI for model selection
   - Real-time queue status
   - Kudos balance display

5. **Optimization**
   - Request deduplication
   - Response caching
   - Predictive model availability

## Conclusion

This implementation plan provides a complete integration of AI Horde as a new LLM provider for TF2-GPTChatBot. The asynchronous nature of AI Horde requires different handling compared to synchronous providers, but offers the benefit of free, community-powered text generation.

Key implementation priorities:
1. Core provider implementation with async request handling
2. Robust error handling and timeout management
3. Model discovery and selection utilities
4. Comprehensive testing suite
5. User-friendly configuration and documentation

The modular design ensures easy maintenance and future enhancements while maintaining compatibility with the existing command system.