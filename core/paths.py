import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _get_app_root():
    # allows explicitly defining the application folder if necessary
    custom_root = os.environ.get("UCG_APP_DIR")

    if custom_root:
        return Path(custom_root).resolve()

    # resources are stored alongside the Python application files,
    # both in development and in the packaged application
    return PROJECT_ROOT


APP_ROOT = _get_app_root()


# EXTERNAL APPLICATION RESOURCES

ASSETS_DIR = Path(
    os.environ.get(
        "FLET_ASSETS_DIR",
        str(APP_ROOT / "assets"),
    )
).resolve()
DOCS_DIR = APP_ROOT / "docs"
LOCALES_DIR = APP_ROOT / "locales"
THEMES_DIR = APP_ROOT / "themes"

BUILTIN_THEMES_DIR = THEMES_DIR


# EXTERNAL TOOLS

FFMPEG_DIR = ASSETS_DIR / "tools" / "ffmpeg"
FFMPEG_BIN_DIR = FFMPEG_DIR / "bin"

FFMPEG_EXECUTABLE = FFMPEG_BIN_DIR / "ffmpeg.exe"
FFPROBE_EXECUTABLE = FFMPEG_BIN_DIR / "ffprobe.exe"


# DENO JAVASCRIPT RUNTIME

DENO_DIR = ASSETS_DIR / "tools" / "deno"
DENO_EXECUTABLE = DENO_DIR / "deno.exe"


# APPLICATION DATA

_flet_storage = os.environ.get("FLET_APP_STORAGE_DATA")

if _flet_storage:
    DATA_DIR = Path(_flet_storage).resolve()
else:
    # Fallback when running directly with Python.
    DATA_DIR = PROJECT_ROOT / "data"


APP_SETTINGS_FILE = DATA_DIR / "app_settings.json"
RECENT_PROJECTS_FILE = DATA_DIR / "recent_projects.json"
DOCUMENTATION_STATE_FILE = DATA_DIR / "documentation_state.json"


# PLAYLIST DATA

PLAYLIST_DATA_DIR = DATA_DIR / "playlists"

CUSTOM_PLAYLISTS_FILE = (
    PLAYLIST_DATA_DIR / "custom_playlists.json"
)

DEFAULT_PLAYLISTS_FILE = (
    ASSETS_DIR / "playlist" / "default_playlists.json"
)

CUSTOM_PLAYLIST_ASSETS_DIR = (
    PLAYLIST_DATA_DIR / "custom_assets"
)

CUSTOM_PLAYLIST_ALBUMS_DIR = (
    CUSTOM_PLAYLIST_ASSETS_DIR / "albums"
)

CUSTOM_PLAYLIST_DISCS_DIR = (
    CUSTOM_PLAYLIST_ASSETS_DIR / "discs"
)

CUSTOM_PLAYLIST_MUSICS_DIR = (
    CUSTOM_PLAYLIST_ASSETS_DIR / "musics"
)


# CUSTOM THEMES

CUSTOM_THEMES_DIR = DATA_DIR / "themes" / "custom"


# LEGACY PATHS
# used later to migrate data from older versions

LEGACY_DATA_DIR = PROJECT_ROOT / "data"

LEGACY_CUSTOM_THEMES_DIR = (
    PROJECT_ROOT / "themes" / "custom"
)

LEGACY_PLAYLIST_ASSETS_DIR = (
    PROJECT_ROOT / "assets" / "playlist"
)
