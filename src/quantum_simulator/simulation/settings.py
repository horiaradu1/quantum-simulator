"""Validate simulation options and draw replayable seeds when requested."""

import random
from dataclasses import dataclass, replace

from ..quantum.channels import ChannelNoise
from ..quantum.state import Basis, check_basis, check_probability

# A drawn seed stays short, so it is easy to type back in.
_DRAWN_SEED_LIMIT = 1_000_000


@dataclass(frozen=True)
class RunSettings:
    """Circuit noise, state representation and measurement defaults for a run.

    channels adds density-matrix channels (Pauli, depolarizing, amplitude damping, general amplitude
    damping, phase damping) with custom parameters, applied after the flips to the same wires.
    """

    seed: int | None = None
    p: float = 0
    density: bool = False
    basis: Basis = "computational"
    idle_noise: bool = False
    channels: tuple[ChannelNoise, ...] = ()

    def __post_init__(self):
        if self.seed is not None and (type(self.seed) is not int or self.seed < 0):
            raise ValueError("The seed must be a non-negative integer.")
        check_probability(self.p)
        if type(self.density) is not bool:
            raise ValueError("The density setting must be true or false.")
        check_basis(self.basis)
        if type(self.idle_noise) is not bool:
            raise ValueError("The idle noise setting must be true or false.")
        if not isinstance(self.channels, (tuple, list)) or not all(isinstance(c, ChannelNoise) for c in self.channels):
            raise ValueError("The noise channels must be a list of ChannelNoise entries.")
        object.__setattr__(self, "channels", tuple(self.channels))

    @property
    def has_channels(self) -> bool:
        """Whether any channel changes the state."""
        return any(not channel.is_identity for channel in self.channels)

    @property
    def noisy(self) -> bool:
        """Whether a run adds noise: p is above 0, or a channel changes the state."""
        return self.p > 0 or self.has_channels

    @classmethod
    def from_dict(cls, settings: object) -> "RunSettings":
        from ..serialization.settings_document import settings_from_dict

        return settings_from_dict(settings, settings_class=cls)

    def to_dict(self) -> dict:
        from ..serialization.settings_document import settings_to_dict

        return settings_to_dict(self)


def with_drawn_seed(settings: RunSettings) -> RunSettings:
    """Supply a replayable seed when the caller leaves it empty."""
    if settings.seed is not None:
        return settings
    return replace(settings, seed=random.randrange(_DRAWN_SEED_LIMIT))
