import os
import subprocess
import sys
import logging
from pathlib import Path

from sd_core.os_util import get_window_version
from sd_core.util import get_running_path

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


# Define the application paths based on the platform
if sys.platform == "win32":
    import winreg
    # Set the working directory to the module directory
    running_path = get_running_path()
    app_path = os.path.join(running_path, 'sd-main.exe')
    app_name = "Sundial"
elif sys.platform == "darwin":
    app_path = "/Applications/Sundial.app"
    app_name = "Sundial"


def launch_app():
    """
    Add the application to the startup items on macOS.
    """
    if sys.platform == "darwin":
        cmd = f"osascript -e 'tell application \"System Events\" to make login item at end with properties {{path:\"{app_path}\", hidden:false}}'"
        subprocess.run(cmd, shell=True)


def delete_launch_app():
    """
    Remove the application from the startup items on macOS.
    """
    if sys.platform == "darwin":
        cmd = f"osascript -e 'tell application \"System Events\" to delete login item \"{app_name}\"'"
        subprocess.run(cmd, shell=True)


def get_login_items():
    """
    Check if the application is in the startup items on macOS.
    """
    if sys.platform == "darwin":
        cmd = "osascript -e 'tell application \"System Events\" to get the name of every login item'"
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True)
        items = result.stdout.strip().split(", ")
        return app_name in items
    return False


def _windows_startup_shortcut_path() -> str:
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(
        appdata,
        "Microsoft",
        "Windows",
        "Start Menu",
        "Programs",
        "Startup",
        "Sundial.lnk",
    )

def check_startup_status():
    """
    Check if the application is set to launch on startup.
    """
    if sys.platform == "darwin":
        return get_login_items()
    if sys.platform == "win32":
        if get_window_version() == 11 and os.path.isfile(_windows_startup_shortcut_path()):
            return True
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                key_path,
                0,
                winreg.KEY_READ,
            ) as key:
                winreg.QueryValueEx(key, app_name)
                return True
        except FileNotFoundError:
            return False
    return False


def _windows_startup_command() -> str:
    if getattr(sys, "frozen", False):
        return app_path

    repo_root = Path(__file__).resolve().parents[2]
    module_paths = [str(repo_root / name) for name in ("sd-main", "sd-core", "sd-server")]
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")
    executable = str(pythonw if pythonw.is_file() else python)
    code = (
        f"import sys; sys.path[:0] = {module_paths!r}; "
        "from sd_main.main import main; main()"
    )
    return subprocess.list2cmdline([executable, "-c", code])


def set_autostart_registry(autostart: bool = True) -> bool:
    """
    Create, update, or delete the Windows autostart registry key.
    """

    if sys.platform == "win32" and get_window_version() in (10, 11):
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                key_path,
                0,
                winreg.KEY_SET_VALUE,
            ) as key:
                if autostart:
                    winreg.SetValueEx(
                        key, app_name, 0, winreg.REG_SZ, _windows_startup_command()
                    )
                else:
                    try:
                        winreg.DeleteValue(key, app_name)
                    except FileNotFoundError:
                        pass
            return True
        except OSError:
            logger.exception("Could not update the Windows startup setting.")
            return False
    return False


# Example usage:
if __name__ == "__main__":
    if sys.platform == "win32":
        # Set the application to start at login on Windows
        success = set_autostart_registry(autostart=True)
        if success:
            print(f"{app_name} has been added to startup.")
        else:
            print(f"Failed to add {app_name} to startup.")
    elif sys.platform == "darwin":
        # Check if the app is already in startup items on macOS
        if not check_startup_status():
            launch_app()
            print(f"{app_name} has been added to startup.")
        else:
            print(f"{app_name} is already set to start at login.")
