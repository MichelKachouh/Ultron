
from pathlib import Path

from intelligence import UltronIntelligence
from memory import MemoryLoadError
from voice.session import VoiceSession


MODEL_PATH = Path("models") / "vosk-en"


def display_event(event):
    event_type = event["type"]
    data = event["data"]

    if event_type == "voice.state_changed":
        print(f"\n[STATE] {data['state']}")

    elif event_type == "voice.transcript_final":
        print(f"\n[YOU] {data['text']}")

    elif event_type == "voice.microphone_muted":
        print("\n[MICROPHONE] Muted")

    elif event_type == "voice.microphone_unmuted":
        print("\n[MICROPHONE] Unmuted")

    elif event_type == "voice.turn_interrupted":
        print("\n[VOICE] Interrupted")

    elif event_type == "voice.engine_error":
        print(
            f"\n[VOICE ERROR] {data['error_type']}"
        )


def main():
    print("=" * 45)
    print("ULTRON — PHASE 5 VOICE PROTOTYPE")
    print("=" * 45)

    if not MODEL_PATH.is_dir():
        print(f"Missing speech model: {MODEL_PATH}")
        return

    try:
        intelligence = UltronIntelligence()
    except ValueError as error:
        print(f"ULTRON: {error}")
        return

    try:
        session = VoiceSession(
            intelligence=intelligence,
            model_path=MODEL_PATH,
            event_callback=display_event,
        )

    except MemoryLoadError as error:
        print(f"ULTRON: {error}")
        print("Your existing memory file has not been changed.")
        intelligence.close()
        return

    except Exception:
        intelligence.close()
        raise

    print("\nCommands:")
    print("  listen   - Activate microphone")
    print("  mute     - Mute and stop listening")
    print("  unmute   - Allow microphone capture")
    print("  stop     - Interrupt current turn")
    print("  status   - Show voice status")
    print("  devices  - List audio devices")
    print("  quit     - Exit safely")

    try:
        while True:
            command = input("\nULTRON > ").strip().lower()

            if command == "listen":
                if session.controller.is_muted():
                    print("Microphone is muted.")
                    print("Type 'unmute' first.")
                    continue

                started = session.start_listening()

                if not started:
                    print("ULTRON is busy.")

            elif command == "mute":
                session.mute()

            elif command == "unmute":
                session.unmute()

            elif command == "stop":
                if not session.interrupt():
                    print("No active turn.")

            elif command == "status":
                print(session.get_status())

            elif command == "devices":
                print(session.microphone.list_devices())

            elif command == "quit":
                break

            elif command:
                print("Unknown command.")

    except (KeyboardInterrupt, EOFError):
        print("\nShutting down...")

    finally:
        try:
            session.close()
        finally:
            intelligence.close()

        print("ULTRON voice session closed.")


if __name__ == "__main__":
    main()
