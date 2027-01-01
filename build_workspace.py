# SPDX-License-Identifier: MIT
"""Short-lived compiler directories, including Windows child-process locks."""
import contextlib
import shutil
import tempfile
import time
import warnings


@contextlib.contextmanager
def build_workspace():
    path = tempfile.mkdtemp(prefix="atelier-build-")
    try:
        yield path
    finally:
        # MSVC helpers / scanners can retain a handle after cl.exe exits.
        # Retry only Windows access/sharing errors on this private directory.
        for delay in (0, .1, .2, .4, .8, 1.6, 3.2):
            if delay:
                time.sleep(delay)
            try:
                shutil.rmtree(path)
                break
            except FileNotFoundError as error:
                if error.filename != path:
                    raise
                break
            except PermissionError as error:
                if getattr(error, "winerror", None) not in (5, 32, 33):
                    raise
                if delay == 3.2:
                    warnings.warn(f"Build directory still locked, leaving {path}: {error}")

