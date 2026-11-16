import flet as ft

from core.documentation_manager import DocumentationManager
from theme import ACCENT, MUTED, TEXT, PANEL, CODEBLOCK_BACKGROUND, CODEBLOCK_TEXT, BLOCKQUOTE_BORDER

class DocumentationViewer:
    def __init__(self, page, manager=None, on_open_app=None, on_document_change=None):
        self.page = page
        self.manager = manager or DocumentationManager()
        self.on_open_app = on_open_app
        self.on_document_change = on_document_change

        self.current_doc_id = None

        self.title = ft.Text(
            "Documentation",
            size=24,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
        )

        self.content = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
        )

        self.container = ft.Container(
            expand=True,
            padding=24,
            content=ft.Column(
                expand=True,
                spacing=16,
                controls=[
                    self.title,
                    ft.Divider(color=PANEL),
                    self.content,
                ],
            ),
        )

    def build(self):
        return self.container

    def open_document(self, doc_id):
        document = self.manager.get_document(doc_id)

        if not document:
            self.title.value = "Documentation not found"
            self.content.controls = [
                ft.Text(
                    f"Could not load: {doc_id}",
                    color=ft.Colors.RED_400,
                )
            ]
            self.page.update()
            return False

        self.current_doc_id = doc_id
        self.title.value = document["title"]

        markdown = ft.Markdown(
            value=document["content"],
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
            on_tap_link=self._handle_link,
            auto_follow_links=False,
            expand=True,

            code_theme=ft.MarkdownCodeTheme.ATOM_ONE_DARK,

            md_style_sheet=ft.MarkdownStyleSheet(
                # horizontal line
                horizontal_rule_decoration=ft.BoxDecoration(
                    border=ft.Border(
                        top=ft.BorderSide(
                            width=1,
                            color=ACCENT,
                        )
                    )
                ),

                # text
                p_text_style=ft.TextStyle(
                    color=TEXT,
                    height=1.7,
                ),

                # bold
                strong_text_style=ft.TextStyle(
                    color=TEXT,
                    weight=ft.FontWeight.BOLD,
                ),

                # italic
                em_text_style=ft.TextStyle(
                    color=MUTED,
                    italic=True,
                ),

                # inline code
                code_text_style=ft.TextStyle(
                    color=CODEBLOCK_TEXT,
                    bgcolor=CODEBLOCK_BACKGROUND,
                    font_family="Consolas",
                ),

                # code blocks
                codeblock_decoration=ft.BoxDecoration(
                    bgcolor=CODEBLOCK_BACKGROUND,
                    border_radius=ft.BorderRadius.all(8),
                ),

                codeblock_padding=16,

                # blockquote
                blockquote_decoration=ft.BoxDecoration(
                    bgcolor=CODEBLOCK_BACKGROUND,
                    border=ft.Border(
                        left=ft.BorderSide(
                            width=4,
                            color=BLOCKQUOTE_BORDER,
                        )
                    ),
                    border_radius=ft.BorderRadius.all(6),
                ),

                blockquote_padding=12,

                blockquote_text_style=ft.TextStyle(
                    color=CODEBLOCK_TEXT,
                    italic=True,
                ),
            ),
        )

        self.content.controls = [markdown]

        self.manager.mark_viewed(doc_id)

        if self.on_document_change:
            self.on_document_change(document)

        self.page.update()
        return True

    def _handle_link(self, e):
        target = e.data or ""

        if target.startswith("app://"):
            destination = target.removeprefix("app://")

            if self.on_open_app:
                self.on_open_app(destination)

            return

        if target.startswith(("http://", "https://", "mailto:")):
            self._open_external_link(target)
            return

        doc_id = self.manager.resolve_document_link(
            self.current_doc_id,
            target,
        )

        if doc_id:
            self.open_document(doc_id)

    def _open_external_link(self, url):
        async def open_url():
            await ft.UrlLauncher().launch_url(url)

        self.page.run_task(open_url)