import uuid
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse
import yt_dlp

from core.paths import (
    CUSTOM_PLAYLIST_MUSICS_DIR,
    FFMPEG_BIN_DIR,
    FFMPEG_EXECUTABLE,
    FFPROBE_EXECUTABLE,
    DENO_EXECUTABLE,
)


class YouTubeImportError(Exception):
    # Raised when a YouTube import operation fails.

    def __init__(self, message, code="unknown"):
        super().__init__(message)
        self.code = code


SUPPORTED_BROWSERS = {
    "brave",
    "chrome",
    "chromium",
    "edge",
    "firefox",
    "opera",
    "vivaldi",
}


def _classify_ytdlp_error(error):
    message = str(error).lower()

    # windows DPAPI decryption errors
    if (
        "failed to decrypt with dpapi" in message
        or ("dpapi" in message and "decrypt" in message)
    ):
        return "browser_dpapi"

    # browser cookie database access errors
    if (
        "could not copy" in message
        and ("cookie database" in message or "cookies" in message)
    ):
        return "browser_cookie_access"

    # youTube authentication requirements
    if (
        "sign in to confirm you're not a bot" in message
        or "sign in to confirm" in message
    ):
        return "authentication_required"

    return "unknown"


def _add_js_runtime(options):
    # use the bundled Deno executable when available
    # otherwise, let yt-dlp search for Deno in the system PATH

    deno_config = {}

    if DENO_EXECUTABLE.is_file():
        deno_config["path"] = str(DENO_EXECUTABLE)

    options["js_runtimes"] = {
        "deno": deno_config,
    }


def _validate_url(url):
    if not isinstance(url, str) or not url.strip():
        raise ValueError("A YouTube URL is required.")

    parsed = urlparse(url.strip())
    hostname = (parsed.hostname or "").lower()

    valid_hosts = {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be",
    }

    if hostname not in valid_hosts:
        raise ValueError("Invalid YouTube URL.")

    return url.strip()


def _get_metadata(info):
    title = (
        info.get("track")
        or info.get("title")
        or ""
    )

    artist = (
        info.get("artist")
        or info.get("creator")
        or info.get("uploader")
        or ""
    )

    return {
        "title": title.strip(),
        "artist": artist.strip(),
    }


def _add_authentication(options, browser=None, browser_profile=None, cookiefile=None):
    # configure yt-dlp to use either browser cookies or a cookie file

    if browser and cookiefile:
        raise ValueError(
            "Choose either a browser or a cookie file, not both."
        )

    if cookiefile:
        return

    if browser is None:
        return

    if browser not in SUPPORTED_BROWSERS:
        raise ValueError("Unsupported browser selected.")

    options["cookiesfrombrowser"] = (
        browser,
        browser_profile,
        None,
        None,
    )


def _validate_cookie_file(cookiefile):
    cookie_path = Path(cookiefile).expanduser()

    if not cookie_path.is_file():
        raise YouTubeImportError(
            "The selected cookie file could not be found.",
            code="cookie_file_not_found",
        )

    try:
        content = cookie_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise YouTubeImportError(
            "Could not read the selected cookie file.",
            code="cookie_file_access",
        ) from error

    if not content.strip():
        raise YouTubeImportError(
            "The selected cookie file is empty.",
            code="cookie_file_invalid",
        )

    lines = content.splitlines()

    valid_header = any(
        line.strip().lower() in {
            "# netscape http cookie file",
            "# http cookie file",
        }
        for line in lines[:10]
    )

    if not valid_header:
        raise YouTubeImportError(
            "The selected file does not use the Netscape cookie format.",
            code="cookie_file_invalid",
        )

    cookie_count = 0

    for line in lines:
        line = line.strip()

        if not line:
            continue

        # HttpOnly cookies use this special prefix
        if line.startswith("#") and not line.startswith("#HttpOnly_"):
            continue

        fields = line.split("\t")

        if len(fields) != 7:
            raise YouTubeImportError(
                "The selected cookie file has an invalid structure.",
                code="cookie_file_invalid",
            )

        if fields[1].upper() not in {"TRUE", "FALSE"}:
            raise YouTubeImportError(
                "The selected cookie file has an invalid structure.",
                code="cookie_file_invalid",
            )

        if fields[3].upper() not in {"TRUE", "FALSE"}:
            raise YouTubeImportError(
                "The selected cookie file has an invalid structure.",
                code="cookie_file_invalid",
            )

        if not fields[0] or not fields[5]:
            raise YouTubeImportError(
                "The selected cookie file has an invalid structure.",
                code="cookie_file_invalid",
            )

        cookie_count += 1

    if cookie_count == 0:
        raise YouTubeImportError(
            "The selected cookie file does not contain any cookies.",
            code="cookie_file_invalid",
        )

    return cookie_path


@contextmanager
def _temporary_cookie_file(cookiefile):
    if not cookiefile:
        yield None
        return

    original_file = _validate_cookie_file(cookiefile)

    with tempfile.TemporaryDirectory(
        prefix="ucg_youtube_cookies_"
    ) as temporary_directory:

        temporary_file = Path(temporary_directory) / "cookies.txt"

        try:
            shutil.copyfile(original_file, temporary_file)

        except OSError as error:
            raise YouTubeImportError(
                "Could not prepare the cookie file.",
                code="cookie_file_access",
            ) from error

        yield temporary_file


def get_video_info(url, browser=None, browser_profile=None, cookiefile=None):
    # retrieves video information without downloading its audio

    url = _validate_url(url)

    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
    }

    _add_js_runtime(options)

    _add_authentication(
        options,
        browser,
        browser_profile,
        cookiefile,
    )

    try:
        with _temporary_cookie_file(cookiefile) as temporary_cookiefile:
            if temporary_cookiefile:
                options["cookiefile"] = str(temporary_cookiefile)

            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=False)

        if not info:
            raise YouTubeImportError(
                "Could not retrieve video information."
            )

        metadata = _get_metadata(info)

        if not metadata["title"]:
            raise YouTubeImportError(
                "Could not identify the video title."
            )

        return metadata

    except YouTubeImportError:
        raise

    except Exception as error:
        code = _classify_ytdlp_error(error)

        raise YouTubeImportError(
            str(error),
            code=code,
        ) from error


def _check_ffmpeg():
    if not FFMPEG_EXECUTABLE.is_file():
        raise YouTubeImportError(
            "FFmpeg executable was not found."
        )

    if not FFPROBE_EXECUTABLE.is_file():
        raise YouTubeImportError(
            "FFprobe executable was not found."
        )


def download_audio(url, progress_callback=None, browser=None, browser_profile=None, cookiefile=None):
    # downloads audio and converts it to MP3
    # returns the path of the imported audio file

    url = _validate_url(url)
    _check_ffmpeg()

    CUSTOM_PLAYLIST_MUSICS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    file_id = uuid.uuid4().hex

    output_template = (
        CUSTOM_PLAYLIST_MUSICS_DIR / f"{file_id}.%(ext)s"
    )

    def progress_hook(data):
        if not progress_callback:
            return

        if data.get("status") == "downloading":
            downloaded = data.get("downloaded_bytes")
            total = (
                data.get("total_bytes")
                or data.get("total_bytes_estimate")
            )

            if downloaded is not None and total:
                percentage = min(
                    100,
                    downloaded / total * 100,
                )
                progress_callback("downloading", percentage)

        elif data.get("status") == "finished":
            progress_callback("converting", 100)

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(output_template),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "ffmpeg_location": str(FFMPEG_BIN_DIR),
        "progress_hooks": [progress_hook],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    _add_js_runtime(options)

    _add_authentication(
        options,
        browser,
        browser_profile,
        cookiefile,
    )

    try:
        with _temporary_cookie_file(cookiefile) as temporary_cookiefile:
            if temporary_cookiefile:
                options["cookiefile"] = str(temporary_cookiefile)

            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])

        output_file = (
            CUSTOM_PLAYLIST_MUSICS_DIR / f"{file_id}.mp3"
        )

        if not output_file.is_file():
            raise YouTubeImportError(
                "The downloaded audio file could not be found."
            )

        return output_file

    except YouTubeImportError:
        raise

    except Exception as error:
        code = _classify_ytdlp_error(error)

        raise YouTubeImportError(
            str(error),
            code=code,
        ) from error

    finally:
        # remove incomplete files belonging to this import
        for temporary_file in CUSTOM_PLAYLIST_MUSICS_DIR.glob(
            f"{file_id}.*"
        ):
            if temporary_file.suffix.lower() != ".mp3":
                temporary_file.unlink(missing_ok=True)