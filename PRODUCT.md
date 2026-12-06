# Product

<!-- impeccable:product-schema 1 -->

## Platform

adaptive

## Stack
Existing codebase: Python 3.13 + PySide6 (Qt Quick / QML) desktop app on Windows. UI in `ui/qml`, controller in `ui/controller.py`. Not a web product; the platform value is the closest schema option, and Windows desktop is the only target.

## Users
A single owner running a private, local AI assistant on their own Windows laptop. They use it by voice and by typing, and keep an eye on system state, the operation log and tool-approval requests while it works.

## Product Purpose
ULTRON is a personal AI assistant (Gemini-backed) with a desktop command interface. It talks, listens, runs allowlisted tools behind explicit approval, and shows what it is doing. Success: the owner trusts what it is doing at a glance and enjoys using it.

## Positioning
A private, auditable personal assistant whose interface shows verified activity (network, tools, memory) instead of invented "thinking" theatre, centered on a live 3D holographic core that reacts to real audio and state.

## Operating Context
Used in sessions on a laptop (MX570 A GPU, Qt D3D11). Window default 1500x900, minimum 1180x720. Core renders with Live 3D or V3.1 renderers at Low/Balanced/High quality. A floating orb shares the same controller.

## Capabilities and Constraints
- Must keep on the main screen: 3D core, chat, system telemetry. Operation log and conversation archive stay available.
- QML object names and controller contracts are exercised by the verify scripts (`activityNodes`, `activityNode_*`, `rendererSelector`, `dashboardCore`, `mainDashboard`) and must be preserved.
- Voice capture/TTS and tool approval are real; the UI never executes tools itself.
- GPU telemetry is genuinely unavailable and is shown as such.
- Visualization shows execution context only, never private reasoning.

## Brand Commitments
Name ULTRON, spaced wordmark. Sci-fi cockpit feel was confirmed by the owner for the redesign. Amber/black identity is the incumbent look, not a binding commitment.

## Evidence on Hand
Screenshots and benchmarks in `artifacts/`. No external customers or testimonials.

## Product Principles
1. Show verified state, never decorative claims.
2. The core is the heart of the screen; everything else supports it.
3. Glanceable from a distance, precise up close.
4. The owner stays in control: approvals and interrupts are always reachable.

## Accessibility & Inclusion
Reduced-motion option exists and must keep working. Text must remain readable at the minimum window size.
