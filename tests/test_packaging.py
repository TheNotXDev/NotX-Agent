import os
import subprocess
import sys
import zipfile
from pathlib import Path


def test_wheel_excludes_deferred_messaging_and_installs_cli(tmp_path):
    root = Path(__file__).resolve().parents[1]
    wheel_dir = tmp_path / "wheelhouse"
    target = tmp_path / "installed"
    wheel_dir.mkdir()
    target.mkdir()

    subprocess.run(
        [
            sys.executable, "-m", "pip", "wheel",
            "--no-deps", "--no-build-isolation",
            "--wheel-dir", str(wheel_dir), str(root),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    wheels = list(wheel_dir.glob("*.whl"))
    assert len(wheels) == 1

    with zipfile.ZipFile(wheels[0]) as wheel:
        names = set(wheel.namelist())
        assert "notx/discord_bot.py" not in names
        assert "notx/telegram_bot.py" not in names
        entry_points = next(
            name for name in names if name.endswith(".dist-info/entry_points.txt")
        )
        scripts = wheel.read(entry_points).decode("utf-8")
        assert "notx = notx.cli:main" in scripts
        assert "notx-conversations = notx.conversation_cli:main" in scripts

    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-deps", "--target", str(target), str(wheels[0])],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(target)
    result = subprocess.run(
        [
            sys.executable, "-c",
            "import sys; from notx.cli import main; sys.argv=['notx', '--help']; main()",
        ],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout.lower()
