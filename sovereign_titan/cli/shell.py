"""Interactive shell implementations."""
from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING

from sovereign_titan.utils.logging import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.kernel.v100 import SovereignTitan
    from sovereign_titan.kernel.v101 import SovereignTitanV101Unified


def interactive_shell(titan: SovereignTitan) -> None:
    """Run basic interactive shell for v100 kernel."""
    print("\nEntering interactive mode. Type 'quit' to exit, 'status' for system status.\n")

    while True:
        try:
            metabolic = titan.metabolism.get_status()
            prompt = f"[{metabolic['energy']:.0f}E] You: "

            user_input = input(prompt).strip()

            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nGoodbye. Shutting down...")
                break

            if user_input.lower() == 'status':
                status = titan.get_status()
                print(json.dumps(status, indent=2, default=str))
                continue

            result = titan.process_input(user_input)

            if '--debug' in sys.argv:
                print("\n--- THOUGHT PROCESS ---")
                print(result.get("thought_process", ""))
                print("--- END THOUGHT ---\n")

            print(f"\nTitan: {result['response']}\n")

        except KeyboardInterrupt:
            print("\n\nInterrupted. Shutting down...")
            break
        except EOFError:
            break
        except Exception as e:
            print(f"\nError: {e}\n")
            INTERNAL_LOG.error("Shell", f"Error: {e}")


def enhanced_interactive_shell(titan: SovereignTitanV101Unified) -> None:
    """Enhanced interactive shell with tool and memory support."""
    print("""
+-----------------------------------------------------------------------------+
|  SOVEREIGN TITAN v101 - ENHANCED INTERACTIVE MODE                           |
+-----------------------------------------------------------------------------+
|  Commands:                                                                  |
|    quit          - Exit                                                     |
|    status        - Show system status                                       |
|    tools         - List available tools                                     |
|    memory add    - Add text to memory                                       |
|    memory search - Search memory                                            |
|    agent <task>  - Use ReAct agent for complex tasks                        |
|    help          - Show this help                                           |
|                                                                             |
|  Or just type your question for the AI                                      |
+-----------------------------------------------------------------------------+
""")

    while True:
        try:
            metabolic = titan.get_metabolic_state()
            energy = metabolic.get('energy', 0)
            prompt = f"[{energy:.0f}E] You: " if energy > 0 else "You: "

            user_input = input(prompt).strip()
            if not user_input:
                continue

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\nShutting down...")
                break

            if user_input.lower() == 'status':
                status = titan.get_status()
                print(json.dumps(status, indent=2, default=str))
                continue

            if user_input.lower() == 'tools':
                print("\nAvailable Tools:")
                for name in titan.tool_registry.list_tools():
                    tool = titan.tool_registry.get(name)
                    print(f"  * {name}: {tool.description[:60]}...")
                print()
                continue

            if user_input.lower() == 'help':
                print("Commands: quit, status, tools, memory add, memory search, agent <task>")
                continue

            if user_input.lower().startswith('memory add '):
                text = user_input[11:].strip()
                if not text:
                    print("Usage: memory add <text>")
                    continue
                try:
                    doc_id = titan.vector_store.add(text)
                    print(f"Added to memory: {doc_id}")
                except Exception as e:
                    print(f"Memory error: {e}")
                continue

            if user_input.lower().startswith('memory search '):
                query = user_input[14:].strip()
                if not query:
                    print("Usage: memory search <query>")
                    continue
                try:
                    results = titan.vector_store.search(query)
                    print(f"\nFound {len(results)} results:")
                    for r in results:
                        print(f"  [{r['score']:.2f}] {r.get('text', '')[:100]}...")
                    print()
                except Exception as e:
                    print(f"Search error: {e}")
                continue

            if user_input.lower().startswith('agent '):
                task = user_input[6:].strip()
                if not task:
                    print("Usage: agent <task description>")
                    continue
                if not titan.react_agent:
                    print("ReAct agent not available.")
                    continue
                print("\n[ReAct Agent Processing...]\n")
                try:
                    result = titan.react_agent.run(task)

                    print("Reasoning trace:")
                    for step in result.get('reasoning_trace', []):
                        if 'thought' in step:
                            print(f"  THOUGHT: {step['thought'][:100]}...")
                        if 'action' in step:
                            print(f"  ACTION: {step['action']}")

                    print(f"\nAnswer: {result.get('answer', 'No answer')}")
                    print(f"Tools used: {[t['tool'] for t in result.get('tools_used', [])]}")
                    print()
                except Exception as e:
                    print(f"\nAgent error: {e}\n")
                continue

            # Regular processing
            print("\n" + "\u2500" * 70)

            titan.conversation_memory.add_turn("user", user_input)

            result = titan.process(user_input)
            response = result.get('response', 'No response')

            titan.conversation_memory.add_turn("assistant", response)

            print(f"\nTitan: {response}")
            print("\u2500" * 70 + "\n")

        except KeyboardInterrupt:
            print("\n\nInterrupted.")
            break
        except EOFError:
            break
        except Exception as e:
            print(f"\nError: {e}\n")
