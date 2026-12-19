# Developer tools from MinuteTrace

MinuteTrace is a meeting notebook. These focused projects came from building and testing its audio pipeline and desktop downloads. Each stands alone; none needs your MinuteTrace library, recordings or credentials.

| Tool | Use it when | What it gives you |
| --- | --- | --- |
| [Source Span Audit](https://github.com/forsakenhug/source-span-audit) | Your app links a transcript to audio and you want to check the timing contract before exporting clips. | Read-only validation against a source WAV, with JSON findings that don't need the transcript text. |
| [Local PCM](https://github.com/forsakenhug/local-pcm) | Your browser app accepts recordings but the next step expects a PCM WAV. | A small browser-side converter with a local demo and explicit decode limits. |
| [Portable Proof](https://github.com/forsakenhug/portable-proof) | Your users download a Windows ZIP and you need evidence about the executable it actually contains. | A static package check: archive integrity, launch mode and CPU architecture, without installing or running it. |

## See how they fit

1. Open Local PCM's demo and convert a short recording you are allowed to use, only if it isn't already a suitable WAV.
2. Run `python -m source_span_audit recording.wav transcript.json` beside the Source Span Audit checkout. A passing result proves a timing bound, not that the words are accurate.
3. Run `portable-proof Product-windows-x64.zip --contract product.json --checksums SHA256SUMS` after installing Portable Proof. Verify the exact archive and entrypoint you're handing to the user.

[MinuteTrace component map](engineering.md) documents the larger system. Use synthetic recordings and packages when reporting bugs.
