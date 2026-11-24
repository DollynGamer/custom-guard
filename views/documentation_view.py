import flet as ft

from core.documentation_manager import DocumentationManager
from core.localization_manager import translate
from components.documentation_viewer import DocumentationViewer
import theme


CATEGORY_NAMES = {
    "general": "General",
    "editors": "Editors",
}


def show_documentation(page, on_back=None, on_open_app=None, initial_doc=None, language="en"):
    page.clean()

    manager = DocumentationManager(language)

    viewer = DocumentationViewer(
        page=page,
        manager=manager,
        on_open_app=on_open_app,
    )

    documents = manager.get_documents()

    search_field = ft.TextField(
        hint_text=translate("documentation.search_documentation"),
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
        border_radius=8,
        border_color=theme.ACCENT,
        on_change=lambda e: update_document_list(e.control.value),
    )

    document_list = ft.Column(
        spacing=4,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    def open_document(doc_id):
        viewer.open_document(doc_id)

    def create_document_item(document):
        return ft.Container(
            content=ft.Text(
                document["title"],
                size=14,
                color=theme.TEXT,
            ),
            padding=ft.Padding.symmetric(
                horizontal=12,
                vertical=10,
            ),
            border_radius=8,
            ink=True,
            on_click=lambda e, doc_id=document["id"]: open_document(doc_id),
        )

    def update_document_list(search=""):
        document_list.controls.clear()

        search = (search or "").strip().lower()

        filtered_documents = [
            document
            for document in documents
            if search in document["title"].lower()
            or search in document["id"].lower()
        ]

        grouped = {}

        for document in filtered_documents:
            category = document["category"]
            grouped.setdefault(category, []).append(document)

        for category, category_documents in grouped.items():
            category_title = CATEGORY_NAMES.get(
                category,
                category.replace("_", " ").title(),
            )

            document_list.controls.append(
                ft.Container(
                    content=ft.Text(
                        category_title,
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=theme.ACCENT,
                    ),
                    padding=ft.Padding.only(
                        left=12,
                        top=16,
                        bottom=6,
                    ),
                )
            )

            for document in category_documents:
                document_list.controls.append(
                    create_document_item(document)
                )

        if not filtered_documents:
            document_list.controls.append(
                ft.Container(
                    padding=12,
                    content=ft.Text(
                        translate("documentation.no_documentation_found"),
                        color=theme.MUTED,
                        size=13,
                    ),
                )
            )

        page.update()

    back_button = ft.IconButton(
        icon=ft.Icons.ARROW_BACK,
        tooltip=translate("common.back"),
        on_click=lambda e: on_back() if on_back else None,
    )

    header = ft.Row(
        controls=[
            back_button,
            ft.Text(
                translate("common.documentation"),
                size=26,
                weight=ft.FontWeight.BOLD,
                color=theme.TEXT,
            ),
        ],
        spacing=12,
    )

    sidebar = ft.Container(
        width=260,
        padding=16,
        bgcolor=theme.DISABLED_BUTTON,
        border_radius=10,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                search_field,
                document_list,
            ],
        ),
    )

    main_content = ft.Container(
        expand=True,
        padding=20,
        bgcolor=theme.DISABLED_BUTTON,
        border_radius=10,
        content=viewer.build(),
    )

    page.add(
        ft.Container(
            expand=True,
            padding=24,
            content=ft.Column(
                expand=True,
                spacing=20,
                controls=[
                    header,
                    ft.Row(
                        expand=True,
                        spacing=16,
                        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                        controls=[
                            sidebar,
                            main_content,
                        ],
                    ),
                ],
            ),
        )
    )

    update_document_list()

    if initial_doc:
        if manager.get_document(initial_doc):
            viewer.open_document(initial_doc)
        else:
            viewer.title.value = translate("common.documentation")
            viewer.content.controls = [
                ft.Text(
                    translate("documentation.documentation_for_this_section_is_not"),
                    color=theme.MUTED,
                    size=14,
                )
            ]
            page.update()

    elif documents:
        viewer.open_document(documents[0]["id"])