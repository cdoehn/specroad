"""One-shot local checks. Threads own pipes, isolated interpreters do the work."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys

from .children import ChildCleanupError, ChildContractError


def interpreter(bootstrap):
    """Use only the current installation (source tree, installed package or PYZ)."""
    root = Path(__file__).parents[2].resolve(strict=True)
    command = (sys.executable, '-I', '-S', '-B', '-c', bootstrap, str(root))
    return command, str(root if root.is_dir() else root.parent)


def partitions(workers, check):
    """Join every submitted child before returning results in submission order."""
    futures = []
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for i in range(workers):
                futures.append(pool.submit(check, i))
    except (OSError, RuntimeError):
        # Startup can fail after submitting part of the work.
        pass
    results = []
    # A launch failure in one partition cannot mask an unreaped process in another.
    for future in futures:
        try:
            results.append(future.result())
        except ChildCleanupError as error:
            raise OSError(error.reason) from error
        except (ChildContractError, OSError, RuntimeError, KeyError, TypeError, ValueError):
            continue
    return results if len(results) == workers else None
