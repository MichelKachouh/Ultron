
from intelligence import UltronIntelligence
from memory import load_memory, save_memory, MemoryLoadError


def main():
    print("ULTRON — Personal AI Assistant")

    try:
        history = load_memory()
    except MemoryLoadError as error:
        print(f"ULTRON: {error}")
        print("Your existing memory file has not been changed.")
        return

    try:
        ultron = UltronIntelligence()
    except ValueError as error:
        print(f"ULTRON: {error}")
        return

    print("ULTRON: Online. Type 'exit' to quit.")

    try:
        while True:
            user_input = input("\nYou: ").strip()

            if user_input.lower() == "exit":
                break

            if not user_input:
                continue

            answer = ultron.respond(user_input, history)

            if answer is None:
                continue

            updated_history = history + [
                {"role": "user", "parts": [{"text": user_input}]},
                {"role": "model", "parts": [{"text": answer}]}
            ]

            try:
                save_memory(updated_history)
            except OSError as error:
                print(f"ULTRON: Memory save failed: {error}")
                print("Stopping to protect conversation history.")
                break

            history = updated_history

    except (KeyboardInterrupt, EOFError):
        print("\nULTRON: Session interrupted.")

    finally:
        ultron.close()
        print("ULTRON: Shutting down. Goodbye.")


if __name__ == "__main__":
    main()
