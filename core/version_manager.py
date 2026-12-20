import re
import httpx

# application version
APP_VERSION = "1.0.0"

# GameBanana
GAMEBANANA_ID = 25362
GAMEBANANA_URL = "https://gamebanana.com/tools/25362"
GAMEBANANA_API_URL = (
    f"https://gamebanana.com/apiv11/Tool/{GAMEBANANA_ID}/ProfilePage"
)


def parse_version(version):
    # convert a version string into a comparable tuple

    if not isinstance(version, str):
        return None

    match = re.fullmatch(
        r"\s*v?(\d+)\.(\d+)\.(\d+)\s*",
        version,
    )

    if not match:
        return None

    return tuple(int(part) for part in match.groups())


def is_newer_version(current, latest):
    # check whether the published version is newer

    current_version = parse_version(current)
    latest_version = parse_version(latest)

    if current_version is None or latest_version is None:
        return False

    return latest_version > current_version


async def get_latest_version():
    # fetch the latest active file version from GameBanana

    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            follow_redirects=True,
            headers={
                "User-Agent": "UltraCustomGuard/1.0",
            },
        ) as client:

            response = await client.get(GAMEBANANA_API_URL)
            response.raise_for_status()

            data = response.json()

        if not isinstance(data, dict):
            return None

        files = data.get("_aFiles", [])

        if not isinstance(files, list):
            return None

        # newest uploaded files first
        files = sorted(
            files,
            key=lambda file: file.get("_tsDateAdded", 0)
            if isinstance(file, dict) else 0,
            reverse=True,
        )

        for file in files:
            if not isinstance(file, dict):
                continue

            # Ignore archived files
            if file.get("_bIsArchived", False):
                continue

            version = file.get("_sVersion")

            if parse_version(version) is not None:
                return version.strip()

        return None

    except (
        httpx.HTTPError,
        ValueError,
        TypeError,
        KeyError,
    ):
        return None