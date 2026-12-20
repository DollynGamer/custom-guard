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

    page.services.extend([
        playlist_cover_picker,
        playlist_disc_picker,
        playlist_tracks_picker,
    ])

    audio_screen_state = {
    "restricted": False,
    "should_resume": False,
}
    
    # application version state
    url_launcher = ft.UrlLauncher()
    page.services.append(url_launcher)

    version_state = {"latest_version": None}
    version_label_control = None

    async def change_audio_screen_state(restricted):
        if restricted:
            if audio_screen_state["restricted"]:
                return

            audio_screen_state["restricted"] = True
            audio_screen_state["should_resume"] = audio_manager.is_playing

            if audio_screen_state["should_resume"]:
                completed = await audio_manager.fade_volume(0.0)

                if (
                    completed
                    and audio_screen_state["restricted"]
                    and audio_screen_state["should_resume"]
                ):
                    await audio_manager.pause()

        else:
            if not audio_screen_state["restricted"]:
                return

            audio_screen_state["restricted"] = False

            should_resume = audio_screen_state["should_resume"]
            audio_screen_state["should_resume"] = False

            if should_resume:
                if not audio_manager.is_playing:
                    audio_manager.video.volume = 0.0
                    audio_manager.video.update()
                    await audio_manager.play()

                await audio_manager.fade_volume(audio_manager.volume)


    def set_audio_screen_state(restricted):
        page.run_task(change_audio_screen_state, restricted)
    
    def notify(message, error=False):
        show_notification(page, message, error)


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
        set_audio_screen_state(False)

        latest = version_state["latest_version"]

        render_home(
            page=page,
            show_create=show_create,
            show_import=show_import,
            open_project=open_project,
            show_documentation=show_documentation,
            show_app_settings=show_app_settings,
            show_playlist=show_playlist,
            version=latest or APP_VERSION,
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
        set_audio_screen_state(False)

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
        set_audio_screen_state(False)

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
        set_audio_screen_state(False)

        render_images(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/images",
                on_back=lambda: show_images(project_path),
            ),
        )


    def show_dialogues(project_path):
        set_audio_screen_state(False)

        render_dialogues(
            page=page,
            project_path=project_path,
            show_guard=lambda: open_project(project_path),
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/dialogues",
                on_back=lambda: show_dialogues(project_path),
            ),
        )


    def show_properties(project_path):
        set_audio_screen_state(True)

        render_properties(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/properties",
                on_back=lambda: show_properties(project_path),
            ),
        )


    def show_audio(project_path):
        set_audio_screen_state(True)

        render_audio(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/audio",
                on_back=lambda: show_audio(project_path),
            ),
        )

    def show_project_info(project_path):
        set_audio_screen_state(False)

        render_project_info(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/project_info",
                on_back=lambda: show_project_info(project_path),
            ),
        )

    def open_theme_editor(theme_name=None):
        set_audio_screen_state(False)

        render_theme_editor(
            page=page,
            show_app_settings=show_app_settings,
            theme_name=theme_name,
        )


    def show_app_settings():
        set_audio_screen_state(False)

        render_app_settings(
            page=page,
            show_home=show_home,
            open_theme_editor=open_theme_editor,
        )

    def show_playlist():
        set_audio_screen_state(False)

        render_playlist(
            page=page,
            audio_manager=audio_manager,
            playlist_manager=playlist_manager,
            cover_picker=playlist_cover_picker,
            disc_picker=playlist_disc_picker,
            tracks_picker=playlist_tracks_picker,
            notify=notify,
            on_back=show_home,
        )
    
    def open_project(path):
        set_audio_screen_state(False)
        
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
        set_audio_screen_state(False)

        render_settings(
            page=page,
            project_path=project_path,
            open_project=open_project,
            notify=notify,
            show_documentation=lambda: show_documentation(
                "editors/settings",
                on_back=lambda: show_settings(project_path),
            ),
        )


    def show_documentation(initial_doc=None, on_back=None):
        set_audio_screen_state(False)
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