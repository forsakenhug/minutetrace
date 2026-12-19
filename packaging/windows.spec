# Two tiny launchers, one copy of the model, interpreter, and application.
import json
import os
from pathlib import Path

inputs = json.loads(os.environ["MINUTETRACE_WINDOWS_INPUTS"])
root = Path(SPECPATH).parent
engine = Path(inputs["engine"])
a = Analysis(
    [str(root / "app.py")],
    pathex=[str(root)],
    binaries=[(str(engine / "*.dll"), "engine/whisper/Release"),
              (str(engine / "whisper-cli.exe"), "engine/whisper/Release")],
    datas=[(str(root / "web"), "web"), (inputs["model"], "models"),
           (inputs["licenses"], "THIRD-PARTY")],
)
pyz = PYZ(a.pure)
def launcher(name, console):
    return EXE(
        pyz, a.scripts, [], exclude_binaries=True, name=name, console=console,
        icon=str(root / "packaging" / "assets" / "MinuteTrace.ico"), upx=False,
    )

desktop = launcher("MinuteTrace", console=False)
terminal = launcher("MinuteTrace-CLI", console=True)
bundle = COLLECT(desktop, terminal, a.binaries, a.datas, upx=False, name="MinuteTrace")
