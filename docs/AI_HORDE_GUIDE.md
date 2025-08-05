# AI Horde Provider Guide

## Overview

AI Horde is a crowdsourced distributed cluster for text generation that operates on a kudos-based priority system. Unlike traditional API providers like OpenAI, AI Horde uses an asynchronous request model where requests are queued and processed by volunteer workers.

## Key Features

- **Free to use** with anonymous access (API key: `0000000000`)
- **No rate limits** - limited only by queue position and worker availability
- **Multiple models** available including Llama, Mistral, and other open-source LLMs
- **Kudos system** for priority access (earned by running workers or community contributions)

## Setup

### 1. Configuration

Add the following to your `cfg/config.ini` file:

```ini
# AI Horde Settings
AIHORDE_API_KEY=0000000000  # Use registered API key for better priority
AIHORDE_DEFAULT_MODEL=  # Leave empty for auto-selection
AIHORDE_TIMEOUT=120  # Maximum wait time in seconds
AIHORDE_TRUSTED_WORKERS_ONLY=False
AIHORDE_ALLOW_SLOW_WORKERS=True
```

#### Getting a Registered API Key (Optional)

1. Visit [AI Horde](https://aihorde.net) and create an account
2. Go to your account settings to find your API key
3. Replace `0000000000` with your actual API key for higher priority

### 2. Adding AI Horde Commands

Add AI Horde commands to your `commands.yaml`:

```yaml
# Basic AI Horde command
- name: horde
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: ""  # Auto-select based on availability
  settings:
    max_tokens: 256
    temperature: 0.7

# Specific model command
- name: llama
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: "koboldcpp/LLaMA2-13B"
  settings:
    max_tokens: 512
    temperature: 0.8

# AI Horde chat command with conversation history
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

## Model Discovery

### List Available Models

Use the CLI tool to discover available models:

```bash
# List all models with at least 1 worker
python -m modules.commands.aihorde_utils models

# List models with at least 3 workers (more reliable)
python -m modules.commands.aihorde_utils models --min-workers 3

# Show all models regardless of availability
python -m modules.commands.aihorde_utils models --all
```

### Check Worker Statistics

```bash
python -m modules.commands.aihorde_utils stats
```

### Test Generation

```bash
# Test with auto-selected model
python -m modules.commands.aihorde_utils test

# Test with specific model
python -m modules.commands.aihorde_utils test --model "koboldcpp/LLaMA2-13B"

# Test with custom prompt
python -m modules.commands.aihorde_utils test --prompt "Tell me a joke"
```

## Advanced Settings

### Model-Specific Parameters

You can customize AI Horde generation parameters:

```yaml
- name: creative
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: ""
  settings:
    max_tokens: 300
    aihorde_params:
      temperature: 0.9
      top_p: 0.95
      top_k: 50
      repetition_penalty: 1.2
      stop_sequence: ["\\n\\n", "User:", "###"]
```

### Available Parameters

- `max_length` (max_tokens): Maximum tokens to generate (default: 256)
- `temperature`: Creativity level 0.0-1.0 (default: 0.7)
- `top_p`: Nucleus sampling threshold (default: 0.9)
- `top_k`: Top-k sampling (default: 40)
- `repetition_penalty`: Penalty for repeating tokens (default: 1.1)
- `stop_sequence`: List of sequences to stop generation

## Troubleshooting

### Common Issues

1. **"No workers available"**
   - Try without specifying a model (auto-select)
   - Use `python -m modules.commands.aihorde_utils models` to check availability
   - Enable slow workers in config: `AIHORDE_ALLOW_SLOW_WORKERS=True`

2. **"Request timed out"**
   - Increase timeout in config: `AIHORDE_TIMEOUT=180`
   - Check queue position in console logs
   - Try using a shorter prompt or fewer max_tokens

3. **Long queue times**
   - Register for an API key at [aihorde.net](https://aihorde.net)
   - Consider contributing by running a worker
   - Use models with more available workers

### Debug Mode

Enable debug logging for AI Horde in your application:

```python
# In modules/logs.py or during initialization
import logging
logging.getLogger("modules.api.llm.aihorde").setLevel(logging.DEBUG)
```

## Understanding the Kudos System

- **Anonymous users** (API key: `0000000000`): Lowest priority
- **Registered users**: Higher priority based on kudos balance
- **Kudos are earned by**:
  - Running AI Horde workers
  - Contributing to the community
  - Waiting for others' requests to complete

## Best Practices

1. **Model Selection**
   - Leave model empty for auto-selection based on availability
   - Check model availability before specifying one
   - Popular models may have longer queue times

2. **Request Optimization**
   - Keep prompts concise to reduce processing time
   - Use appropriate max_tokens limits
   - Enable stop sequences to prevent runaway generation

3. **Error Handling**
   - AI Horde requests can fail due to worker issues
   - Implement fallback commands using other providers
   - Monitor logs for queue position updates

## Integration Examples

### Quick Query with Fallback

```yaml
# Primary command using AI Horde
- name: ask
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: ""
  settings:
    max_tokens: 200

# Fallback command if AI Horde is slow
- name: askfast
  prefix: '!'
  provider: groq-cloud
  type: quick-query
  model: "llama3-8b-8192"
```

### Multi-Provider Setup

```yaml
# Free tier with AI Horde
- name: free
  prefix: '!'
  provider: ai-horde
  type: quick-query
  model: ""

# Premium tier with OpenAI
- name: premium
  prefix: '!'
  provider: open-ai
  type: quick-query
  model: "gpt-3.5-turbo"
  traits:
    - __id: whitelist
      usernames: ["premium_user1", "premium_user2"]
```

## Performance Tips

1. **Caching**: Model availability is cached for 5 minutes
2. **Queue Management**: Requests automatically poll every 2 seconds
3. **Timeout**: Default 120 seconds, configurable up to 600 seconds
4. **Worker Selection**: Enable slow workers for better availability

## Contributing to AI Horde

Consider running a worker to earn kudos and help the community:
- Visit [AI Horde Worker Guide](https://github.com/Haidra-Org/AI-Horde-Worker)
- Minimal requirements: GPU with 6GB+ VRAM
- Earn kudos while your worker processes requests