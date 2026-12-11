import importlib
import pkgutil

from adapter_contract import HarnessAdapter


_REQUIRED_METHODS = ("discover", "resolve_path", "normalize", "render", "validate")


def _validate_adapter(module_name, adapter):
    system_id = getattr(adapter, "system_id", None)
    if not isinstance(system_id, str) or not system_id.strip():
        raise TypeError(f"Adapter in {module_name!r} must define a non-empty system_id")

    missing = [name for name in _REQUIRED_METHODS if not callable(getattr(adapter, name, None))]
    if missing:
        raise TypeError(
            f"Adapter in {module_name!r} is missing required methods: {', '.join(missing)}"
        )
    return system_id


def load_adapters() -> tuple[HarnessAdapter, ...]:
    adapters = []
    modules_by_system = {}
    modules = sorted(pkgutil.iter_modules(__path__), key=lambda module: module.name)

    for module_info in modules:
        if module_info.ispkg:
            continue
        module_name = f"{__name__}.{module_info.name}"
        try:
            module = importlib.import_module(module_name)
        except (ImportError, SyntaxError) as error:
            raise ImportError(f"Could not load adapter module {module_name!r}: {error}") from error
        if not hasattr(module, "ADAPTER"):
            raise TypeError(f"Adapter module {module_name!r} must export ADAPTER")

        adapter = module.ADAPTER
        system_id = _validate_adapter(module_name, adapter)
        if system_id in modules_by_system:
            raise ValueError(
                f"Duplicate adapter system_id {system_id!r} in "
                f"{modules_by_system[system_id]!r} and {module_name!r}"
            )
        modules_by_system[system_id] = module_name
        adapters.append(adapter)

    return tuple(adapters)
