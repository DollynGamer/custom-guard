import os
import winreg
from pathlib import Path


# browsers supported by yt-dlp cookiesfrombrowser option
BROWSERS = {
    "brave": {
        "name": "Brave",
        "executables": [
            "BraveSoftware/Brave-Browser/Application/brave.exe",
        ],
    },
    "chrome": {
        "name": "Google Chrome",
        "executables": [
            "Google/Chrome/Application/chrome.exe",
        ],
    },
    "chromium": {
        "name": "Chromium",
        "executables": [
            "Chromium/Application/chrome.exe",
        ],
    },
    "edge": {
        "name": "Microsoft Edge",
        "executables": [
            "Microsoft/Edge/Application/msedge.exe",
        ],
    },
    "firefox": {
        "name": "Mozilla Firefox",
        "executables": [
            "Mozilla Firefox/firefox.exe",
        ],
    },
    "opera": {
        "name": "Opera",
        "executables": [
            "Programs/Opera/opera.exe",
        ],
    },
    "vivaldi": {
        "name": "Vivaldi",
        "executables": [
            "Vivaldi/Application/vivaldi.exe",
        ],
    },
}


# windows registry locations containing installed applications
UNINSTALL_KEYS = [
    (
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Uninstall",
    ),
    (
        winreg.HKEY_LOCAL_MACHINE,
        r"Software\Microsoft\Windows\CurrentVersion\Uninstall",
    ),
    (
        winreg.HKEY_LOCAL_MACHINE,
        r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ),
]


def _get_registry_installations():
    # find browser installation directories through the Windows registry

    installations = {}

    for root, key_path in UNINSTALL_KEYS:
        try:
            with winreg.OpenKey(root, key_path) as uninstall_key:
                subkey_count = winreg.QueryInfoKey(uninstall_key)[0]

                for index in range(subkey_count):
                    try:
                        subkey_name = winreg.EnumKey(
                            uninstall_key,
                            index,
                        )

                        with winreg.OpenKey(
                            uninstall_key,
                            subkey_name,
                        ) as app_key:

                            display_name = winreg.QueryValueEx(
                                app_key,
                                "DisplayName",
                            )[0]

                            install_location = ""

                            try:
                                install_location = winreg.QueryValueEx(
                                    app_key,
                                    "InstallLocation",
                                )[0]
                            except OSError:
                                pass

                            if not install_location:
                                continue

                            display_name = display_name.lower()

                            for browser_id, browser in BROWSERS.items():
                                if browser["name"].lower() in display_name:
                                    installations.setdefault(
                                        browser_id,
                                        [],
                                    ).append(
                                        Path(install_location)
                                    )

                    except OSError:
                        continue

        except OSError:
            continue

    return installations


def _get_known_locations():
    # return common windows installation directories

    locations = []

    environment_paths = [
        os.environ.get("LOCALAPPDATA"),
        os.environ.get("APPDATA"),
        os.environ.get("PROGRAMFILES"),
        os.environ.get("PROGRAMFILES(X86)"),
    ]

    for environment_path in environment_paths:
        if environment_path:
            locations.append(Path(environment_path))

    return locations


def _find_browser_executable(browser_id, registry_installations):
    # find the executable of an installed browser

    browser = BROWSERS[browser_id]

    candidates = []

    # search locations obtained from the registry
    for installation in registry_installations.get(browser_id, []):
        for executable in browser["executables"]:
            candidates.append(installation / Path(executable).name)

    # search common installation directories
    for base_path in _get_known_locations():
        for executable in browser["executables"]:
            candidates.append(base_path / executable)

    # return the first existing executable
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    return None


def get_installed_browsers():
    # detect installed browsers supported by yt-dlp

    # returns:
    #     list[dict]: browser information containing:
    #         - id: yt-dlp browser identifier
    #         - name: display name
    #         - executable: executable path

    registry_installations = _get_registry_installations()
    installed_browsers = []

    for browser_id, browser in BROWSERS.items():
        executable = _find_browser_executable(
            browser_id,
            registry_installations,
        )

        if executable is None:
            continue

        profile = None

        # opera gx uses a different profile directory from regular opera
        if browser_id == "opera":
            appdata = os.environ.get("APPDATA")

            if appdata:
                opera_gx_profile = (
                    Path(appdata)
                    / "Opera Software"
                    / "Opera GX Stable"
                )

                if opera_gx_profile.is_dir():
                    try:
                        executable_parts = [
                            part.lower()
                            for part in executable.parts
                        ]

                        if "opera gx" in " ".join(executable_parts):
                            profile = opera_gx_profile.resolve()

                    except (OSError, ValueError):
                        pass

        installed_browsers.append({
            "id": browser_id,
            "name": browser["name"],
            "executable": executable,
            "profile": str(profile) if profile else None,
        })

    return installed_browsers