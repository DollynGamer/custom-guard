import uuid
from pathlib import Path
from urllib.parse import urlparse
import yt_dlp

from core.paths import (
    CUSTOM_PLAYLIST_MUSICS_DIR,
    FFMPEG_BIN_DIR,
    FFMPEG_EXECUTABLE,
    FFPROBE_EXECUTABLE,
)


class YouTubeImportError(Exception):
    """raised when a YouTube import operation fails"""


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


def get_video_info(url):
    # retrieves the title and artist of a YouTube video without downloading its audio

    url = _validate_url(url)

    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
    }

    try:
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
        raise YouTubeImportError(
            f"Could not retrieve video information: {error}"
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


def download_audio(url, progress_callback=None):
    # downloads audio from an authorized YouTube source and converts it to MP3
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
            total = data.get("total_bytes") or data.get("total_bytes_estimate")

            if downloaded is not None and total:
                percentage = min(100, downloaded / total * 100)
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

    try:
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
        raise YouTubeImportError(
            f"Could not download audio: {error}"
        ) from error

    finally:
        # remove incomplete files belonging to this import
        for temporary_file in CUSTOM_PLAYLIST_MUSICS_DIR.glob(
            f"{file_id}.*"
        ):
            if temporary_file.suffix.lower() != ".mp3":
                temporary_file.unlink(missing_ok=True)