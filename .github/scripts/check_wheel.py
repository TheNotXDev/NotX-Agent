"""Build NotX and verify the console launcher from a clean wheel install."""
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from venv import EnvBuilder


def main():
    root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHONUTF8"] = "1"
    with TemporaryDirectory(prefix="notx-wheel-") as temp:
        work = Path(temp)
        source = work / "source"
        source.mkdir()
        for name in ("pyproject.toml", "README.md", "setup.py"):
            shutil.copy2(root / name, source / name)
        shutil.copytree(
            root / "src", source / "src",
            ignore=shutil.ignore_patterns("*.egg-info", "__pycache__"),
        )
        wheelhouse = work / "wheelhouse"
        env["NOTX_HOME"] = str(work / "data")
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(wheelhouse), str(source)],
            cwd=work, env=env, check=True,
        )
        wheel, = wheelhouse.glob("notx_agent-*.whl")
        with zipfile.ZipFile(wheel) as archive:
            packaged = set(archive.namelist())
            forbidden = {"notx/discord_bot.py", "notx/telegram_bot.py"} & packaged
            if forbidden:
                raise RuntimeError(f"Deferred messaging adapters leaked into the wheel: {sorted(forbidden)}")
        installed = work / "installed"
        builder = EnvBuilder(with_pip=True)
        builder.create(installed)
        scripts = installed / ("Scripts" if os.name == "nt" else "bin")
        windows = os.name == "nt"
        python = scripts / ("python.exe" if windows else "python")
        launcher = scripts / ("notx.exe" if windows else "notx")
        subprocess.run(
            [python, "-I", "-m", "pip", "install", "--no-deps", "--no-index", str(wheel)],
            cwd=work, env=env, check=True,
        )
        subprocess.run(
            [python, "-I", "-c",
             "from importlib.metadata import distribution; d = distribution('notx-agent'); "
             "assert any(e.group == 'console_scripts' and e.name == 'notx' and "
             "e.value == 'notx.cli:main' for e in d.entry_points); print(d.metadata['Name'], d.version)"],
            cwd=work, env=env, check=True,
        )
        conversation_launcher = scripts / ("notx-conversations.exe" if windows else "notx-conversations")
        subprocess.run([conversation_launcher, "--help"], cwd=work, env=env, check=True,
                       capture_output=True)
        for command, expected in (("--help", "usage: notx"), ("soul", "# NotX Agent")):
            result = subprocess.run(
                [launcher, command], cwd=work, env=env, check=True,
                capture_output=True, encoding="utf-8",
            )
            if expected not in result.stdout:
                raise RuntimeError(f"Installed notx {command} did not produce expected output")
        print("Wheel install, notx launcher, and packaged SOUL verified.")


if __name__ == "__main__":
    main()
