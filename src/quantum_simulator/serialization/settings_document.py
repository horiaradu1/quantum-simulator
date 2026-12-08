"""Convert simulation settings to and from their JSON representation."""

from ..quantum.channels import CHANNEL_KINDS, ChannelNoise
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
        channels=_channels_from_list(settings.get("channels", [])),
    )


def settings_to_dict(settings: RunSettings) -> dict:
    """Encode all run settings for a circuit document."""
    document = {
        "seed": settings.seed,
        "p": settings.p,
        "density": settings.density,
        "basis": settings.basis,
        "idle_noise": settings.idle_noise,
    }
    if settings.channels:
        document["channels"] = [_channel_to_dict(channel) for channel in settings.channels]
    return document


def _channel_to_dict(channel: ChannelNoise) -> dict:
    entry = {"kind": channel.kind}
    entry.update(zip(CHANNEL_KINDS[channel.kind].parameters, channel.parameters))
    for key in ("wire", "gate", "step"):
        if getattr(channel, key) is not None:
            entry[key] = getattr(channel, key)
    return entry


def _channels_from_list(entries: object) -> tuple[ChannelNoise, ...]:
    if not isinstance(entries, list):
        raise ValueError('"channels" must be a list of noise channels.')
    channels = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or entry.get("kind") not in CHANNEL_KINDS:
            raise ValueError(f'channels[{index}] must be an object with a "kind" of {", ".join(CHANNEL_KINDS)}.')
        names = CHANNEL_KINDS[entry["kind"]].parameters
        missing = [name for name in names if name not in entry]
        if missing:
            raise ValueError(f'channels[{index}] is missing {", ".join(missing)}.')
        channels.append(
            ChannelNoise(entry["kind"], tuple(entry[name] for name in names), entry.get("wire"), entry.get("gate"), entry.get("step"))
        )
    return tuple(channels)
