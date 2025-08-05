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