"""Loads this integration's own bundled translations directly from disk.

Home Assistant's normal entity translation machinery (translation_key) always
follows hass.config.language / the viewing user's language. This integration
also offers a per-entry language override (const.CONF_LANGUAGE) so entity and
state names can be pinned to a specific language regardless of the system
language; that override is resolved here instead.
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from .const import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES

_LOGGER = logging.getLogger(__name__)

_TRANSLATIONS_DIR = Path(__file__).parent / "translations"
_FALLBACK_LANGUAGE = "en"


@lru_cache(maxsize=None)
def _load_language_file(language: str) -> dict:
    path = _TRANSLATIONS_DIR / f"{language}.json"
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        _LOGGER.warning("Could not load bundled translations for '%s': %s", language, e)
        return {}


def preload_language(language: str) -> None:
    """Force-load and cache a language file.

    Entities call get_entity_name/get_state_label synchronously from their
    (non-async) __init__/properties, on the event loop — file I/O is not
    allowed there. Call this once via hass.async_add_executor_job during
    async_setup_entry so the lru_cache is already warm by the time any
    entity is constructed.
    """
    _load_language_file(language)


def resolve_language(language: str, system_language: str) -> str:
    """Resolve the configured language option to a concrete, supported language."""
    if language and language != DEFAULT_LANGUAGE:
        return language if language in SUPPORTED_LANGUAGES else _FALLBACK_LANGUAGE
    return system_language if system_language in SUPPORTED_LANGUAGES else _FALLBACK_LANGUAGE


def get_entity_name(language: str, platform: str, key: str) -> str | None:
    """Look up entity.<platform>.<key>.name from translations/<language>.json."""
    data = _load_language_file(language)
    try:
        return data["entity"][platform][key]["name"]
    except (KeyError, TypeError):
        return None


def get_state_label(language: str, key: str, value) -> str | None:
    """Look up state.<key>.<value> from translations/<language>.json."""
    data = _load_language_file(language)
    try:
        return data["state"][key][str(value)]
    except (KeyError, TypeError):
        return None


def apply_entity_name(entity, coordinator, platform: str, key: str) -> None:
    """Set the entity's display name according to the coordinator's language option.

    "auto" (the default) keeps using Home Assistant's own translation_key
    machinery, which follows the viewing user's own language live, without
    needing a reload. An explicit override bypasses that and bakes in a name
    from this integration's bundled translations for the chosen language.
    """
    if coordinator.language == "auto":
        entity._attr_translation_key = key
    else:
        name = get_entity_name(coordinator.resolved_language, platform, key)
        entity._attr_name = name or key.replace("_", " ").title()
