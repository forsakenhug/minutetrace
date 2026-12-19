# MinuteTrace

**A meeting record you can verify by listening.** Import an audio file you have permission to use, transcribe it offline, and link each decision to the exact excerpt behind it. Designed for study groups, volunteers, and small teams, not just developers.

![MinuteTrace demo: import audio, verify an excerpt, record a decision and export the minutes](docs/demo.gif)

| What you choose | First preview |
| --- | --- |
| Interface language | English, português (Brasil), español |
| Spoken language | Automatic detection or 99 languages exposed by the local Whisper engine |
| Export language | English, português (Brasil), español, independent of the interface and speech |
| Original transcript | Kept in the spoken language; changing the interface does not translate it |

## Start on Windows / Começar no Windows / Empezar en Windows

**Windows x64, Python 3.11 or newer.** Clone or download the repository. Run the one-time setup from PowerShell in the project folder; it downloads the pinned, multilingual [whisper.cpp](https://github.com/ggml-org/whisper.cpp) runtime and model into this folder. The app itself works without an account or an audio-upload service.

```powershell
powershell -NoProfile -File ".\Preparar motor.ps1"
```

Double-click **Abrir MinuteTrace.cmd**. The app opens on your own computer in your default browser. Keep the launcher window open while working. Press Ctrl+C in that window to exit.

- **Português:** escolha o idioma da interface, importe um WAV autorizado e escolha o idioma falado ou a detecção automática. Clique no trecho, confira a fala e registre a decisão. Você pode exportar a ata em outro idioma sem alterar a transcrição.
- **Español:** elige el idioma de la interfaz, importa un WAV autorizado y selecciona el idioma hablado o la detección automática. Escucha un fragmento y confirma la decisión antes de exportar el acta.
- **English:** import a 16-bit PCM WAV (up to 30 minutes and 150 MiB). Review or correct the transcript, listen to a source clip, and save your own confirmed decision. Export the meeting minutes and its source references.

## What stays local

- Recordings and the SQLite library are stored in `dados/` by default and are ignored by Git. This version imports files; it does not record a microphone or join calls.
- Export defaults to a ZIP containing only Markdown. You can deliberately include the cited audio clips if you have permission to share them. Review the export before sharing.
- MinuteTrace does not invent decisions, assign people, or translate meeting content when you switch UI languages. The review step is manual.
- Auto-detection and transcript quality vary with the input. The initial preview does not include speaker identification, automatic summaries, live capture, M4A import, or sync.

## Test and contribute

```sh
python -m unittest discover -s tests -p "test_*.py"
node --test tests/i18n.test.cjs
```

Unit checks do not need the audio engine. Please use nonpersonal test fixtures and never commit audio, model files, local databases, or session tokens. If you report a bug, describe the UI locale and the separate speech-language selection.

Concept reference: [Anarlog](https://github.com/fastrepl/anarlog). MinuteTrace is a separate implementation focused on source-linked, human-reviewed minutes. No model weights or third-party executables are distributed in this repository.
