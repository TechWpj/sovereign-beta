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
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502  SOVEREIGN TITAN v101 - ENHANCED INTERACTIVE MODE                           \u2502
\u251c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2524
\u2502  Commands:                                                                  \u2502
\u2502    quit          - Exit                                                     \u2502
\u2502    status        - Show system status                                       \u2502
\u2502    tools         - List available tools                                     \u2502
\u2502    memory add    - Add text to memory                                       \u2502
\u2502    memory search - Search memory                                            \u2502
\u2502    agent <task>  - Use ReAct agent for complex tasks                        \u2502
\u2502    help          - Show this help                                           \u2502
\u2502                                                                             \u2502
\u2502  Or just type your question for the AI                                      \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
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
                text = user_input[11:]
                doc_id = titan.vector_store.add(text)
                print(f"Added to memory: {doc_id}")
                continue

            if user_input.lower().startswith('memory search '):
                query = user_input[14:]
                results = titan.vector_store.search(query)
                print(f"\nFound {len(results)} results:")
                for r in results:
                    print(f"  [{r['score']:.2f}] {r['text'][:100]}...")
                print()
                continue

            if user_input.lower().startswith('agent '):
                task = user_input[6:]
                print("\n[ReAct Agent Processing...]\n")
                result = titan.react_agent.run(task)

                print("Reasoning trace:")
                for step in result['reasoning_trace']:
                    if 'thought' in step:
                        print(f"  THOUGHT: {step['thought'][:100]}...")
                    if 'action' in step:
                        print(f"  ACTION: {step['action']}")

                print(f"\nAnswer: {result['answer']}")
                print(f"Tools used: {[t['tool'] for t in result['tools_used']]}")
                print()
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
