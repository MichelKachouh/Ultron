"""Standalone interactive prototype; optional WAV meter follows real playback."""
import argparse
import json
import os
from pathlib import Path
import sys

from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow

from live_audio import WaveEnvelope


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio",type=Path,help="Mono PCM16 TTS WAV; 4 plays it")
    parser.add_argument("--adapter",type=int,default=1,help="1 is MX570 A on this laptop")
    parser.add_argument("--verify-audio",action="store_true",help="Play briefly, interrupt, save meter verification, then exit")
    args = parser.parse_args()
    os.environ.update(QSG_RHI_BACKEND="d3d11",QT_D3D_ADAPTER_INDEX=str(args.adapter))
    envelope = WaveEnvelope(args.audio) if args.audio else None
    if args.verify_audio and not envelope:
        parser.error("--verify-audio requires --audio")
    app = QGuiApplication(sys.argv[:1])
    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(Path(__file__).resolve().parent/"qml/prototypes/LiveCorePrototype.qml")))
    if not engine.rootObjects():
        return 2
    window = engine.rootObjects()[0]
    window.setProperty("showHelp",True)
    orb = window.findChild(QObject,"orb")
    player = QMediaPlayer()
    output = QAudioOutput()
    player.setAudioOutput(output)
    output.setVolume(.7)
    if envelope:
        player.setSource(QUrl.fromLocalFile(str(args.audio.resolve())))
        window.setProperty("audioAvailable",True)
    errors=[]
    def audio_error(error,message):
        errors.append(message)
        print(f"Audio error: {message}",file=sys.stderr)
    player.errorOccurred.connect(audio_error)
    observed=[]

    def speak():
        orb.setProperty("coreState","speaking")
        if envelope:
            player.setPosition(0)
            player.play()

    def tick():
        if orb.property("coreState") != "speaking":
            player.stop()
        playing = player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        window.setProperty("speechLevel",envelope.at(player.position()/1000) if envelope and playing else 0.0)
        if args.verify_audio:
            observed.append((player.position(),window.property("speechLevel"),playing))

    window.speechRequested.connect(speak)
    timer = QTimer()
    timer.setInterval(20)
    timer.timeout.connect(tick)
    if envelope:
        timer.start()
    app.aboutToQuit.connect(player.stop)
    verification=[]
    if args.verify_audio:
        def finish_verification():
            result=dict(max_position_ms=max(row[0] for row in observed),
                peak_level=max(row[1] for row in observed),final_level=window.property("speechLevel"),
                stopped=player.playbackState()==QMediaPlayer.PlaybackState.StoppedState,errors=errors)
            result["passed"]=result["max_position_ms"]>500 and result["peak_level"]>0 and result["final_level"]==0 and result["stopped"] and not errors
            verification.append(result["passed"])
            path=Path(__file__).resolve().parents[1]/"artifacts/live_core/audio_playback_checks.json"
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(result),flush=True)
            app.quit()
        QTimer.singleShot(500,speak)
        QTimer.singleShot(2500,lambda:orb.setProperty("coreState","muted"))
        QTimer.singleShot(3000,finish_verification)
    status=app.exec()
    return 1 if args.verify_audio and verification!=[True] else status


if __name__ == "__main__":
    raise SystemExit(main())
