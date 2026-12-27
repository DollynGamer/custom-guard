import flet as ft
from pathlib import Path

from core.project_manager import save_recent_project
from core.app_settings_manager import load_app_settings, update_app_setting
from core.theme_manager import apply_theme_file, THEME_FILES, list_custom_themes
from core.localization_manager import load_language, translate, get_language
from core.audio_manager import AudioManager
from core.playlist_manager import PlaylistManager
from core.paths import ASSETS_DIR
from core.version_manager import APP_VERSION, GAMEBANANA_URL, get_latest_version, is_newer_version
from components.common import notify as show_notification

from views.home_view import show_home as render_home
from views.create_view import show_create as render_create
from views.import_view import show_import as render_import
from views.guard_view import show_guard as render_guard
from views.images_view import show_images as render_images
from views.settings_view import show_settings as render_settings
from views.dialogues_view import show_dialogues as render_dialogues
from views.properties_view import show_properties as render_properties
from views.project_info_view import show_project_info as render_project_info
from views.audio_view import render_audio
from views.documentation_view import show_documentation as render_documentation
from views.app_settings_view import show_app_settings as render_app_settings
from views.theme_editor_view import show_theme_editor as render_theme_editor
from views.playlist_view import render_playlist
from views.spoiler_warning_view import show_spoiler_warning
import theme


async def main(page: ft.Page):
    app_settings = load_app_settings()
    load_language(app_settings["language"])

    # load the selected theme
    selected_theme = app_settings["theme"]

    if selected_theme in THEME_FILES:
        apply_theme_file(THEME_FILES[selected_theme])
    else:
        for custom_theme in list_custom_themes():
            if custom_theme["name"] == selected_theme:
                apply_theme_file(custom_theme["path"])
                break

    page.title = translate("home.title")
    page.window.icon = str(
        ASSETS_DIR / "icon_windows.ico"
    )
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = theme.BACKGROUND
    page.padding = 24

    page.window.min_width = 900
    page.window.min_height = 600

    if app_settings["fullscreen"]:
        page.window.maximized = True
    else:
        page.window.width = 1280
        page.window.height = 720
        await page.window.center()

    current_project = None
    audio_manager = AudioManager(page)
    playlist_manager = PlaylistManager()
    playlist_cover_picker = ft.FilePicker()
    playlist_disc_picker = ft.FilePicker()
    playlist_tracks_picker = ft.FilePicker()


    # global music keyboard shortcuts
    shortcut_capture = {
        "action": None,
        "callback": None,
    }

    def start_shortcut_capture(action, callback):
        shortcut_capture["action"] = action
        shortcut_capture["callback"] = callback

    def get_keyboard_shortcut(e):
        key = str(e.key).strip()

        if not key:
            return None

        key_upper = key.upper()

        # normalize special key names
        key_aliases = {
            " ": "SPACE",
            "ESC": "ESCAPE",
            "RETURN": "ENTER",
            "ARROW LEFT": "LEFT",
            "ARROW RIGHT": "RIGHT",
            "ARROW UP": "UP",
            "ARROW DOWN": "DOWN",
            "PAGEUP": "PAGE UP",
            "PAGEDOWN": "PAGE DOWN",
        }

        key_upper = key_aliases.get(key_upper, key_upper)

        # modifier keys cannot be used alone
        modifier_keys = {
            "CTRL",
            "CONTROL",
            "SHIFT",
            "ALT",
            "META",
            "CMD",
            "COMMAND",
        }

        if key_upper in modifier_keys:
            return None

        modifiers = []

        if e.ctrl:
            modifiers.append("CTRL")

        if e.alt:
            modifiers.append("ALT")

        if e.shift:
            modifiers.append("SHIFT")

        if e.meta:
            modifiers.append("META")

        modifiers.append(key_upper)

        return "+".join(modifiers)

    async def handle_keyboard_event(e: ft.KeyboardEvent):
        pressed_key = get_keyboard_shortcut(e)

        # handle shortcut configuration first
        if shortcut_capture["action"] is not None:

            # Escape cancels shortcut capture
            if str(e.key).upper() in ("ESC", "ESCAPE"):
                callback = shortcut_capture["callback"]

                shortcut_capture["action"] = None
                shortcut_capture["callback"] = None

                if callback:
                    callback(None, "cancelled")

                return

            # ignore isolated modifier keys
            if pressed_key is None:
                return

            action = shortcut_capture["action"]
            callback = shortcut_capture["callback"]

            settings = load_app_settings()
            shortcuts = settings["music_shortcuts"]

            # prevent assigning a shortcut already used by another action
            duplicate = any(
                existing_action != action
                and existing_shortcut == pressed_key
                for existing_action, existing_shortcut in shortcuts.items()
            )

            if duplicate:
                if callback:
                    callback(None, "duplicate")

                return

            shortcuts[action] = pressed_key
            update_app_setting("music_shortcuts", shortcuts)

            shortcut_capture["action"] = None
            shortcut_capture["callback"] = None

            if callback:
                callback(pressed_key, None)

            return

        # normal playback shortcut handling
        if pressed_key is None:
            return

        settings = load_app_settings()
        shortcuts = settings["music_shortcuts"]

        if pressed_key == shortcuts["previous_track"]:
            page.run_task(audio_manager.previous_track)

        elif pressed_key == shortcuts["toggle_play"]:
            page.run_task(audio_manager.toggle_play)

        elif pressed_key == shortcuts["next_track"]:
            page.run_task(audio_manager.next_track)

    page.on_keyboard_event = handle_keyboard_event


    page.services.extend([
        playlist_cover_picker,
        playlist_disc_picker,
        playlist_tracks_picker,
    ])

    
    # application version state
    url_launcher = ft.UrlLauncher()
    page.services.append(url_launcher)

    version_state = {"latest_version": None}
    version_label_control = None
    
    def notify(message, error=False):
        show_notification(page, message, error)


    def request_editor_navigation(has_unsaved_changes, navigate):
        if not has_unsaved_changes():
            navigate()
            return

        def cancel_navigation(e):
            page.pop_dialog()

        def discard_and_navigate(e):
            page.pop_dialog()
            navigate()

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=theme.PANEL,
            title=ft.Text(
                translate("common.unsaved_changes_title")
            ),
            content=ft.Text(
                translate("common.unsaved_changes_message")
            ),
            actions=[
                ft.TextButton(
                    translate("common.cancel"),
                    on_click=cancel_navigation,
                    style=ft.ButtonStyle(
                        color=theme.TEXT,
                        bgcolor=theme.BUTTON,
                    ),
                ),
                ft.TextButton(
                    translate("common.discard_and_continue"),
                    on_click=discard_and_navigate,
                    style=ft.ButtonStyle(
                        color=theme.TEXT,
                        bgcolor=theme.DANGER,
                    ),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        page.show_dialog(dialog)


    def clear_page():
        page.clean()


    def register_version_control(control):
        nonlocal version_label_control
        version_label_control = control

    async def open_gamebanana(e):
        await url_launcher.launch_url(GAMEBANANA_URL)

    def refresh_version_label():
        if version_label_control is None:
            return

        latest = version_state["latest_version"]

        update_available = (
            latest is not None
            and is_newer_version(APP_VERSION, latest)
        )

        version_label_control.content = ft.Text(
            f"{translate("home.app_version_update_warning")} (v{latest})"
            if update_available
            else f"{translate("home.title")} v{APP_VERSION}"
        )

        version_label_control.style = ft.ButtonStyle(
            padding=ft.Padding.symmetric(
                horizontal=12,
                vertical=5,
            ),
            color=(
                theme.ACCENT
                if update_available
                else theme.MUTED
            ),
        )

        page.update()

    async def check_for_updates():
        latest = await get_latest_version()

        if latest is None:
            return

        version_state["latest_version"] = latest
        refresh_version_label()


    def show_home():
        latest = version_state["latest_version"]

        render_home(
            page=page,
            show_create=show_create,
            show_import=show_import,
            open_project=open_project,
            show_documentation=show_documentation,
            show_app_settings=show_app_settings,
            show_playlist=show_playlist,
            version=(
                latest
                if latest is not None and is_newer_version(APP_VERSION, latest)
                else APP_VERSION
            ),
            update_available=(
                latest is not None
                and is_newer_version(APP_VERSION, latest)
            ),
            on_version_click=open_gamebanana,
            on_version_control=register_version_control,
        )

    def accept_spoiler_warning():
        update_app_setting(
            "spoiler_warning_accepted",
            True,
        )

        show_documentation("general/getting_started")

    def show_create():
        render_create(
            page=page,
            show_home=show_home,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "general/create",
                on_back=show_create,
            ),
        )


    def show_import():
        render_import(
            page=page,
            show_home=show_home,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "general/import",
                on_back=show_import,
            ),
        )


    def show_images(project_path):
        render_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,

            show_documentation=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_documentation(
                        "editors/images",
                        on_back=lambda: show_images(project_path),
                    ),
                )
            ),

            show_playlist=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_playlist(
                        on_back=lambda: show_images(project_path),
                    ),
                )
            ),
        )


    def show_dialogues(project_path):
        render_dialogues(
            page=page,
            project_path=project_path,
            show_guard=lambda: open_project(project_path),
            notify=notify,

            show_documentation=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_documentation(
                        "editors/dialogues",
                        on_back=lambda: show_dialogues(project_path),
                    ),
                )
            ),

            show_playlist=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_playlist(
                        on_back=lambda: show_dialogues(project_path),
                    ),
                )
            ),
        )


    def show_properties(project_path):
        render_properties(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,

            show_documentation=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_documentation(
                        "editors/properties",
                        on_back=lambda: show_properties(project_path),
                    ),
                )
            ),

            show_playlist=lambda has_unsaved_changes: (
                request_editor_navigation(
                    has_unsaved_changes,
                    lambda: show_playlist(
                        on_back=lambda: show_properties(project_path),
                    ),
                )
            ),
        )


    def show_audio(project_path):
        render_audio(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,

            show_documentation=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_documentation(
                    "editors/audio",
                    on_back=lambda: show_audio(project_path),
                ),
            ),

            show_playlist=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_playlist(
                    on_back=lambda: show_audio(project_path),
                ),
            ),
        )

    def show_project_info(project_path):
        render_project_info(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,

            show_documentation=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_documentation(
                    "editors/project_info",
                    on_back=lambda: show_project_info(project_path),
                ),
            ),

            show_playlist=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_playlist(
                    on_back=lambda: show_project_info(project_path),
                ),
            ),
        )

    def open_theme_editor(theme_name=None):
        render_theme_editor(
            page=page,
            show_app_settings=show_app_settings,
            theme_name=theme_name,
        )


    def show_app_settings():
        render_app_settings(
            page=page,
            show_home=show_home,
            open_theme_editor=open_theme_editor,
            capture_shortcut=start_shortcut_capture,
        )

    def show_playlist(on_back=None):
        render_playlist(
            page=page,
            audio_manager=audio_manager,
            playlist_manager=playlist_manager,
            cover_picker=playlist_cover_picker,
            disc_picker=playlist_disc_picker,
            tracks_picker=playlist_tracks_picker,
            notify=notify,
            on_back=on_back or show_home,
        )
    
    def open_project(path):
        path = Path(path)
        nonlocal current_project
        current_project = path

        if not path.is_dir():
            notify(
                translate("common.the_project_folder_does_not_exist"),
                error=True,
            )
            show_home()
            return

        # register the project before opening its profile
        save_recent_project(path)

        render_guard(
            page=page,
            project_path=path,
            show_home=show_home,
            show_images=show_images,
            show_settings=show_settings,
            show_dialogues=show_dialogues,
            show_properties=show_properties,
            show_audio=show_audio,
            show_project_info=show_project_info,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "general/guard",
                on_back=lambda: open_project(path),
            ),
        )

    def show_settings(project_path):
        render_settings(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,

            show_documentation=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_documentation(
                    "editors/settings",
                    on_back=lambda: show_settings(project_path),
                ),
            ),

            show_playlist=lambda has_unsaved_changes: request_editor_navigation(
                has_unsaved_changes,
                lambda: show_playlist(
                    on_back=lambda: show_settings(project_path),
                ),
            ),
        )


    def show_documentation(initial_doc=None, on_back=None):
        page.scroll = None

        render_documentation(
            page=page,
            on_back=on_back or show_home,
            on_open_app=open_documentation_target,
            initial_doc=initial_doc,
            language=get_language(),
        )


    def open_documentation_target(destination):
        if destination == "home":
            show_home()
            return

        if destination == "create":
            show_create()
            return

        if destination == "import":
            show_import()
            return

        if destination == "audio":
            if current_project:
                show_audio(current_project)
            return

        if destination == "images":
            if current_project:
                show_images(current_project)
            return

        if destination == "dialogues":
            if current_project:
                show_dialogues(current_project)
            return

        if destination == "properties":
            if current_project:
                show_properties(current_project)
            return

        if destination == "project_info":
            if current_project:
                show_project_info(current_project)
            return

        if destination == "settings":
            if current_project:
                show_settings(current_project)
            return

    if app_settings["spoiler_warning_accepted"]:
        show_home()
    else:
        show_spoiler_warning(
            page=page,
            on_continue=accept_spoiler_warning,
        )

    # check for application updates in the background
    page.run_task(check_for_updates)

ft.run(main)