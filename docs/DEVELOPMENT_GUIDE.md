# TF2-GPTChatBot Development Guide

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Development Setup](#development-setup)
3. [Core Concepts](#core-concepts)
4. [Adding New Features](#adding-new-features)
5. [Testing](#testing)
6. [Deployment](#deployment)

## Architecture Overview

TF2-GPTChatBot is a multi-component application that integrates AI language models with Team Fortress 2:

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│   TF2 Client    │────▶│  TF2 Server  │────▶│  Console.log    │
└─────────────────┘     └──────────────┘     └────────┬────────┘
                              ▲                         │
                              │ RCON                    │ Parse
                              │                         ▼
┌─────────────────┐     ┌────┴─────────┐     ┌─────────────────┐
│  Web UI/React   │────▶│   ChatBot    │◀────│  Log Monitor    │
└─────────────────┘     │   (main.py)  │     └─────────────────┘
                        └──────┬────────┘
                               │
                    ┌──────────┴──────────┐
                    ▼                     ▼
            ┌─────────────┐       ┌──────────────┐
            │  LLM APIs   │       │  Commands    │
            │ (OpenAI,    │       │  (!gpt, etc) │
            │  Groq, etc) │       └──────────────┘
            └─────────────┘
```

### Key Components

1. **Log Parser**: Monitors TF2's console.log for chat messages
2. **Command System**: Processes commands and routes to appropriate handlers
3. **LLM Providers**: Interfaces with various AI services (OpenAI, Groq, Text Generation WebUI)
4. **RCON Client**: Sends responses back to TF2
5. **Web UI**: React-based control panel
6. **Desktop GUI**: Tkinter-based log window

## Development Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- Make
- Git
- Steam with Team Fortress 2

### Initial Setup

1. **Clone and Install Dependencies**
```bash
git clone https://github.com/dborodin836/TF2-GPTChatBot.git
cd TF2-GPTChatBot
make install  # Or manually: pip install -r requirements.txt && cd frontend && npm install
```

2. **Configure the Application**
Edit `cfg/config.ini`:
```ini
[TF2-GPT-CHATBOT-CONFIG]
TF2_LOGFILE_PATH=C:\...\Team Fortress 2\tf\console.log
OPENAI_API_KEY=sk-...
RCON_PASSWORD=yourpassword
# ... other settings
```

3. **Configure TF2 Launch Options**
```
-rpt -usercon +ip 0.0.0.0 +rcon_password yourpassword +hostport 42465 +con_timestamp 1 +net_start
```

4. **Run Development Mode**
```bash
make dev  # Starts both backend and frontend in development mode
```

## Core Concepts

### 1. Command System

Commands are defined in `commands.yaml` and processed through a pipeline:

```yaml
commands:
  - name: gpt3
    prefix: '!'
    provider: open-ai
    type: quick-query
    model: gpt-3.5-turbo-1106
    traits:
      - __id: openai-moderated
```

**Command Types:**
- `quick-query`: Single-use commands without context
- `command-global`: Shared conversation history
- `command-private`: Per-user conversation history

### 2. LLM Provider Architecture

All LLM providers implement the base interface:

```python
class LLMProvider(ABC):
    @staticmethod
    @abstractmethod
    def get_completion_text(
        message_array: MessageHistory, 
        username: str, 
        model: str, 
        settings: Optional[Dict]
    ) -> str: ...
```

### 3. Message Flow

1. **TF2 → ChatBot**:
   - Player types in TF2 chat
   - Message appears in console.log
   - Log parser extracts message
   - Command controller processes

2. **ChatBot → TF2**:
   - Response generated
   - Message queued (rate limiting)
   - Sent via RCON
   - Appears in game chat

### 4. Configuration System

The configuration uses a layered approach:
- `Config` class: Base configuration with defaults
- `ValidatableConfig`: Adds validation rules
- `ConfigWrapper`: Runtime configuration management

### 5. Conversation History

Manages chat contexts with features:
- Message role tracking (system/user/assistant)
- Token counting and limits
- Prompt injection
- Context persistence

## Adding New Features

### Adding a New Command

1. **Define in commands.yaml**:
```yaml
- name: mycommand
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-3.5-turbo
```

2. **Create Command Handler** (if needed):
```python
# modules/commands/mycommand.py
from modules.commands.base import BaseCommand

class MyCommand(BaseCommand):
    @classmethod
    def get_handler(cls):
        def handler(logline, shared_dict):
            # Implementation
            return response
        return handler
```

3. **Register in setup.py**:
```python
controller.register_command("!mycommand", handle_mycommand)
```

### Adding a New LLM Provider

1. **Create Provider Class**:
```python
# modules/api/llm/myprovider.py
from modules.api.llm.base import LLMProvider

class MyProvider(LLLProvider):
    @staticmethod
    def get_completion_text(message_array, username, model, settings):
        # API implementation
        return response_text
```

2. **Register in Builder**:
```python
# modules/builder/loaders.py
PROVIDER_LOADERS = {
    "my-provider": load_my_provider_commands,
    # ...
}
```

### Adding UI Components

1. **Create React Component**:
```typescript
// frontend/src/components/myfeature/MyFeature.tsx
export const MyFeature: React.FC = () => {
    // Component implementation
};
```

2. **Add Route**:
```typescript
// frontend/src/App.tsx
<Route path="/myfeature" element={<MyFeature />} />
```

3. **Add to Sidebar**:
```typescript
// frontend/src/components/Sidebar.tsx
{ name: "My Feature", href: "/myfeature", icon: IconComponent }
```

## Testing

### Running Tests
```bash
# All tests
pytest

# With coverage
pytest --cov=modules

# Specific module
pytest tests/test_commands/
```

### Writing Tests
```python
# tests/test_myfeature.py
import pytest
from modules.myfeature import MyFeature

def test_my_feature():
    feature = MyFeature()
    assert feature.process("input") == "expected_output"
```

## Deployment

### Building Executables

**Windows**:
```bash
make build
# Output: dist/tf2-gptcb.exe
```

**Frontend Electron App**:
```bash
cd frontend
npm run pack
# Output: frontend/dist/
```

### Configuration for Production

1. **Set Production API Keys** in `cfg/config.ini`
2. **Disable Debug Features**:
   - Set `DISABLE_KEYBOARD_BINDINGS=True`
   - Set `ENABLE_STATS_LOGS=False`
3. **Configure Rate Limiting**:
   - Adjust `DELAY_BETWEEN_MESSAGES`

### Distribution

1. **Standalone Backend**:
   - Distribute `tf2-gptcb.exe` + `cfg/` folder
   - Include `commands.yaml` and prompts

2. **With Frontend**:
   - Use Electron-packaged app
   - Includes embedded backend

## Advanced Topics

### Custom Prompts
Place `.txt` files in `prompts/` folder. Reference in commands:
```yaml
traits:
  - __id: prompted
    path: prompts/myprompt.txt
```

### WebSocket Integration
The frontend connects via WebSocket for real-time logs:
```typescript
const ws = new WebSocket('ws://localhost:8000/ws');
```

### Command Traits
Modify command behavior:
- `openai-moderated`: Apply OpenAI moderation
- `disabled`: Disable command
- `prompted`: Use custom prompt
- `empty-prompt-message-response`: Custom empty message

### Rate Limiting
Implemented in `message_queueing.py`:
- Configurable delay between messages
- Prevents TF2 spam detection
- Queue system for burst handling

## Troubleshooting

### Common Issues

1. **"Config file is missing"**
   - Ensure `cfg/config.ini` exists
   - Check file permissions

2. **"Invalid logfile path"**
   - Verify TF2 path in config
   - Ensure `-condebug` in launch options

3. **RCON Connection Failed**
   - Check TF2 launch options
   - Verify RCON password matches
   - Ensure port 42465 is available

4. **No Response from Bot**
   - Check if bot state is "Running" (F11 to toggle)
   - Verify API keys are valid
   - Check logs for errors

### Debug Mode
Enable detailed logging:
```python
# In modules/logs.py
main_logger.setLevel(logging.DEBUG)
```

## Contributing Guidelines

1. **Code Style**:
   - Use Black formatter: `black modules/`
   - Sort imports: `isort modules/`
   - Type hints where possible

2. **Pull Request Process**:
   - Create feature branch from `v2`
   - Write tests for new features
   - Update documentation
   - Submit PR to `v2` branch

3. **Commit Messages**:
   - Use conventional commits
   - Examples: `feat:`, `fix:`, `docs:`, `refactor:`

## Resources

- [Project Wiki](https://github.com/dborodin836/TF2-GPTChatBot/wiki)
- [Issue Tracker](https://github.com/dborodin836/TF2-GPTChatBot/issues)
- [TF2 RCON Documentation](https://developer.valvesoftware.com/wiki/Source_RCON_Protocol)
- [OpenAI API Reference](https://platform.openai.com/docs)