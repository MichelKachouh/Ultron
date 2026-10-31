# Phase 5 — Voice Intelligence & Real-Time Interaction

Finalization report: 2026-10-31. Branch: `feature/phase5-finalization`.

The explicit-activation voice path is implemented and verified within the limits
below. The desktop uses the existing Gemini chat worker, dispatcher, audit logger,
and approval dialog. V3.1 remains the active renderer. No rendering assets,
prototypes, tool definitions, security policy, or Phase 1–4 feature layout changed.
The working tree was clean before Phase 5 began; no uncommitted Phase 4 work was
overwritten. This branch is based on the existing V4 branch without merging it.

## Inspection findings and fixes

| Finding | Final behavior |
|---|---|
| Desktop mic control was a placeholder | Separate MUTE/ARM and LISTEN controls occupy the existing control row. LISTEN captures one utterance. |
| Fixed RMS threshold and 100 ms audio frames | WebRTC VAD mode 2 on 20 ms, mono, signed 16-bit, 16 kHz PCM; 60 ms onset, up to 200 ms pre-roll, 200 ms minimum voiced audio, 600 ms silent endpoint. |
| Capture overflow silently cancelled or was ignored | PortAudio status or queue overflow discards the entire utterance and reports an error. Incomplete commands at the 15-second limit are discarded. |
| Recognition ran only after recording | Vosk consumes accepted audio during capture; partial transcripts are throttled to at most about 10 updates/second. Completed Vosk segments are retained before FinalResult. |
| TTS could block indefinitely and ignore a cancellation event | Hidden Windows process; 100 ms cancellation polling, terminate/kill fallback, 300-second deadline, pipes and model resources cleaned up. |
| TTS input encoding and process-launch ambiguity | Explicit UTF-8 stdin, a fixed script, absolute Windows PowerShell path, no shell interpolation of generated text. Speech is capped at 20,000 characters. |
| Console worker and command loop could both read approval from stdin | Standalone voice defaults to an explicit deny adapter. Desktop tool use requires the existing bound approval dialog. |
| Cancellation could race memory save | Standalone save and cancellation share a commit lock. Desktop save occurs on the UI thread. Cancel before commit discards the voice pair; cancel during playback retains the already completed answer. |
| Chat store validated only its outer structure | Nested roles/text/IDs/timestamps validated; duplicates and malformed entries rejected. Previously loaded files changed externally are not overwritten. |
| Streaming generator cleanup and retry cancellation were incomplete | Both Gemini streams and underlying iterators close on exit. Pre-cancelled requests make no network call, retry backoff observes cancellation, and cancellation prevents a follow-up tool-result request. |
| Muted state did not reach the orb | Idle+muted now selects the existing gray V3.1 asset; active processing still displays its actual state. |

All original voice files were inspected, including `voice/controller.py`,
`voice/states.py`, and `test_voice.py`; those three required no changes.

## Use

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-voice.txt
.\.venv\Scripts\python.exe ui_main.py
```

The microphone starts muted. Click MICROPHONE MUTED to arm it, then LISTEN.
Wait for LISTENING - SPEAK NOW, speak one utterance, and pause. The transcript
uses the selected conversation. Partial text appears in the composer placeholder;
only the final transcript enters chat. A successful completed response is saved
before speech begins. INTERRUPT cancels capture, generation/approval, or playback.
Muting cancels an active voice turn. Typed chat remains available and does not
automatically speak its answers.

The existing local model is `models/vosk-en`. The model is not downloaded by the
application. Override with `ULTRON_VOSK_MODEL`; use `ULTRON_INPUT_DEVICE` for an
audio device index or device-name substring. A compatible 16 kHz mono input is
required; unsupported devices fail explicitly instead of silently resampling.
Voice dependencies load lazily so missing optional audio packages do not prevent
normal text UI startup. Setup/device errors are shown as audio errors; install
the optional requirements and check Windows microphone permissions and the model.

```powershell
# List devices without loading Gemini or Vosk
.\.venv\Scripts\python.exe voice_main.py --devices
# Optional console, with explicit device selection
.\.venv\Scripts\python.exe voice_main.py --device 1 --model models\vosk-en
```

Console commands remain `unmute`, `listen`, `mute`, `stop`, `status`, `devices`,
and `quit`. Console tool requests are denied. Use the desktop when approving a
tool is required; neither recognized speech nor model output counts as consent.

## Security, memory, and cancellation

Audio stays local in bounded memory; no microphone recording is saved or sent
to Gemini. Final recognized text is sent through the ordinary chat pipeline.
Partial transcription never executes commands. There is no speech-to-shell
path and no automatic approval. Tests exercise denial, explicit approval through
the dispatcher, pending-approval cancellation, late response suppression, and
untrusted TTS text passed as data.

The desktop continues to use `conversations.json`; the console uses the original
validated `memory.json`. No migration or merging of these stores occurs. Both
retain atomic temp-file replacement. A failed voice save does not start speech
or report success. Existing console history is preserved without truncation.
An externally changed/corrupted file blocks the write; restart after resolving
the conflict. This is a single-writer application, not a multiprocess transactional
database: the pre-write revision check is not an OS-level file lock against a
simultaneous second process.

Cancellation is cooperative. Audio polling is 50 ms and TTS polling is 100 ms,
plus device/process shutdown. A synchronous Gemini SDK read can still wait for
its next chunk or configured timeout (default 30 seconds). Cancellation stops
later chunks, retries, follow-up requests, speech, and uncommitted memory; it
cannot undo an already completed tool operation. Vosk native model loading also
finishes before observing cancellation. Shutdown waits for the active worker;
it does not claim instantaneous termination of native/provider calls.

## Verification

Environment: Windows target laptop, Python 3.13.15, existing PySide6 6.12.0,
sounddevice 0.5.6, Vosk 0.3.45, WebRTC VAD wheels 2.0.14.post1. `pip check` passes.

- **64 Phase 5 tests passed**, zero failed: original controller/token tests plus
  audio/VAD, streaming recognition, TTS data safety and cancellation, session
  lifecycle, memory failures, network cancellation, and desktop integration.
- **101 full-suite tests passed**, zero failed, including the existing tools,
  security/reliability, UI storage, and V4 geometry regression tests.
- Native QML loaded successfully. Listening, speaking, interruption, and mute
  screenshots were captured from the Qt framebuffer and inspected. This UI
  smoke test uses simulated voice/provider events and a temporary conversation
  store; it is not a live spoken conversation.
- A real System.Speech-generated **4.015-second** known utterance was recognized
  correctly by Vosk, both directly and through the VAD/streaming path. Final
  measured model load was **0.529 s**, direct recognition **0.831 s**. These are
  single diagnostic samples, not broad latency benchmarks.
- Real microphone capture delivered **48 blocks** in about one second with no
  reported overflow. The actual AudioCapture cancellation path discarded audio
  and released its stream in **0.479 s**, with cancellation scheduled at 0.3 s.
- Real Windows TTS completed the test phrase. A repeated phrase was cancelled
  in **1.116 s**, with cancellation scheduled at 1 s. **Audibility was not
  independently verified.**
- A live Gemini test with no history and all tools denied returned
  `voice streaming verified` through **two stream callbacks in 4.965 s**.

Evidence: [audio diagnostics](artifacts/phase5/audio_verification.json),
[live Gemini](artifacts/phase5/gemini_verification.json),
[test run](artifacts/phase5/tests.json),
[listening UI](artifacts/phase5/ui_listening.png),
[speaking UI](artifacts/phase5/ui_speaking.png),
[muted UI](artifacts/phase5/ui_muted.png).

During development, new tests caught a rollback lookup error after clearing the
conversation dictionary; this was fixed and rerun successfully. The first UI
capture harness lacked the QQuickWindow type import; the harness was fixed and
all screenshots recaptured. Restricted execution produced a System.Speech
initialization error and blocked a Gemini connection. Both checks subsequently
passed with normal Windows/network access; the application was not changed to
bypass Windows permissions.

```powershell
.\.venv\Scripts\python.exe -m unittest test_voice test_voice_pipeline test_voice_ui -q
.\.venv\Scripts\python.exe -m unittest -q
.\.venv\Scripts\python.exe -m ui.verify_voice_ui
# Explicitly captures transient microphone samples and speaks a known phrase:
.\.venv\Scripts\python.exe -m voice.diagnostics --microphone --speaker
```

## Remaining limitations and hardware acceptance

No optional wake word is enabled or implemented. The repository has no validated
ULTRON wake-word model or false-activation data. Repurposing free-form recognition
as an always-on wake-word detector would be an unverified feature. Explicit
activation is the finalized path for this phase.

The interaction is half-duplex: microphone capture closes before Gemini/TTS.
Interruption is via the UI button, mute, or console `stop`; spoken barge-in and
acoustic echo cancellation are not implemented. TTS begins after the complete
answer is safely saved, not sentence-by-sentence while Gemini is streaming.
Long pauses can end an utterance; the 600 ms endpoint deliberately favors lower
latency. Speak one command per activation. VAD filters speech-like activity but
is not speaker authentication or a noise-cancellation system.

Still requires human verification: speaker audibility/volume, the user's accent
and natural commands in quiet/noisy rooms, Bluetooth/headset/device switching,
unplug/replug recovery, and sustained conversation. English recognition is
limited by the installed Vosk model. No word-error-rate, long-session soak, or
end-to-end human microphone → live Gemini → audible reply test is claimed.

## Changed files and scope

| Files | Phase 5 purpose |
|---|---|
| `voice/audio.py`, `voice/speech.py`, `voice/session.py` | Capture/VAD, streamed ASR, cancellable TTS, persistence/lifecycle |
| `voice/approval.py`, `voice/diagnostics.py`, `voice_main.py` | Safe console approval behavior, reproducible hardware checks, setup/device controls |
| `ui/voice_bridge.py`, `ui/controller.py`, `ui/application.py` | Audio worker/signals, existing chat/approval integration, shutdown |
| `ui/qml/components/ConversationPanel.qml` | Mic/listen controls and live transcript within existing layout |
| `ui/storage.py` | Validation and external-change protection for voice conversations |
| `intelligence.py`, `network.py` | Voice-required cooperative stream cancellation and cleanup; normal tool routing unchanged |
| `test_voice_pipeline.py`, `test_voice_ui.py`, `ui/verify_voice_ui.py` | Automated regressions and native UI capture |
| `requirements-voice.txt`, `PHASE5.md`, `artifacts/phase5/*` | Optional dependencies, report, verification evidence |

Implementation references: the
[official Vosk microphone example](https://github.com/alphacep/vosk-api/blob/master/python/example/test_microphone.py)
and [sounddevice source/API](https://github.com/spatialaudio/python-sounddevice/blob/master/src/sounddevice.py)
informed the raw-PCM capture/recognition integration. Local executable checks,
rather than documentation alone, establish the results above.
