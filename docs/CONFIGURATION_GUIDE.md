# Configuration Guide

## Overview

TF2-GPTChatBot uses multiple configuration files to control its behavior:

1. **cfg/config.ini** - Main configuration file
2. **commands.yaml** - Command definitions
3. **bans.json** - Banned users list
4. **prompts/*.txt** - AI personality prompts

## Main Configuration (config.ini)

### Required Settings

```ini
[TF2-GPT-CHATBOT-CONFIG]
# Path to TF2 console.log file
TF2_LOGFILE_PATH=C:\Program Files (x86)\Steam\steamapps\common\Team Fortress 2\tf\console.log

# Your Steam username and ID (for host identification)
HOST_USERNAME=YourUsername
HOST_STEAMID3=[U:1:12345678]
```

### API Keys

```ini
# OpenAI API Key (required for OpenAI commands)
OPENAI_API_KEY=sk-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

# Groq Cloud API Key (required for Groq commands)
GROQ_API_KEY=gsk_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

# AI Horde API Key (optional - defaults to anonymous access)
AIHORDE_API_KEY=0000000000  # Use registered key for better priority

# Steam Web API Key (required for stats features)
STEAM_WEBAPI_KEY=XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

### RCON Settings

```ini
# RCON connection settings (must match TF2 launch options)
RCON_HOST=127.0.0.1
RCON_PASSWORD=password
RCON_PORT=42465
```

### Chat Settings

```ini
# Delay between messages (seconds) - prevents spam detection
DELAY_BETWEEN_MESSAGES=1.3

# Clear chat command
CLEAR_CHAT_COMMAND=!clear

# Username display settings
ENABLE_SHORTENED_USERNAMES_RESPONSE=True
SHORTENED_USERNAMES_FORMAT=[$username] 
SHORTENED_USERNAME_LENGTH=12

# Fallback to username if Steam name unavailable
FALLBACK_TO_USERNAME=False
```

### Feature Toggles

```ini
# Roll the Dice settings
RTD_COMMAND=!rtd
RTD_MODE=0  # 0=Disabled, 1=Rickroll, 2=Random Meme

# Disable keyboard shortcuts (F10/F11)
DISABLE_KEYBOARD_BINDINGS=False

# Enable statistics logging
ENABLE_STATS_LOGS=False

# Enable confirmation prompts for commands
CONFIRMABLE_QUEUE=False
```

### Custom Model Settings

```ini
# Text Generation WebUI host
CUSTOM_MODEL_HOST=127.0.0.1:5000
```

## TF2 Launch Options

Configure TF2 with these launch options in Steam:

### Standard Setup
```
-rpt -usercon +ip 0.0.0.0 +rcon_password password +hostport 42465 +con_timestamp 1 +net_start
```

### With TF2 Bot Detector
```
-rpt -high -usercon +developer 1 +contimes 0 +sv_rcon_whitelist_address 127.0.0.1 +sv_quota_stringcmdspersecond 1000000 +alias cl_reload_localization_files +ip 0.0.0.0 +rcon_password password +hostport 42465 +con_timestamp 1 +net_start +con_timestamp 1 -condebug
```

**Option Explanations:**
- `-rpt`: Enable RCON
- `-usercon`: Enable user console
- `+ip 0.0.0.0`: Bind to all interfaces
- `+rcon_password`: Set RCON password
- `+hostport`: Set server port
- `+con_timestamp 1`: Add timestamps to console
- `+net_start`: Start network immediately
- `-condebug`: Enable console logging

## Commands Configuration (commands.yaml)

### Command Structure

```yaml
commands:
  - name: commandname       # Unique identifier
    prefix: '!'            # Command prefix
    provider: provider-id  # LLM provider
    type: command-type     # Command type
    model: model-name      # AI model
    settings:              # Optional settings
      key: value
    traits:                # Behavior modifiers
      - __id: trait-id
        param: value
```

### Example Commands

#### Basic GPT Command
```yaml
- name: gpt3
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-3.5-turbo-1106
```

#### Command with Image Support
```yaml
- name: gpt4
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-4-vision-preview
  settings:
    allow-img: true
```

#### Prompted Command
```yaml
- name: demoman
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-3.5-turbo
  traits:
    - __id: prompted
      path: prompts/demoman.txt
```

#### Disabled Command
```yaml
- name: experimental
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-4
  traits:
    - __id: disabled
```

### Provider Configuration

#### OpenAI
```yaml
provider: open-ai
model: gpt-3.5-turbo-1106  # or gpt-4, gpt-4-turbo-preview
```

#### Groq Cloud
```yaml
provider: groq-cloud
model: llama3-70b-8192  # or mixtral-8x7b-32768
```

#### Text Generation WebUI
```yaml
provider: text-generation-webui
# Model is determined by WebUI selection
```

## Prompts Configuration

### Creating Custom Prompts

1. Create a `.txt` file in the `prompts/` directory:

```text
# prompts/pirate.txt
You are a pirate. Respond to everything in pirate speak.
Use "arr", "matey", "ahoy" and other pirate terminology.
Be creative and entertaining while staying in character.
```

2. Reference in command:

```yaml
- name: pirate
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: gpt-3.5-turbo
  traits:
    - __id: prompted
      path: prompts/pirate.txt
```

### Built-in Prompts

- `clear.txt` - No special personality
- `demoman.txt` - TF2 Demoman character
- `engineer.txt` - TF2 Engineer character
- `heavy.txt` - TF2 Heavy character
- `medic.txt` - TF2 Medic character
- `pyro.txt` - TF2 Pyro character
- `scout.txt` - TF2 Scout character
- `sniper.txt` - TF2 Sniper character
- `soldier.txt` - TF2 Soldier character
- `spy.txt` - TF2 Spy character

## Environment Variables

Override config values with environment variables:

```bash
# Windows
set OPENAI_API_KEY=sk-...
set TF2_LOGFILE_PATH=C:\path\to\console.log

# Linux/Mac
export OPENAI_API_KEY=sk-...
export TF2_LOGFILE_PATH=/path/to/console.log
```

## Security Best Practices

### 1. API Key Security
- Never commit API keys to version control
- Use environment variables for sensitive data
- Rotate keys regularly
- Use separate keys for development/production

### 2. RCON Security
- Use a strong RCON password
- Don't expose RCON port to internet
- Whitelist IP addresses if possible

### 3. File Permissions
- Restrict access to config files
- Ensure log files are readable
- Protect prompt files from modification

## Troubleshooting Configuration

### Common Issues

#### "Config file is missing"
```bash
# Check file exists
ls cfg/config.ini

# Check permissions
# Windows: Right-click → Properties → Security
# Linux: ls -la cfg/config.ini
```

#### "API key not set or invalid"
- Verify key format matches provider requirements
- Check for extra spaces or quotes
- Ensure key is active and has credits

#### "Invalid logfile path"
- Use absolute paths
- Escape backslashes on Windows: `C:\\path\\to\\file`
- Ensure TF2 is creating console.log

### Validation

Run configuration validation:

```python
from config import ValidatableConfig, init_config

try:
    config = ValidatableConfig(**init_config())
    print("Configuration is valid!")
except ValidationError as e:
    print(f"Configuration errors: {e}")
```

## Advanced Configuration

### Multiple Configurations

Use different configs for different scenarios:

```bash
# Development
python main.py --config dev.ini

# Production
python main.py --config prod.ini
```

### Dynamic Configuration

Modify configuration at runtime:

```python
from config import config

# Update setting
config.DELAY_BETWEEN_MESSAGES = 2.0

# Reload from file
config.load_from_file("new_config.ini")
```

### Configuration Templates

Create templates for easy deployment:

```ini
# config.template.ini
[TF2-GPT-CHATBOT-CONFIG]
TF2_LOGFILE_PATH=${TF2_LOG_PATH}
OPENAI_API_KEY=${OPENAI_KEY}
RCON_PASSWORD=${RCON_PASS}
```

Process with environment variables:

```python
import os
from string import Template

with open('config.template.ini', 'r') as f:
    template = Template(f.read())
    
config_content = template.substitute(os.environ)

with open('cfg/config.ini', 'w') as f:
    f.write(config_content)
```

## Performance Tuning

### Message Rate Limiting
```ini
# Increase delay for stability
DELAY_BETWEEN_MESSAGES=2.0

# Decrease for responsiveness (may trigger spam protection)
DELAY_BETWEEN_MESSAGES=0.8
```

### Memory Management
```yaml
# Limit conversation history
settings:
  max-messages: 10
  max-tokens: 2000
```

### API Optimization
```yaml
# Use faster models for better response time
model: gpt-3.5-turbo  # Faster than gpt-4

# Adjust temperature for consistency
settings:
  temperature: 0.7  # Lower = more consistent
```