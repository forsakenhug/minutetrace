<p align="center"><img src="web/logo.svg" width="88" height="88" alt="MinuteTrace Fio solto logo"></p>

<h1 align="center">MinuteTrace</h1>

**A meeting record you can verify by listening.** Import an audio file you have permission to use, transcribe it offline, and link each decision to the exact excerpt behind it. Designed for study groups, volunteers, and small teams, not just developers.

[Download v0.5.0 Preview](https://github.com/forsakenhug/minutetrace/releases/tag/v0.5.0) · [Try with the sample](#try-with-the-sample) · [Share feedback](https://github.com/forsakenhug/minutetrace/issues/1)

![MinuteTrace demo: import audio, verify an excerpt, record a decision and export the minutes](docs/demo.gif)

Built for developers too: [reusable tools from MinuteTrace](docs/dev-tools.md).

| What you choose | First preview |
| --- | --- |
| Interface language | English, português (Brasil), español |
| Spoken language | Automatic detection or 99 languages exposed by the local Whisper engine |
| Export language | English, português (Brasil), español, independent of the interface and speech |
| Original transcript | Kept in the spoken language; changing the interface does not translate it |

### Review an agenda draft

For Portuguese, English or Spanish recordings, the app flags transcript excerpts that explicitly mention topics or next steps. Each suggestion links back to its audio. Unconfirmed suggestions stay separate from the minutes and are excluded from export unless you opt in. The draft can miss implied or split phrases; it does not infer people, due dates, or decisions.

## Download

Get the portable preview from [GitHub Releases](https://github.com/forsakenhug/minutetrace/releases). Choose your system and CPU. The app includes the transcription engine and multilingual model; you do not need Python, an account, or a separate model download.

| System | Direct download | Open after extracting the whole archive |
| --- | --- | --- |
| Windows x64 | [ZIP](https://github.com/forsakenhug/minutetrace/releases/download/v0.5.0/MinuteTrace-v0.5.0-windows-x64.zip) | `MinuteTrace.exe` |
| macOS | [Apple Silicon ZIP](https://github.com/forsakenhug/minutetrace/releases/download/v0.5.0/MinuteTrace-v0.5.0-macos-arm64.zip) · [Intel ZIP](https://github.com/forsakenhug/minutetrace/releases/download/v0.5.0/MinuteTrace-v0.5.0-macos-x64.zip) | `MinuteTrace.app` |
| Linux | [x64 archive](https://github.com/forsakenhug/minutetrace/releases/download/v0.5.0/MinuteTrace-v0.5.0-linux-x64.tar.gz) · [ARM64 archive](https://github.com/forsakenhug/minutetrace/releases/download/v0.5.0/MinuteTrace-v0.5.0-linux-arm64.tar.gz) | `./MinuteTrace/MinuteTrace` from a desktop session with a browser |

This is a portable preview, not a signed Windows installer or an Apple-notarized app. The release includes SHA-256 checksums. Do not disable system protections to run it.

The app supports 16-bit PCM WAV (up to 150 MiB) and browser-decodable MP3 or AAC/M4A (up to 24 MiB), all up to 30 minutes. Compressed import was tested in Edge on Windows. It creates a local 16 kHz mono PCM copy; the excerpt times refer to that copy. If your browser cannot decode a compressed file, use WAV.

## Try with the sample

You don't need a recording of your own. [Download the 34-second fictional meeting (WAV)](https://github.com/forsakenhug/minutetrace/releases/download/v0.4.0/MinuteTrace-Sample-PTBR.wav) and use it with the portable preview.

1. Extract the **entire** archive for your system, then launch MinuteTrace from the extracted folder.
2. Import the sample. Set the **spoken language** to Portuguese even if your interface is in English or Spanish.
3. Select the excerpt around **00:07** and listen to the end. Write down one decision, tick the confirmation box, and add it to the minutes. Click **Download decisions only (.md)** and open the downloaded Markdown. It should show the decision and its timestamp, without the transcript or audio.
4. [Tell us how it went](https://github.com/forsakenhug/minutetrace/issues/1): share your operating system, the last step you completed and whether you would try a second meeting. Don't attach meeting recordings, transcripts or minutes.

**PT-BR:** Baixe o WAV fictício acima e selecione Português como idioma **falado**. Ouça até o fim o trecho perto de **00:07**, escreva uma decisão, marque a confirmação e adicione à ata. Clique em **Baixar só decisões (.md)** e abra o arquivo baixado: ele traz a decisão e o tempo da fala, sem transcrição nem áudio. No link de feedback, basta dizer seu sistema e até onde conseguiu ir.

**ES:** Descarga el WAV de ejemplo y selecciona portugués como idioma **hablado**. Escucha hasta el final el fragmento de alrededor de **00:07**, escribe una decisión, marca la confirmación y añádela al acta. Pulsa **Descargar solo decisiones (.md)** y abre el archivo descargado: contiene la decisión y su marca de tiempo, sin transcripción ni audio. En el enlace de comentarios, indica qué sistema usaste y hasta qué paso llegaste.

## First meeting / Primeira reunião / Primera reunión

- **EN:** Import a supported audio file you have permission to use. Wait for the offline transcript, listen to the relevant excerpt, confirm the decision, and export your minutes.
- **PT-BR:** Importe um áudio compatível com autorização. Aguarde a transcrição local, ouça o trecho, confirme a decisão e exporte a ata.
- **ES:** Importa un audio compatible con autorización. Espera la transcripción local, escucha el fragmento, confirma la decisión y exporta el acta.

## Run from source on Windows

**Windows x64, Python 3.11 or newer.** Clone or download the repository. Run the one-time setup from PowerShell in the project folder; it downloads the pinned, multilingual [whisper.cpp](https://github.com/ggml-org/whisper.cpp) runtime and model into this folder. The app itself works without an account or an audio-upload service.

```powershell
powershell -NoProfile -File ".\Preparar motor.ps1"
```

Double-click **Abrir MinuteTrace.cmd**. The app opens on your own computer in your default browser. Keep the launcher window open while working. Press Ctrl+C in that window to exit.

- **Português:** escolha o idioma da interface, importe um áudio autorizado e escolha o idioma falado ou a detecção automática. Clique no trecho, confira a fala e registre a decisão. Você pode exportar a ata em outro idioma sem alterar a transcrição.
- **Español:** elige el idioma de la interfaz, importa un audio autorizado y selecciona el idioma hablado o la detección automática. Escucha un fragmento y confirma la decisión antes de exportar el acta.
- **English:** import a supported audio file (up to 30 minutes). Review or correct the transcript, listen to a source clip, and save your own confirmed decision. Export the meeting minutes and its source references.

## What stays local

- The portable app keeps imported recordings and its SQLite library in your user data folder. Running from source keeps them in `dados/` by default. This preview imports files; it does not record your microphone or join calls.
- Export options in v0.5.0: download the full minutes directly as Markdown; download decisions only, with timestamps but no transcript, quotations or draft; or export a ZIP. ZIP is text-only unless you deliberately include cited audio. Review the result before sharing.
- MinuteTrace does not invent decisions, assign people, or translate meeting content when you switch UI languages. The review step is manual.
- Auto-detection and transcript quality vary with the input. The initial preview does not include speaker identification, automatic summaries, live capture, or sync.

## Test and contribute

```sh
python -m unittest discover -s tests -p "test_*.py"
node --test tests/i18n.test.cjs
```

Unit checks do not need the audio engine. Please use nonpersonal test fixtures and never commit audio, model files, local databases, or session tokens. If you report a bug, describe the UI locale and the separate speech-language selection.

The source tree does not vendor model weights or third-party executables. Portable downloads bundle the speech engine and model with their license notices.
