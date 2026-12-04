"""Setuptools build hooks for the NotX distribution."""
from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPyWithoutDeferredMessaging(build_py):
    """Keep legacy fail-closed adapters in source tests, not the V1 wheel."""

    _deferred_modules = {"discord_bot", "telegram_bot"}

    def find_package_modules(self, package, package_dir):
        modules = super().find_package_modules(package, package_dir)
        if package == "notx":
            return [
                module for module in modules
                if module[1] not in self._deferred_modules
            ]
        return modules


setup(cmdclass={"build_py": BuildPyWithoutDeferredMessaging})
