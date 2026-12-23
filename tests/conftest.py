import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")


@pytest.fixture(scope="session")
def activsg():
    """ACTIVSg2000 (downloaded once from the pinned URL, checksum-verified)."""
    from tps.case import load_activsg2000

    return load_activsg2000()
