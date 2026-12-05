"""Convert simulation settings to and from their JSON representation."""

from ..simulation.settings import RunSettings


def settings_from_dict(settings: object, *, settings_class: type[RunSettings] = RunSettings) -> RunSettings:
    """Read optional settings. Missing settings give an ideal state-vector run."""
    if settings is None:
        return settings_class()
    if not isinstance(settings, dict):
        raise ValueError('"settings" must be an object.')
    return settings_class(
        seed=settings.get("seed"),
        p=settings.get("p", 0),
        density=settings.get("density", False),
        basis=settings.get("basis", "computational"),
        idle_noise=settings.get("idle_noise", settings_class.idle_noise),
    )


def settings_to_dict(settings: RunSettings) -> dict:
    """Encode all run settings for a circuit document."""
    return {
        "seed": settings.seed,
        "p": settings.p,
        "density": settings.density,
        "basis": settings.basis,
        "idle_noise": settings.idle_noise,
    }
