# Command Development Guide

## Command Architecture

The TF2-GPTChatBot uses a flexible command system that allows for easy extension and customization.

## Command Types

### 1. Quick Query Commands
Single-use commands without conversation context.

```yaml
- name: gpt3
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-3.5-turbo-1106
```

**Use Cases:**
- One-off questions
- Jokes or quick responses
- Information queries

### 2. Global Chat Commands
Shared conversation history across all users.

```yaml
- name: cgpt
  prefix: '!'
  type: command-global
  provider: open-ai
  model: gpt-3.5-turbo-1106
```

**Use Cases:**
- Server-wide conversations
- Collaborative storytelling
- Shared context interactions

### 3. Private Chat Commands
Individual conversation history per user.

```yaml
- name: pc
  prefix: '!'
  type: command-private
  provider: open-ai
  model: gpt-3.5-turbo-1106
```

**Use Cases:**
- Personal assistants
- Private conversations
- User-specific contexts

### 4. Special Commands

#### TTS (Text-to-Speech)
```yaml
- name: tts
  prefix: '!'
  type: openai-tts
  settings:
    model: tts-1
    voice: onyx
```

#### Custom Commands
Implement by extending `BaseCommand`:

```python
from modules.commands.base import BaseCommand
from typing import Callable, Optional
from modules.typing import GameChatMessage
from modules.command_controllers import InitializerConfig

class CustomCommand(BaseCommand):
    name = "custom"
    prefix = "!"
    
    @classmethod
    def get_handler(cls) -> Callable[[GameChatMessage, InitializerConfig], Optional[str]]:
        def handler(logline: GameChatMessage, shared_dict: InitializerConfig) -> Optional[str]:
            # Your implementation here
            return f"Response to {logline.username}"
        return handler
```

## Command Configuration

### Basic Structure
```yaml
commands:
  - name: commandname     # Command identifier
    prefix: '!'          # Command prefix (usually '!')
    provider: open-ai    # LLM provider
    type: quick-query    # Command type
    model: gpt-3.5-turbo # Model to use
    settings:            # Optional settings
      key: value
    traits:              # Behavior modifiers
      - __id: trait-id
```

### Available Providers
- `open-ai`: OpenAI GPT models
- `groq-cloud`: Groq Cloud API
- `text-generation-webui`: Local models via oobabooga

### Command Traits

#### Built-in Traits

**openai-moderated**
```yaml
traits:
  - __id: openai-moderated
```
Applies OpenAI content moderation.

**disabled**
```yaml
traits:
  - __id: disabled
```
Disables the command without removing it.

**prompted**
```yaml
traits:
  - __id: prompted
    path: prompts/demoman.txt
```
Applies a character prompt from file.

**empty-prompt-message-response**
```yaml
traits:
  - __id: empty-prompt-message-response
    msg: "Custom message for empty prompts"
```

#### Creating Custom Traits

1. Define trait schema in `schemas/traits.schema.json`
2. Implement trait logic in command handler
3. Apply in `commands.yaml`

## Command Implementation

### Step 1: Define Command Class

```python
# modules/commands/mycommand.py
from modules.commands.llm import QuickQueryLLMCommand
from modules.api.llm.openai import OpenAIProvider

class MyQuickCommand(QuickQueryLLMCommand):
    name = "mycommand"
    prefix = "!"
    provider = OpenAIProvider
    model = "gpt-3.5-turbo"
    
    # Optional: Override settings
    settings = {
        "temperature": 0.7,
        "max_tokens": 150
    }
```

### Step 2: Register Command

For YAML-defined commands, registration is automatic. For custom commands:

```python
# modules/setup.py
from modules.commands.mycommand import handle_mycommand

def handle_chat_messages():
    # ... existing code ...
    controller.register_command("!mycommand", handle_mycommand)
```

### Step 3: Add Validation (Optional)

Create JSON schema for command validation:

```json
// schemas/commands/mycommand.schema.json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "settings": {
      "type": "object",
      "properties": {
        "custom_setting": {"type": "string"}
      }
    }
  }
}
```

## Advanced Command Features

### Confirmable Commands

For commands that require confirmation:

```python
from modules.commands.llm import ConfirmableQuickQueryLLMCommand

class DangerousCommand(ConfirmableQuickQueryLLMCommand):
    name = "dangerous"
    # ... rest of implementation
```

### Command with Custom Processing

```python
class ProcessedCommand(QuickQueryLLMCommand):
    @classmethod
    def get_handler(cls):
        base_handler = super().get_handler()
        
        def wrapped_handler(logline, shared_dict):
            # Pre-processing
            logline.prompt = preprocess(logline.prompt)
            
            # Call base handler
            result = base_handler(logline, shared_dict)
            
            # Post-processing
            if result:
                result = postprocess(result)
            
            return result
        return wrapped_handler
```

### Commands with State

```python
class StatefulCommand(BaseCommand):
    state = {}  # Shared state
    
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            user = logline.username
            
            # Update state
            if user not in cls.state:
                cls.state[user] = {"count": 0}
            
            cls.state[user]["count"] += 1
            
            return f"You've used this command {cls.state[user]['count']} times!"
        return handler
```

## Command Best Practices

### 1. Input Validation
```python
def handler(logline, shared_dict):
    prompt = logline.prompt.strip()
    
    if not prompt:
        return "Please provide a prompt!"
    
    if len(prompt) > 500:
        return "Prompt too long! (max 500 chars)"
    
    # Process valid input
```

### 2. Error Handling
```python
def handler(logline, shared_dict):
    try:
        result = process_command(logline.prompt)
        return result
    except APIError as e:
        main_logger.error(f"API Error: {e}")
        return "Sorry, there was an error processing your request."
    except Exception as e:
        main_logger.exception("Unexpected error in command")
        return None  # Silent fail
```

### 3. Rate Limiting
```python
from modules.utils.time import cooldown_tracker

class RateLimitedCommand(BaseCommand):
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            if not cooldown_tracker.is_ready(logline.username, "mycommand", 30):
                remaining = cooldown_tracker.remaining(logline.username, "mycommand")
                return f"Please wait {remaining}s before using this again."
            
            # Process command
            cooldown_tracker.use(logline.username, "mycommand")
            return "Command executed!"
        return handler
```

### 4. Permission Checking
```python
from modules.permissions import check_permission

def handler(logline, shared_dict):
    if not check_permission(logline.player, "admin"):
        return "You don't have permission to use this command."
    
    # Execute admin command
```

## Testing Commands

### Unit Tests
```python
# tests/test_commands/test_mycommand.py
import pytest
from modules.commands.mycommand import MyCommand
from modules.typing import GameChatMessage, Player

def test_mycommand_basic():
    handler = MyCommand.get_handler()
    
    # Create mock message
    msg = GameChatMessage(
        username="TestUser",
        player=Player(name="TestUser", steamid3="[U:1:123456]"),
        message="!mycommand test input",
        prompt="test input",
        is_team_message=False
    )
    
    # Test handler
    result = handler(msg, {})
    assert result is not None
    assert "expected" in result.lower()
```

### Integration Tests
```python
def test_command_integration():
    # Test with actual command controller
    controller = CommandController()
    controller.register_command("!test", MyCommand.get_handler())
    
    # Simulate chat message
    controller.process_line(chat_message)
    
    # Verify response was queued
    assert message_queue.has_messages()
```

## Debugging Commands

### Enable Debug Logging
```python
from modules.logs import main_logger

class DebugCommand(BaseCommand):
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            main_logger.debug(f"Command received: {logline}")
            main_logger.debug(f"Prompt: {logline.prompt}")
            main_logger.debug(f"User: {logline.username}")
            
            # Process command
            result = process(logline.prompt)
            
            main_logger.debug(f"Result: {result}")
            return result
        return handler
```

### Command Monitoring
Use the command monitor to track usage:

```python
from modules.command_monitor import monitor

@monitor.track
def handler(logline, shared_dict):
    # Command implementation
    pass
```

## Command Examples

### Weather Command
```python
class WeatherCommand(BaseCommand):
    name = "weather"
    prefix = "!"
    
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            location = logline.prompt.strip() or "New York"
            # Fetch weather data (simplified)
            weather = get_weather(location)
            return f"Weather in {location}: {weather}"
        return handler
```

### Dice Roll Command
```python
import random

class DiceCommand(BaseCommand):
    name = "roll"
    prefix = "!"
    
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            try:
                sides = int(logline.prompt.strip() or "6")
                result = random.randint(1, sides)
                return f"🎲 Rolled a d{sides}: {result}"
            except ValueError:
                return "Please specify a valid number of sides!"
        return handler
```

### Team Balance Command
```python
class BalanceCommand(BaseCommand):
    name = "balance"
    prefix = "!"
    
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            # Get lobby data
            lobby = shared_dict.get("lobby_manager")
            if not lobby:
                return "Lobby data unavailable."
            
            red_count = len(lobby.red_team)
            blu_count = len(lobby.blu_team)
            
            return f"Teams: RED {red_count} vs BLU {blu_count}"
        return handler
```