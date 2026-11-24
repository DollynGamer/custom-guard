import json
import shutil
import uuid
from pathlib import Path
from core.localization_manager import translate


ROOT_DIR = Path(__file__).resolve().parent.parent

PLAYLIST_ASSETS_DIR = ROOT_DIR / "assets" / "playlist"
ALBUMS_DIR = PLAYLIST_ASSETS_DIR / "albums"
DISCS_DIR = PLAYLIST_ASSETS_DIR / "discs"
MUSICS_DIR = PLAYLIST_ASSETS_DIR / "musics"

CUSTOM_MUSICS_DIR = MUSICS_DIR / "custom"

DATA_DIR = ROOT_DIR / "data" / "playlists"
CUSTOM_PLAYLISTS_FILE = DATA_DIR / "custom_playlists.json"
DEFAULT_PLAYLISTS_FILE = DATA_DIR / "default_playlists.json"


class PlaylistManager:
    def __init__(self):
        self.ensure_directories()

    def ensure_directories(self):
        directories = [
            ALBUMS_DIR,
            DISCS_DIR,
            MUSICS_DIR,
            CUSTOM_MUSICS_DIR,
            DATA_DIR,
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

        if not CUSTOM_PLAYLISTS_FILE.exists():
            self.save_custom_playlists([])

        if not DEFAULT_PLAYLISTS_FILE.exists():
            self.save_default_playlists([])

    def load_custom_playlists(self):
        try:
            with CUSTOM_PLAYLISTS_FILE.open(
                "r",
                encoding="utf-8",
            ) as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError(translate("playlist_manager.invalid_playlist_configuration"))

            playlists = data.get("playlists")

            if not isinstance(playlists, list):
                raise ValueError(translate("playlist_manager.invalid_playlist_list"))

            return playlists

        except json.JSONDecodeError as error:
            raise ValueError(
                translate("playlist_manager.the_custom_playlists_file_contains_invalid")
            ) from error

    def save_custom_playlists(self, playlists):
        if not isinstance(playlists, list):
            raise ValueError(translate("playlist_manager.playlists_must_be_a_list"))

        data = {
            "version": 1,
            "playlists": playlists,
        }

        temporary_file = CUSTOM_PLAYLISTS_FILE.with_suffix(".tmp")

        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False,
            )

        temporary_file.replace(CUSTOM_PLAYLISTS_FILE)

    def load_default_playlists(self):
        try:
            with DEFAULT_PLAYLISTS_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError(translate("playlist_manager.invalid_default_playlist_configuration"))

            playlists = data.get("playlists")

            if not isinstance(playlists, list):
                raise ValueError(translate("playlist_manager.invalid_default_playlist_list"))

            return playlists

        except json.JSONDecodeError as error:
            raise ValueError(
                translate("playlist_manager.the_default_playlists_file_contains_invalid")
            ) from error


    def save_default_playlists(self, playlists):
        if not isinstance(playlists, list):
            raise ValueError(translate("playlist_manager.playlists_must_be_a_list"))

        data = {
            "version": 1,
            "playlists": playlists,
        }

        with DEFAULT_PLAYLISTS_FILE.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

    def get_original_asset(self, category, filename):
        directories = {
            "albums": ALBUMS_DIR,
            "discs": DISCS_DIR,
            "musics": MUSICS_DIR,
        }

        if category not in directories:
            raise ValueError(translate("playlist_manager.invalid_asset_category"))

        path = (directories[category] / filename).resolve()

        if path.parent != directories[category].resolve():
            raise ValueError(translate("playlist_manager.invalid_asset_path"))

        return path

    def get_custom_music_path(self, filename):
        path = (CUSTOM_MUSICS_DIR / filename).resolve()

        if path.parent != CUSTOM_MUSICS_DIR.resolve():
            raise ValueError(translate("playlist_manager.invalid_music_path"))

        return path

    
    def import_custom_file(self, source_path, category):
        source = Path(source_path)

        if not source.is_file():
            raise FileNotFoundError(translate("playlist_manager.selected_file_does_not_exist"))

        directories = {
            "albums": ALBUMS_DIR,
            "discs": DISCS_DIR,
            "musics": CUSTOM_MUSICS_DIR,
        }

        if category not in directories:
            raise ValueError(translate("playlist_manager.invalid_asset_category"))

        destination_dir = directories[category]

        filename = f"{uuid.uuid4().hex}{source.suffix.lower()}"
        destination = destination_dir / filename

        shutil.copy2(source, destination)

        return filename

    def create_custom_playlist(self, name, album, disc, tracks):
        playlists = self.load_custom_playlists()

        playlist = {
            "id": uuid.uuid4().hex,
            "name": name.strip(),
            "album": album,
            "disc": disc,
            "tracks": tracks,
        }

        playlists.append(playlist)
        self.save_custom_playlists(playlists)

        return playlist

    def update_custom_playlist(self, playlist_id, updated_data):
        playlists = self.load_custom_playlists()

        for index, playlist in enumerate(playlists):
            if playlist.get("id") == playlist_id:
                playlists[index] = {
                    **playlist,
                    **updated_data,
                    "id": playlist_id,
                }

                self.save_custom_playlists(playlists)
                return playlists[index]

        raise ValueError(translate("playlist_manager.playlist_not_found"))

    def delete_custom_playlist(self, playlist_id):
        playlists = self.load_custom_playlists()

        updated_playlists = [
            playlist
            for playlist in playlists
            if playlist.get("id") != playlist_id
        ]

        if len(updated_playlists) == len(playlists):
            raise ValueError(translate("playlist_manager.playlist_not_found"))

        self.save_custom_playlists(updated_playlists)

    def cleanup_unused_assets(self):
        playlists = self.load_custom_playlists()

        used_albums = {
            playlist.get("album")
            for playlist in playlists
            if playlist.get("album")
        }

        used_discs = {
            playlist.get("disc")
            for playlist in playlists
            if playlist.get("disc")
        }

        used_musics = {
            track.get("file")
            for playlist in playlists
            for track in playlist.get("tracks", [])
            if track.get("file")
        }

        assets = [
            (ALBUMS_DIR, used_albums, True),
            (DISCS_DIR, used_discs, True),
            (CUSTOM_MUSICS_DIR, used_musics, False),
        ]

        for directory, used_files, uuid_only in assets:
            for asset in directory.iterdir():
                if not asset.is_file():
                    continue

                if asset.name in used_files:
                    continue

                if uuid_only:
                    if len(asset.stem) != 32:
                        continue

                    try:
                        uuid.UUID(hex=asset.stem)
                    except ValueError:
                        continue

                asset.unlink()