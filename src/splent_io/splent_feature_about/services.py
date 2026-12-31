from splent_io.splent_feature_about.repositories import AboutRepository
from splent_framework.db import db
from splent_framework.services.BaseService import BaseService


class AboutService(BaseService):
    def __init__(self):
        super().__init__(AboutRepository())

    def published_sections(self):
        return self.repository.list_published()

    def get_by_slug(self, slug: str):
        return self.repository.get_by_slug(slug)

    def move(self, section, up: bool) -> None:
        """Swap a section with the one before or after it, if there is one."""
        ordered = self.repository.list_all()
        # Renumber sequentially so a swap is always well-defined.
        for i, s in enumerate(ordered, start=1):
            s.order = i
        idx = ordered.index(section)
        target = idx - 1 if up else idx + 1
        if 0 <= target < len(ordered):
            other = ordered[target]
            section.order, other.order = other.order, section.order
        db.session.commit()
