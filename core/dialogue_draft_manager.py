from pathlib import Path

from core.dialogue_models import build_editor_document
from core.dialogue_serializer import serialize_document


class DialogueDraftManager:
    # keeps independent temporary editor models for each dialogue file
    # original files are never modified by this manager

    def __init__(self):
        self._drafts = {}

    def _get_key(self, document):
        return str(Path(document.path).resolve())

    def get_model(self, document):
        # return the existing draft or create a new editor model

        key = self._get_key(document)

        if key not in self._drafts:
            self._drafts[key] = build_editor_document(document)

        return self._drafts[key]

    def has_draft(self, document):
        # check whether a document already has a cached editor model

        return self._get_key(document) in self._drafts

    def has_changes(self, document):
        # compare the current draft against the original parsed data
        # if serialization fails, treat the document as modified so that
        # potentially unsaved work is never ignored

        key = self._get_key(document)
        model = self._drafts.get(key)

        if model is None:
            return False

        try:
            current_data = serialize_document(model)
            return current_data != document.data

        except (ValueError, TypeError, AttributeError):
            return True

    def restore_previous(self, document):
        # discard the current draft and rebuild it from the original data
        key = self._get_key(document)
        self._drafts[key] = build_editor_document(document)

        return self._drafts[key]

    def remove_draft(self, document):
        # remove a document cached draft
        self._drafts.pop(self._get_key(document), None)

    def get_modified_documents(self, documents):
        # return all documents that currently have unsaved changes
        return [
            document
            for document in documents
            if self.has_changes(document)
        ]

    def clear(self):
        # clear all cached drafts
        self._drafts.clear()