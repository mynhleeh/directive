import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
ADAPTERS_INIT = SCRIPTS / "adapters" / "__init__.py"
PACKAGE_NAME = "_agent_harness_sync_adapters"


def load_package(monkeypatch):
    if not ADAPTERS_INIT.is_file():
        pytest.fail("adapter discovery package is not implemented")
    monkeypatch.syspath_prepend(str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(
        PACKAGE_NAME, ADAPTERS_INIT, submodule_search_locations=[str(ADAPTERS_INIT.parent)]
    )
    package = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, PACKAGE_NAME, package)
    spec.loader.exec_module(package)
    return package


def adapter(system_id):
    return SimpleNamespace(
        system_id=system_id,
        discover=lambda root: (),
        resolve_path=lambda root, path: None,
        normalize=lambda ref, raw: None,
        render=lambda ref, artifact, existing: b"",
        validate=lambda ref, raw: None,
    )


def module_info(name):
    return SimpleNamespace(name=name, ispkg=False)


def test_discovery_is_deterministic(monkeypatch):
    package = load_package(monkeypatch)
    modules = {
        "codex": SimpleNamespace(ADAPTER=adapter("codex")),
        "agents": SimpleNamespace(ADAPTER=adapter("agents")),
    }
    imports = []
    monkeypatch.setattr(package.pkgutil, "iter_modules", lambda path: [
        module_info("codex"), module_info("agents")
    ])
    monkeypatch.setattr(package.importlib, "import_module", lambda name: (
        imports.append(name) or modules[name.rsplit(".", 1)[-1]]
    ))

    discovered = package.load_adapters()

    assert tuple(item.system_id for item in discovered) == ("agents", "codex")
    assert imports == [f"{PACKAGE_NAME}.agents", f"{PACKAGE_NAME}.codex"]


def test_duplicate_system_id_is_rejected(monkeypatch):
    package = load_package(monkeypatch)
    modules = {
        "alpha": SimpleNamespace(ADAPTER=adapter("duplicate")),
        "beta": SimpleNamespace(ADAPTER=adapter("duplicate")),
    }
    monkeypatch.setattr(package.pkgutil, "iter_modules", lambda path: [
        module_info("alpha"), module_info("beta")
    ])
    monkeypatch.setattr(package.importlib, "import_module", lambda name: (
        modules[name.rsplit(".", 1)[-1]]
    ))

    with pytest.raises(ValueError, match="Duplicate adapter system_id"):
        package.load_adapters()


def test_missing_adapter_method_is_rejected(monkeypatch):
    package = load_package(monkeypatch)
    incomplete = adapter("agents")
    del incomplete.resolve_path
    monkeypatch.setattr(package.pkgutil, "iter_modules", lambda path: [module_info("agents")])
    monkeypatch.setattr(package.importlib, "import_module", lambda name: (
        SimpleNamespace(ADAPTER=incomplete)
    ))

    with pytest.raises(TypeError, match="missing required methods.*resolve_path"):
        package.load_adapters()


def test_adapter_import_failure_is_reported(monkeypatch):
    package = load_package(monkeypatch)
    monkeypatch.setattr(package.pkgutil, "iter_modules", lambda path: [module_info("broken")])

    def fail_import(name):
        raise ImportError("adapter dependency unavailable")

    monkeypatch.setattr(package.importlib, "import_module", fail_import)

    with pytest.raises(ImportError, match="broken.*adapter dependency unavailable"):
        package.load_adapters()
