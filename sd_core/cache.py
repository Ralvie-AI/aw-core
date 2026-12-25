import json
import logging
import subprocess
import threading

import keyring
from cachetools import TTLCache
from keyrings.alt.file import PlaintextKeyring

from sd_core.const import CACHE_KEY
from sd_core.os_util import is_macos

logger = logging.getLogger(__name__)

IS_MACOS = is_macos()
keyring.set_keyring(PlaintextKeyring())  # NOTE: unencrypted on disk

credentials_cache = TTLCache(maxsize=10, ttl=3600)
_lock = threading.RLock()


def run_keychain_command(command: list[str]) -> bool:
    """Run a macOS `security` command. Arguments are never logged (may hold secrets)."""
    try:
        subprocess.run(command, check=True, text=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as err:
        logger.error("Keychain %s failed with exit code %s.", command[1], err.returncode)
        return False


def add_password(service: str, password: dict) -> bool:
    """Add or update a stored entry."""
    logger.info("Saving password for service %s.", service)
    data = dict(password)  # do not mutate the caller's dict
    data.setdefault(service, True)
    raw = json.dumps(data)

    with _lock:
        credentials_cache.pop(service, None)
        if IS_MACOS:
            saved = run_keychain_command(
                ["security", "add-generic-password", "-s", service, "-a", service, "-w", raw, "-U"]
            )
        else:
            keyring.set_password(service, service, raw)
            saved = True
        if saved:
            credentials_cache[service] = data
        return saved


def get_password(service: str) -> str | None:
    logger.debug("Retrieving password for service %s.", service)
    if not IS_MACOS:
        return keyring.get_password(service, service)
    try:
        result = subprocess.run(
            ["security", "find-generic-password", "-s", service, "-a", service, "-w"],
            check=True, text=True, capture_output=True,
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None


def keychain_item_exists(service: str) -> bool:
    return get_password(service) is not None


def delete_password(service: str) -> str:
    with _lock:
        credentials_cache.clear()
        if not keychain_item_exists(service):
            logger.debug("No stored password found for service %s.", service)
            return "Keychain item not found"
        logger.info("Deleting password for service %s.", service)
        if IS_MACOS:
            ok = run_keychain_command(
                ["security", "delete-generic-password", "-s", service, "-a", service]
            )
            return "Success" if ok else "Failed"
        keyring.delete_password(service, service)
        return "Success"

def store_credentials(service: str, credentials: dict) -> None:
    with _lock:
        credentials_cache[service] = credentials


def get_credentials(service: str) -> dict | None:
    with _lock:
        return credentials_cache.get(service)


def clear_credentials(service: str) -> None:
    with _lock:
        credentials_cache.pop(service, None)


def clear_all_credentials() -> None:
    logger.info("Clearing all credentials from cache.")
    with _lock:
        credentials_cache.clear()


def cache_user_credentials(service: str) -> dict | None:
    """Read from the keyring every time, so another process's logout is seen."""
    with _lock:
        raw = get_password(service)
        if raw:
            try:
                creds = json.loads(raw)
                credentials_cache[service] = creds
                return creds
            except json.JSONDecodeError:
                logger.error("Stored credentials are not valid JSON.")
        credentials_cache.pop(service, None)
        return None


def credentials() -> dict | None:
    return cache_user_credentials(CACHE_KEY)