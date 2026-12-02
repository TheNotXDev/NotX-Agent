"""Operator-selected snapshots of provider settings in the private NotX config."""
from dataclasses import asdict
import re

from .config import load_config, update_config
from .providers import configured_provider

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def _profiles(config):
    profiles = config.get("provider_profiles", {})
    if not isinstance(profiles, dict) or any(not _NAME.fullmatch(key) for key in profiles):
        raise ValueError("Invalid saved provider profile data.")
    return profiles


def names():
    return sorted(_profiles(load_config()))


def change(action, name):
    if not _NAME.fullmatch(name):
        raise ValueError("Choose a profile name of 1–64 letters, digits, underscores or hyphens.")

    def apply(config):
        profiles = _profiles(config)
        if action == "save":
            settings = configured_provider(config)
            if settings.name == "none":
                raise ValueError("Configure a provider before saving a profile.")
            profiles[name] = asdict(settings)
        elif name not in profiles:
            raise ValueError("Provider profile not found.")
        elif action == "use":
            settings = configured_provider({"provider": profiles[name]})
            if settings.name == "none":
                raise ValueError("Saved profile does not contain a provider.")
            config["provider"] = asdict(settings)
        elif action == "remove":
            del profiles[name]
        else:
            raise ValueError("Unknown profile action.")
        config["provider_profiles"] = profiles

    update_config(apply)
