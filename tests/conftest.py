"""Suite-wide: codemem trust records go to a throwaway state dir, never the user's.

codemem keeps one nonce per index directory under ``$XDG_STATE_HOME/codemem/trust``
(M15 §6.8 re-run 2). Tests build hundreds of indexes in tmp dirs; set the variable
once, before any test or subprocess runs, so none of them lands in ~/.local/state.
Git runs with an empty global config and no system config, so local runs match CI.
"""

from __future__ import annotations

import atexit
import os
import shutil
import tempfile


def pytest_configure(config) -> None:
    state = tempfile.mkdtemp(prefix="codemem-test-state-")
    os.environ["XDG_STATE_HOME"] = state
    atexit.register(shutil.rmtree, state, True)
    # M16: the default index lives in $XDG_CACHE_HOME/codemem; keep tests out of ~/.cache.
    cache = tempfile.mkdtemp(prefix="codemem-test-cache-")
    os.environ["XDG_CACHE_HOME"] = cache
    atexit.register(shutil.rmtree, cache, True)
    # Git sees no developer or system config, as in CI: a global core.autocrlf=input made
    # local runs fail where CI passed. os.devnull, not a shared file: a stray `git config
    # --global` fails loudly instead of leaking into later tests. A test that sets its own
    # GIT_CONFIG_GLOBAL still wins.
    os.environ["GIT_CONFIG_GLOBAL"] = os.devnull
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
