
from pathlib import Path
import argparse
import os

from intelligence import UltronIntelligence
from memory import MemoryLoadError
from voice.session import VoiceSession


MODEL_PATH = Path(__file__).resolve().parent / "models" / "vosk-en"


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
    parser = argparse.ArgumentParser(description="ULTRON local voice console")
    parser.add_argument("--model", default=os.getenv("ULTRON_VOSK_MODEL", str(MODEL_PATH)))
    parser.add_argument("--device", default=os.getenv("ULTRON_INPUT_DEVICE"))
    parser.add_argument("--devices", action="store_true", help="List inputs without loading Gemini or Vosk")
    args = parser.parse_args()
    if args.devices:
        from voice.audio import AudioCapture
        from voice.controller import VoiceController
        print(AudioCapture(VoiceController()).list_devices())
        return
    print("=" * 45)
    print("ULTRON - PHASE 5 VOICE")
    print("=" * 45)

    if not Path(args.model).is_dir():
        print(f"Missing speech model: {args.model}")
        return

    try:
        intelligence = UltronIntelligence()
    except ValueError as error:
        print(f"ULTRON: {error}")
        return

    try:
        session = VoiceSession(
            intelligence=intelligence,
            model_path=args.model,
            event_callback=display_event,
        )
        session.microphone.device = int(args.device) if args.device and args.device.isdigit() else args.device

    except MemoryLoadError as error:
        print(f"ULTRON: {error}")
        print("Your existing memory file has not been changed.")
        intelligence.close()
        return

    except ImportError:
        print("Install optional voice dependencies: python -m pip install -r requirements-voice.txt")
        intelligence.close()
        return

    except Exception:
        intelligence.close()
        raise

    print("\nStandalone voice denies tools. Use the desktop for explicit tool approvals.")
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
