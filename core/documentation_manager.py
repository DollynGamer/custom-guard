import json
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = APP_ROOT / "docs"
STATE_FILE = APP_ROOT / "data" / "documentation_state.json"


class DocumentationManager:
    def __init__(self):
        self.docs_root = DOCS_ROOT
        self.state_file = STATE_FILE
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
        # returns all Markdown files found in docs/
        # the identifier for each document is its relative path
        # without the .md extension
        documents = []

        if not self.docs_root.exists():
            return documents

        for path in sorted(self.docs_root.rglob("*.md")):
            relative_path = path.relative_to(self.docs_root)
            doc_id = relative_path.with_suffix("").as_posix()

            documents.append({
                "id": doc_id,
                "title": self._title_from_path(path),
                "category": relative_path.parts[0]
                if len(relative_path.parts) > 1 else "general",
                "path": path,
            })

        return documents

    @staticmethod
    def _title_from_path(path):
        name = path.stem.replace("_", " ").replace("-", " ")
        return name.title()

    def get_document(self, doc_id):
        # loads a document by its identifier
        relative_path = Path(f"{doc_id}.md")
        path = (self.docs_root / relative_path).resolve()

        # prevents a path outside the docs folder from being loaded
        try:
            path.relative_to(self.docs_root.resolve())
        except ValueError:
            return None

        if not path.is_file():
            return None

        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            return None

        return {
            "id": doc_id,
            "title": self._title_from_path(path),
            "path": path,
            "content": content,
        }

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
        # resolves relative links between markdown documents
        # example:
        # [Audio](audio.md)
        # [Getting started](../general/getting_started.md)
        if not target or target.startswith(("http://", "https://", "app://")):
            return None

        target_path = target.split("#", 1)[0]

        if not target_path:
            return current_doc_id

        current_file = self.docs_root / f"{current_doc_id}.md"
        resolved = (current_file.parent / target_path).resolve()

        try:
            relative = resolved.relative_to(self.docs_root.resolve())
        except ValueError:
            return None

        if relative.suffix.lower() != ".md":
            return None

        doc_id = relative.with_suffix("").as_posix()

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