"""Validate simulation options and draw replayable seeds when requested."""

import random
from dataclasses import dataclass, replace

from ..quantum.state import Basis, check_basis, check_probability

# A drawn seed stays short, so it is easy to type back in.
_DRAWN_SEED_LIMIT = 1_000_000


@dataclass(frozen=True)
class RunSettings:
    """Options for circuit execution and measurement. The defaults give an ideal state-vector run.

    With p above 0, after each placed gate its participating qubits get a bit flip and then a phase flip, each
    with probability p. With idle_noise on, idle qubits get them too. A state-vector run
    draws one random outcome of that noise, and a density-matrix run gives the exact average.
    Measuring the result uses basis.
    """

    seed: int | None = None
    p: float = 0
    density: bool = False
    basis: Basis = "computational"
    idle_noise: bool = False

    def __post_init__(self):
        if self.seed is not None and (type(self.seed) is not int or self.seed < 0):
            raise ValueError("The seed must be a non-negative integer.")
        check_probability(self.p)
        if type(self.density) is not bool:
            raise ValueError("The density setting must be true or false.")
        check_basis(self.basis)
        if type(self.idle_noise) is not bool:
            raise ValueError("The idle noise setting must be true or false.")

    @classmethod
    def from_dict(cls, settings: object) -> "RunSettings":
        """Read optional run settings from a document."""
        from ..serialization.settings_document import settings_from_dict

        return settings_from_dict(settings, settings_class=cls)

    def to_dict(self) -> dict:
        """Write these run settings as a dictionary."""
        from ..serialization.settings_document import settings_to_dict

        return settings_to_dict(self)


def with_drawn_seed(settings: RunSettings) -> RunSettings:
    """Return settings with a seed, drawing one if none is set, so the run they start can be replayed."""
    if settings.seed is not None:
        return settings
    return replace(settings, seed=random.randrange(_DRAWN_SEED_LIMIT))
