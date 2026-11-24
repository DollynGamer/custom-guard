import json
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = APP_ROOT / "docs"
STATE_FILE = APP_ROOT / "data" / "documentation_state.json"


class DocumentationManager:
    def __init__(self, language="en"):
        self.docs_root = DOCS_ROOT
        self.state_file = STATE_FILE
        self.language = language
        self.state = self._load_state()

    def _load_state(self):
        if not self.state_file.exists():
            return {"viewed": {}}

        try:
            with self.state_file.open("r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                return {"viewed": {}}

            data.setdefault("viewed", {})
            return data

        except (OSError, json.JSONDecodeError):
            return {"viewed": {}}

    def _save_state(self):
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        with self.state_file.open("w", encoding="utf-8") as file:
            json.dump(
                self.state,
                file,
                indent=4,
                ensure_ascii=False
            )

    def get_documents(self):
        documents = []

        if not self.docs_root.exists():
            return documents

        suffix = f".{self.language}.md"

        for path in sorted(self.docs_root.rglob(f"*{suffix}")):
            relative_path = path.relative_to(self.docs_root)

            doc_id = relative_path.name.removesuffix(suffix)

            if len(relative_path.parts) > 1:
                doc_id = (
                    Path(*relative_path.parts[:-1], doc_id)
                    .as_posix()
                )

            documents.append({
                "id": doc_id,
                "title": self._title_from_path(Path(doc_id)),
                "category": relative_path.parts[0]
                if len(relative_path.parts) > 1 else "general",
                "path": path,
            })

        return documents

    def get_document(self, doc_id):
        path = self._get_document_path(doc_id)

        if path is None or not path.is_file():
            return None

        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            return None

        return {
            "id": doc_id,
            "title": self._title_from_path(Path(doc_id)),
            "path": path,
            "content": content,
        }

    @staticmethod
    def _title_from_path(path):
        name = path.stem.replace("_", " ").replace("-", " ")
        return name.title()

    def has_viewed(self, doc_id):
        return bool(self.state.get("viewed", {}).get(doc_id, False))

    def mark_viewed(self, doc_id):
        self.state.setdefault("viewed", {})[doc_id] = True
        self._save_state()

    def get_unviewed_documents(self):
        return [
            document
            for document in self.get_documents()
            if not self.has_viewed(document["id"])
        ]

    def resolve_document_link(self, current_doc_id, target):
        if not target or target.startswith(
            ("http://", "https://", "app://")
        ):
            return None

        target_path = target.split("#", 1)[0]

        if not target_path:
            return current_doc_id

        current_file = self._get_document_path(current_doc_id)

        if current_file is None:
            return None

        resolved = (
            current_file.parent / target_path
        ).resolve()

        try:
            relative = resolved.relative_to(
                self.docs_root.resolve()
            )
        except ValueError:
            return None

        if relative.suffix.lower() != ".md":
            return None

        doc_id = relative.with_suffix("").as_posix()

        # Remove the language suffix from the link target
        suffix = f".{self.language}"

        if doc_id.endswith(suffix):
            doc_id = doc_id[:-len(suffix)]

        if self.get_document(doc_id):
            return doc_id

        return None

    def resolve_asset(self, current_doc_id, asset_path):
        # returns the absolute path to a local image in the documentation
        current_file = self.docs_root / f"{current_doc_id}.md"
        resolved = (current_file.parent / asset_path).resolve()

        try:
            resolved.relative_to(self.docs_root.resolve())
        except ValueError:
            return None

        if resolved.is_file():
            return resolved

        return None

    def _get_document_path(self, doc_id):
        relative_path = Path(f"{doc_id}.{self.language}.md")
        path = (self.docs_root / relative_path).resolve()

        try:
            path.relative_to(self.docs_root.resolve())
        except ValueError:
            return None

        return path