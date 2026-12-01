# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.1]

Maintenance release: removes Home Assistant deprecation warnings and adds automated validation.

### Fixed
- Removed the deprecated `CONN_CLASS_LOCAL_POLL` connection class from the config flow. It logged a warning on every setup and will be removed in Home Assistant Core 2027.5.0. The integration is still declared as local polling through `iot_class` in the manifest.
- `DeviceInfo` is now imported from `homeassistant.helpers.device_registry`.
- Manifest now passes hassfest: dropped the unsupported `translations` key and the `pyserial` requirement (already provided by Home Assistant), added `issue_tracker` and `categories`.
- Moved the bundled state labels out of `translations/` into `state_labels/`, since hassfest only accepts Home Assistant's own schema in that folder. Displayed state names are unchanged.

### Added
- GitHub Actions: hassfest, HACS validation and lint/compile checks on every push and pull request, plus automatic GitHub releases for `v*` tags.
- Expanded README: configuration reference, how it works, troubleshooting and contributing sections.

## [1.0.0]

Initial release.

[1.0.1]: https://github.com/valimaties/jaf-voltage-regulator/releases/tag/v1.0.1
[1.0.0]: https://github.com/valimaties/jaf-voltage-regulator/releases/tag/v1.0.0
