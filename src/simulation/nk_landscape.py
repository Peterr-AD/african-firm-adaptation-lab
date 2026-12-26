"""NK performance landscape: N binary strategic decisions with K
interdependencies. Provides landscape generation and configuration
evaluation.

Canonical construction (Kauffman 1993; Levinthal 1997):

- Each decision i depends on its own state and on the states of K other
  decisions (its dependencies).
- For every one of the 2^(K+1) combinations of those K+1 bits, decision i's
  contribution is a fixed draw from Uniform(0, 1), stored in a lookup table.
- Fitness of a configuration is the mean of the N contributions, in [0, 1].

A configuration is encoded as an integer whose bit j is the state of
decision j, so the 2^N configurations are simply 0 .. 2^N - 1 and a one-bit
move is `config ^ (1 << j)`. With N = 12 the landscape is small enough to
enumerate in full: `fitness_table` holds the fitness of every configuration,
which gives the global optimum exactly and makes search a table lookup.

Every landscape is reproducible from its seed.
"""

import numpy as np

STRUCTURES = ("random", "block")


def _random_dependencies(n: int, k: int, rng: np.random.Generator) -> np.ndarray:
    """Each decision depends on K others chosen uniformly at random."""
    return np.array([rng.choice(np.delete(np.arange(n), i), size=k, replace=False)
                     for i in range(n)], dtype=int).reshape(n, k)


def _block_dependencies(n: int, k: int, n_blocks: int,
                        rng: np.random.Generator) -> np.ndarray:
    """Decisions form contiguous blocks (modules). Each decision depends first
    on members of its own block; if K exceeds the block-mates available, the
    remaining dependencies are drawn at random from outside the block."""
    if n % n_blocks:
        raise ValueError(f"N={n} is not divisible into {n_blocks} blocks")
    size = n // n_blocks
    deps = []
    for i in range(n):
        start = (i // size) * size
        mates = np.array([j for j in range(start, start + size) if j != i])
        outside = np.array([j for j in range(n) if not start <= j < start + size])
        inside = rng.choice(mates, size=min(k, len(mates)), replace=False)
        extra = rng.choice(outside, size=k - len(inside), replace=False)
        deps.append(np.concatenate([inside, extra]))
    return np.array(deps, dtype=int).reshape(n, k)


class NKLandscape:
    """An NK landscape with N decisions and K dependencies per decision.

    structure: "random" (each decision depends on K random others) or
    "block" (dependencies cluster within `n_blocks` contiguous modules).
    """

    def __init__(self, n: int, k: int, structure: str = "random",
                 n_blocks: int = 3, seed: int | None = None):
        if not 0 <= k < n:
            raise ValueError(f"K must satisfy 0 <= K < N, got N={n}, K={k}")
        if structure not in STRUCTURES:
            raise ValueError(f"structure must be one of {STRUCTURES}")
        rng = np.random.default_rng(seed)
        self.n, self.k, self.structure, self.seed = n, k, structure, seed
        if structure == "random":
            self.dependencies = _random_dependencies(n, k, rng)
        else:
            self.dependencies = _block_dependencies(n, k, n_blocks, rng)
        # contribution_tables[i, key]: decision i's contribution when its
        # local bits (own bit first, then its K dependencies) encode `key`.
        self.contribution_tables = rng.random((n, 2 ** (k + 1)))
        self.fitness_table = self._enumerate()
        self.global_max = float(self.fitness_table.max())
        self.global_optimum = int(self.fitness_table.argmax())

    def _local_keys(self, bits: np.ndarray) -> np.ndarray:
        """Lookup key of each decision for each configuration.
        bits: (..., N) array of 0/1. Returns (..., N) integer keys."""
        positions = np.column_stack([np.arange(self.n), self.dependencies])  # (N, K+1)
        weights = 1 << np.arange(self.k + 1)
        return (bits[..., positions] * weights).sum(axis=-1)

    def _enumerate(self) -> np.ndarray:
        configs = np.arange(2 ** self.n)
        bits = (configs[:, None] >> np.arange(self.n)) & 1  # (2^N, N)
        contributions = self.contribution_tables[np.arange(self.n), self._local_keys(bits)]
        return contributions.mean(axis=1)

    def contributions(self, config: int) -> np.ndarray:
        """The N per-decision contributions of one configuration."""
        bits = (config >> np.arange(self.n)) & 1
        return self.contribution_tables[np.arange(self.n), self._local_keys(bits)]

    def fitness(self, config: int) -> float:
        """Raw fitness in [0, 1]: mean of the N contributions."""
        return float(self.fitness_table[config])

    def normalized(self, config: int) -> float:
        """Fitness as a fraction of the global optimum (1.0 = best possible)."""
        return float(self.fitness_table[config]) / self.global_max

    def neighbors(self, config: int) -> np.ndarray:
        """The N configurations one bit-flip away."""
        return config ^ (1 << np.arange(self.n))

    def local_optima(self) -> np.ndarray:
        """Configurations with no strictly better one-bit neighbor."""
        configs = np.arange(2 ** self.n)
        neighbor_fitness = self.fitness_table[configs[:, None] ^ (1 << np.arange(self.n))]
        is_peak = (self.fitness_table[:, None] >= neighbor_fitness).all(axis=1)
        return configs[is_peak]


def bits_to_config(bits) -> int:
    """Integer encoding of a bit sequence, bits[j] = state of decision j."""
    return int(sum(int(b) << j for j, b in enumerate(bits)))


def config_to_bits(config: int, n: int) -> np.ndarray:
    return (config >> np.arange(n)) & 1
