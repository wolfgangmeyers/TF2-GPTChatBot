# TF2-GPTChatBot File Map

## Project Root Structure

```
TF2-GPTChatBot/
├── main.py                    # Main entry point for the chatbot application
├── config.py                  # Configuration management system
├── one_click.py              # One-click launcher script
├── requirements.txt          # Python dependencies
├── pyproject.toml           # Python project configuration (black, mypy, isort)
├── Makefile                 # Build and development automation
├── LICENSE                  # Project license
├── README.md               # Project documentation
├── commands.yaml           # Command definitions and configurations
├── bans.json              # Banned users list
├── icon.ico               # Windows icon file
├── icon.png               # Application icon
├── tf2-gptcb.spec         # PyInstaller build specification
├── vids.txt               # Video resources list
├── start_demo_windows.bat # Demo launcher for Windows
└── start_windows.bat      # Windows launcher script
```

## Core Directories

### `/cfg/` - Configuration Files
```
cfg/
└── config.ini            # Main configuration file for API keys, settings, etc.
```

### `/modules/` - Core Application Logic
```
modules/
├── __init__.py
├── typing.py             # Type definitions and custom types
├── bot_state.py          # Bot state management (running/paused)
├── bans.py              # Ban management system
├── command_controllers.py # Command processing and routing
├── command_monitor.py    # Command monitoring functionality
├── conversation_history.py # Chat history management
├── lobby_manager.py      # TF2 lobby management
├── logs.py              # Logging configuration and utilities
├── message_queueing.py   # Message queue handler
├── permissions.py        # Permission system
├── rcon_client.py       # RCON client for TF2 communication
├── set_once_dict.py     # Special dictionary implementation
├── setup.py             # Application initialization and setup
└── bulk_url_downloader.py # Bulk URL download functionality
```

### `/modules/api/` - External API Integrations
```
modules/api/
├── __init__.py
├── typing.py            # API-specific type definitions
├── github.py           # GitHub API integration (update checking)
└── llm/                # Language Model Providers
    ├── __init__.py
    ├── base.py         # Abstract base class for LLM providers
    ├── openai.py       # OpenAI API integration
    ├── groq.py         # Groq Cloud API integration
    └── textgen_webui.py # Text Generation WebUI integration
```

### `/modules/commands/` - Command Implementations
```
modules/commands/
├── __init__.py
├── base.py             # Base command class
├── decorators.py       # Command decorators
├── clear_chat.py       # Clear chat command implementation
├── github.py          # GitHub-related commands
├── llm.py             # LLM chat command implementations
├── rcon.py            # RCON command interface
├── rtd.py             # Roll The Dice command
├── tts.py             # Text-to-speech functionality
└── gui/               # GUI-specific commands
    ├── __init__.py
    ├── audio.py       # Audio-related GUI commands
    ├── bans.py        # Ban management GUI
    ├── config.py      # Configuration GUI
    ├── confirmations.py # Confirmation dialog system
    ├── invoke.py      # Command invocation GUI
    ├── openai.py      # OpenAI-specific GUI elements
    └── state.py       # GUI state management
```

### `/modules/server/` - Web Server Components
```
modules/server/
├── __init__.py
├── server.py           # FastAPI server setup
├── connection_manager.py # WebSocket connection management
└── routers/           # API route handlers
    ├── __init__.py
    ├── root.py        # Root API endpoints
    ├── commands.py    # Command API endpoints
    └── settings.py    # Settings API endpoints
```

### `/modules/utils/` - Utility Functions
```
modules/utils/
├── __init__.py
├── audio.py           # Audio utility functions
├── buffered_messages.py # Buffered message system
├── config.py          # Configuration utilities
├── path.py           # Path handling utilities
├── prompts.py        # Prompt loading and management
├── schemas.py        # Schema validation utilities
├── steam.py          # Steam-related utilities
├── text.py           # Text processing utilities
└── time.py           # Time-related utilities
```

### `/modules/gui/` - Desktop GUI Components
```
modules/gui/
├── __init__.py
├── controller.py      # GUI controller logic
└── log_window.py     # Log window implementation
```

### `/modules/builder/` - Command Building System
```
modules/builder/
├── __init__.py
├── loaders.py        # Command loader implementations
└── utils.py         # Builder utility functions
```

### `/modules/servers/` - Game Server Integrations
```
modules/servers/
├── __init__.py
└── tf2.py           # Team Fortress 2 server integration
```

### `/frontend/` - React Web UI
```
frontend/
├── package.json         # Node.js dependencies and scripts
├── package-lock.json    # Locked dependency versions
├── tsconfig.json       # TypeScript configuration
├── vite.config.ts      # Vite build configuration
├── tailwind.config.js  # Tailwind CSS configuration
├── postcss.config.js   # PostCSS configuration
├── index.html          # Main HTML template
├── public/             # Static assets
│   ├── electron.js     # Electron main process
│   ├── preload.js      # Electron preload script
│   ├── manifest.json   # Web app manifest
│   └── [icons]        # Application icons
├── src/               # Source code
│   ├── App.tsx        # Main React component
│   ├── index.jsx      # Application entry point
│   ├── index.css      # Global styles
│   └── components/    # React components
└── build/            # Build output directory
```

### `/frontend/src/components/` - React Components
```
components/
├── AlertContext.tsx     # Alert/notification context
├── Sidebar.tsx         # Navigation sidebar
├── about/              # About page components
│   ├── About.tsx
│   └── Logo.tsx
├── chats/              # Chat interface components
│   └── ChatsPage.tsx
├── commands/           # Command management components
│   ├── CommandAdd.tsx
│   ├── CommandEdit.tsx
│   └── CommandList.tsx
├── dashboard/          # Dashboard components
│   └── dashboardPage.tsx
├── logs/              # Log viewing components
│   ├── LogsArea.tsx
│   ├── LogsPage.tsx
│   ├── CommandPrompt.tsx
│   └── WebSocketLogsService.ts
└── settings/          # Settings page components
    ├── ChatSettings.tsx
    ├── Controls.tsx
    ├── ExperimentalSettings.tsx
    ├── GroqSettings.tsx
    ├── MiscellaneousSettings.tsx
    ├── OpenAISettings.tsx
    ├── PageSettings.tsx
    ├── RCONSettings.tsx
    ├── RTDSettings.tsx
    ├── RequiredSettings.tsx
    ├── SettingsType.ts
    ├── StatsSettings.tsx
    └── TextgenWebUISettings.tsx
```

### `/prompts/` - AI Personality Prompts
```
prompts/
├── clear.txt          # Default/clear prompt
├── demoman.txt        # Demoman character prompt
├── engi.txt          # Engineer character prompt
├── hartman.txt       # Sergeant Hartman prompt
├── heavy.txt         # Heavy character prompt
├── jessy.txt         # Jesse Pinkman prompt
├── medic.txt         # Medic character prompt
├── pyro.txt          # Pyro character prompt
├── scout.txt         # Scout character prompt
├── skynet.txt        # Skynet prompt
├── sniper.txt        # Sniper character prompt
├── soldier.txt       # Soldier character prompt
├── spy.txt           # Spy character prompt
└── walter.txt        # Walter White prompt
```

### `/schemas/` - JSON Schema Definitions
```
schemas/
├── command.schema.json     # Single command schema
├── commands.schema.json    # Commands collection schema
├── traits.schema.json      # Command traits schema
└── commands/              # Provider-specific schemas
    ├── llm.schema.json
    ├── openai-tts.schema.json
    └── rcon.schema.json
```

### `/tests/` - Test Suite
```
tests/
├── __init__.py
├── common.py              # Common test utilities
├── test_api_github.py     # GitHub API tests
├── test_bans.py          # Ban system tests
├── test_command_controller.py # Command controller tests
├── test_conversation_history.py # Conversation history tests
├── test_lobby_manager.py  # Lobby manager tests
├── test_set_once_dict.py  # SetOnceDict tests
├── test_state_manager.py  # State manager tests
├── test_text.py          # Text utility tests
├── test_utils_path.py    # Path utility tests
├── test_utils_prompts.py # Prompt utility tests
├── test_utils_steam.py   # Steam utility tests
├── test_utils_time.py    # Time utility tests
├── test_commands/        # Command-specific tests
│   ├── __init__.py
│   ├── test_bans.py
│   ├── test_clear.py
│   ├── test_llm_chat.py
│   └── test_traits.py
└── test_server/          # Server tests
    ├── __init__.py
    └── test_settings.py
```

### `/docs/` - Documentation
```
docs/
├── unexplained_explained.md # Additional tips and explanations
└── FILE_MAP.md             # This file
```

### `/build/` and `/dist/` - Build Outputs
```
build/                     # Build artifacts
dist/                      # Distribution packages
```

## Key Files Explained

### Core Application Files
- **main.py**: Entry point that handles CLI arguments, initializes the application, and starts threads
- **config.py**: Configuration system with validation, handles config.ini loading
- **setup.py**: Initializes services, loads commands, and starts the chat message handler

### Command System
- **commands.yaml**: Defines all available commands, their providers, and configurations
- **command_controllers.py**: Routes commands to appropriate handlers
- **modules/commands/llm.py**: Base classes for LLM-powered chat commands

### Communication
- **rcon_client.py**: Handles RCON protocol communication with TF2
- **modules/servers/tf2.py**: TF2-specific server integration and message parsing

### Web Interface
- **modules/server/server.py**: FastAPI server for the web UI
- **frontend/**: Complete React application for web-based control

### Utilities
- **conversation_history.py**: Manages chat contexts and message history
- **message_queueing.py**: Handles rate-limited message sending
- **logs.py**: Centralized logging configuration