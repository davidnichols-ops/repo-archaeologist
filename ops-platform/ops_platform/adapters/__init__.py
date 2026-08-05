"""Per-repo adapters for ops-platform."""

from ops_platform.adapters.base import Adapter
from ops_platform.adapters.trustcard import TrustcardAdapter
from ops_platform.adapters.repo_archaeologist import RepoArchaeologistAdapter
from ops_platform.adapters.mif_env_mapper import MifEnvMapperAdapter
from ops_platform.adapters.cvconform import CvconformAdapter
from ops_platform.adapters.elonwatch import ElonwatchAdapter

__all__ = [
    "Adapter",
    "TrustcardAdapter",
    "RepoArchaeologistAdapter",
    "MifEnvMapperAdapter",
    "CvconformAdapter",
    "ElonwatchAdapter",
]
