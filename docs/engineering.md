# MinuteTrace component map

The product's unit of work is an audio file, its transcript, and a human-reviewed decision linked to a bounded excerpt. The speech model is outside this change set. No part of the application needs a hosted transcription or notes service.

| Layer | Current component | What we own and improve | What qualifies as better |
| --- | --- | --- | --- |
| Input | Browser file picker; Python `wave` for PCM WAV; loopback upload | Import checks and normalized local audio. Keep consent before processing and preserve clip timing. | Start from an ordinary recording with no manual conversion; unsupported input gives a clear, retryable message. |
| Transcription adapter | `whisper-cli`/whisper.cpp; Windows runtime includes SDL2 | Invocation, limits, output validation, progress and recovery. Retain the same multilingual Whisper model and package checksums. | Never display an out-of-bounds quote as verified; retain the source when the engine fails. |
| Data and sources | SQLite, the Python standard library, local WAV files | Schema, transactions, recovery, quoted text and source ranges. | An interrupted job does not erase completed notes; replacing a transcript must not silently move an existing source citation. |
| Review UI | Plain HTML, CSS, JavaScript and native browser playback | Keyboard navigation, language, playback speed and replay without moving the source bounds. | Review a real excerpt faster, including narrow viewports, without losing focus or changing the decision's source. |
| Export | Python's ZIP and Markdown output | The generated minutes, references and the audio opt-in. | Open the export offline; the default contains no audio, and opting in adds only cited excerpts. |
| Local app shell | CPython, its local HTTP server and the platform browser | Loopback launch, data location, app shutdown and a predictable startup error. | Start on a supported machine with no installed Python; retryable failures do not destroy the library. |
| Native distribution | PyInstaller, CMake/compilers for some targets, GitHub Actions | Portable packaging, correct system/CPU labels, integrity verification and release smoke tests. | Every advertised download must start, transcribe and export through the actual extracted app. Keep dependency notices with the release. |

## Reports that inform the design

- Python's [wave module](https://docs.python.org/3/library/wave.html) is a PCM WAV reader, not a general audio decoder. Our app's additional limits are product decisions, not a requirement of every decoder.
- A [whisper.cpp timing report](https://github.com/ggml-org/whisper.cpp/issues/4046) describes token and segment offsets on different time bases with VAD enabled. MinuteTrace uses segment offsets and does not enable that VAD/token mode. The report informs the boundary test; it is not evidence that the current MinuteTrace build has that upstream bug.
- PyInstaller's [packaging documentation](https://www.pyinstaller.org/en/stable/operating-mode.html) explains the extra startup extraction in one-file mode. A user asking for one download does not require one executable file: our tested portable archives contain the complete directory so the runtime does not unpack a model on every launch.
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html) provide a well-defined boundary for updating notes and citations together. A home-grown database, runtime, decoder or archive reader would need evidence of a user benefit before it replaces an established component.

These are acceptance criteria, not claims that all improvements have shipped. The source and release notes distinguish code under development from verified downloads.
