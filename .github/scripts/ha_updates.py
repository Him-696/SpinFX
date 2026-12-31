"""Exercise the update blueprint in a disposable Home Assistant Core."""
import ast
import asyncio
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from release_channels import check_channels

from aiohttp import ThreadedResolver
from awesomeversion import AwesomeVersion
import yaml

from homeassistant import bootstrap, loader
from homeassistant.components import persistent_notification as bell
from homeassistant.components.hassio.update import ENTITY_DESCRIPTION, SupervisorAddonUpdateEntity
from homeassistant.components.update import UpdateEntity
from homeassistant.core import HomeAssistant

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = Path("blueprints/automation/spinfx_updates.yaml")
APP = "update.spinfx_studio"
COMPANION = "update.spinfx_companion"
OTHER = "update.another_app"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def check_versions():
    config = yaml.safe_load((ROOT / "spinfx/config.yaml").read_text())
    version = config["version"]
    assert config["slug"] == "spinfx", "Changing the slug breaks the update path"
    module = ast.parse((ROOT / "spinfx/app.py").read_text())
    versions = [ast.literal_eval(n.value) for n in module.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "VERSION" for t in n.targets)]
    assert versions == [version], "App version must match spinfx/config.yaml"
    changelog = (ROOT / "spinfx/CHANGELOG.md").read_text()
    sections = re.findall(r"^## (.+)$", changelog, re.MULTILINE)
    assert sections and sections[0] == version, "Start release notes with ## followed by the version alone"
    assert all(re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", v) for v in sections)
    base = os.getenv("BASE_SHA", "")
    if re.fullmatch("[0-9a-f]{40}", base) and base != "0" * 40:
        previous = yaml.safe_load(git("show", base + ":spinfx/config.yaml"))["version"]
        changed = git("diff", "--name-only", base, "HEAD", "--", "spinfx/").splitlines()
        runtime = [p for p in changed if not p.lower().endswith(".md")]
        if previous != version or (runtime and os.getenv("TARGET_BRANCH") in {"main", "candidate-1.4.0"}):
            assert AwesomeVersion(version) > AwesomeVersion(previous), (
                f"Home Assistant needs a newer app version than {previous} for these changes"
            )
    print(f"App version {version} matches the manifest, runtime and release notes.")


class Resolver(ThreadedResolver):
    async def real_close(self):
        await self.close()


class DemoUpdate(UpdateEntity):
    def __init__(self, installed, latest):
        self._attr_installed_version = installed
        self._attr_latest_version = latest


@patch("homeassistant.components.network.network.async_load_adapters", return_value=[])
@patch("homeassistant.helpers.aiohttp_client._async_make_resolver", new=lambda hass: Resolver())
async def exercise(hass, _adapters):
    hass.config.skip_pip = True
    loader.async_setup(hass)
    assert await bootstrap.async_from_config_dict({
        "persistent_notification": {},
        "automation": [{
            "id": "spinfx_test",
            "alias": "SpinFX test",
            "use_blueprint": {"path": BLUEPRINT.name, "input": {"watched": [APP, COMPANION]}},
        }],
    }, hass)

    def set_update(item, latest, installed="1.3.0", *, state=None, **changes):
        native = DemoUpdate(installed, latest)
        attrs = dict(installed_version=installed, latest_version=latest, in_progress=False,
                     title="SpinFX Companion" if item == COMPANION else "SpinFX")
        attrs.update(changes)
        hass.states.async_set(item, state or native.state, attrs)

    def notes():
        return {k: v for k, v in bell._async_get_or_create_notifications(hass).items()
                if k.startswith("spinfx_")}

    async def settle():
        await hass.async_block_till_done()
        return notes()

    app_id = "spinfx_update_spinfx_studio"
    other_id = "spinfx_update_spinfx_companion"
    set_update(APP, "1.4.0")
    set_update(COMPANION, "1.4.0", "1.4.0")
    await hass.async_start()
    notices = await settle()
    assert hass.states.is_state("automation.spinfx_test", "on")
    assert list(notices) == [app_id], notices
    assert "1.3.0" in notices[app_id]["message"] and "1.4.0" in notices[app_id]["title"]
    assert "(/config/updates)" in notices[app_id]["message"]
    print("Startup caught a pending update and ignored an up-to-date Companion.")

    saved = notices[app_id]
    set_update(OTHER, "2.0.0")
    set_update(APP, "1.4.0", release_summary="Only the notes changed")
    assert await settle() == {app_id: saved}
    set_update(COMPANION, "1.4.1", "1.4.0")
    set_update(APP, "1.4.2")
    notices = await settle()
    assert set(notices) == {app_id, other_id}
    assert "1.4.2" in notices[app_id]["title"]
    assert "Companion" in notices[other_id]["title"]
    assert "1.4.1" in notices[other_id]["message"]
    print("Independent notices, replacement while pending, unrelated updates and metadata passed.")

    set_update(APP, "1.4.2", state="off", skipped_version="1.4.2")
    set_update(COMPANION, "1.4.1", "1.4.1")
    assert not await settle()
    set_update(APP, "1.4.3", state="unavailable")
    set_update(COMPANION, None, "1.4.1", state="unknown")
    assert not await settle()
    set_update(APP, "1.4.3", in_progress=True)
    assert not await settle()
    set_update(APP, "1.4.3")
    assert list(await settle()) == [app_id]
    bell.async_dismiss(hass, app_id)
    set_update(APP, "1.4.3", release_summary="More notes")
    assert not await settle()
    await hass.services.async_call("automation", "trigger", {"entity_id": "automation.spinfx_test"}, blocking=True)
    assert list(await settle()) == [app_id]
    set_update(APP, "1.4.3", "1.4.3")
    assert not await settle()
    print("Skip, installation, outage, progress, recovery, dismissal and manual run passed.")

    # Use Core's actual Supervisor entity. Only the installed app and store
    # snapshot are simulated. No real Supervisor, devices or installs are touched.
    version = yaml.safe_load((ROOT / "spinfx/config.yaml").read_text())["version"]
    changes = (ROOT / "spinfx/CHANGELOG.md").read_text()
    older = re.findall(r"^## (.+)$", changes, re.MULTILINE)[1:]
    assert {"1.3.0", "1.4.0"}.issubset(older)
    for previous in older:
        slug = "testrepo_spinfx"
        row = SimpleNamespace(slug=slug, name="SpinFX", version=previous, version_latest=version)
        data = SimpleNamespace(addon=row, auto_update=False)
        coordinator = SimpleNamespace(data=SimpleNamespace(addons={slug: data}),
                                      get_changelog=AsyncMock(return_value=changes),
                                      last_update_success=True)
        entity = SupervisorAddonUpdateEntity(coordinator, ENTITY_DESCRIPTION, data)
        assert entity.state == "on", (previous, version, entity.state)
        filtered = await entity.async_release_notes()
        assert filtered and filtered.startswith(f"## {version}\n"), filtered
        assert re.findall(r"^## (.+)$", filtered, re.MULTILINE) == [version, *older[:older.index(previous)]]
        set_update(APP, entity.latest_version, entity.installed_version, state=entity.state)
        notices = await settle()
        assert list(notices) == [app_id], notices
        assert previous in notices[app_id]["message"] and version in notices[app_id]["title"]
        assert "(/config/updates)" in notices[app_id]["message"]
        row.version = version
        assert entity.state == "off"
        set_update(APP, entity.latest_version, entity.installed_version, state=entity.state)
        assert not await settle()
        print(f"Supervisor {previous} -> {version}: available, correct notes, one optional notice, cleared on install.")


async def main():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / BLUEPRINT
        dest.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / BLUEPRINT, dest)
        hass = HomeAssistant(tmp)
        try:
            await exercise(hass)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    check_versions()
    check_channels()
    asyncio.run(main())
