import hashlib
import zipfile

import pytest
from notx import project_packages as packages


def test_offline_pinned_wheel_verified_in_project_only(tmp_path, monkeypatch):
    monkeypatch.setattr(packages, "workspace_root", lambda: tmp_path)
    wheel = tmp_path / "offline_example-1.0-py3-none-any.whl"
    info = "offline_example-1.0.dist-info/"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr(info + "METADATA", "Metadata-Version: 2.1\nName: offline-example\nVersion: 1.0\n")
        archive.writestr(info + "WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        archive.writestr(info + "RECORD", "".join(info + n + ",,\n" for n in ("METADATA", "WHEEL", "RECORD")))
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    monkeypatch.setattr(packages, "request_approval", lambda *a, **k: False)
    with pytest.raises(PermissionError):
        packages.install_wheel(wheel, digest)
    monkeypatch.setattr(packages, "request_approval", lambda action, risk, **k: risk == "high" and digest in action)
    with pytest.raises(PermissionError):
        packages.install_wheel(wheel, "0" * 64)
    monkeypatch.setattr(packages, "request_approval", lambda *a, **k: True)
    with pytest.raises(ValueError, match="mismatch"):
        packages.install_wheel(wheel, "0" * 64)
    assert not (tmp_path / ".venv").exists()
    result = packages.install_wheel(wheel, digest)
    assert result["previous_version"] is None and result["version"] == "1.0" and result["verified"]


def test_unsatisfied_dependency_cannot_report_success_and_can_be_rechecked(tmp_path, monkeypatch):
    monkeypatch.setattr(packages, "workspace_root", lambda: tmp_path)
    monkeypatch.setattr(packages, "request_approval", lambda *a, **kw: True)
    def build(name, requirements=""):
        wheel = tmp_path / f"{name}-1.0-py3-none-any.whl"
        info = f"{name}-1.0.dist-info/"
        with zipfile.ZipFile(wheel, "w") as archive:
            archive.writestr(info + "METADATA", f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n{requirements}")
            archive.writestr(info + "WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
            archive.writestr(info + "RECORD", "".join(info + n + ",,\n" for n in ("METADATA", "WHEEL", "RECORD")))
        return wheel, hashlib.sha256(wheel.read_bytes()).hexdigest()

    with pytest.raises(RuntimeError, match="requirements"):
        packages.install_wheel(*build("sample_app", "Requires-Dist: sample_dep==1.0\n"))
    packages.install_wheel(*build("sample_dep"))
    assert packages.verify_project("sample_app", "1.0")["verified"]
    with pytest.raises(RuntimeError, match="version"):
        packages.verify_project("sample_app", "2.0")
    monkeypatch.setattr(packages, "request_approval", lambda *a, **kw: False)
    monkeypatch.setattr(packages, "_run", lambda *a, **kw: pytest.fail("unapproved interpreter ran"))
    with pytest.raises(PermissionError):
        packages.verify_project("sample_app", "1.0")
