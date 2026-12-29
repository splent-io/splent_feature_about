from flask import (
    redirect,
    render_template,
    request,
    url_for,
)

from splent_io.splent_feature_about import about_bp
from splent_io.splent_feature_about.models import AboutSection
from splent_framework.admin import Panel
from splent_framework.decorators.decorators import role_required
from splent_framework.db import db
from splent_framework.roles import PANEL_ROLES
from splent_framework.services.service_locator import service_proxy


about_service = service_proxy("AboutService")


# =====================================================================
# PUBLIC
# =====================================================================
@about_bp.route("/about", methods=["GET"])
def index():
    sections = about_service.published_sections()
    return render_template("about/index.html", sections=sections)


# =====================================================================
# ADMIN, domain-specific management (the "plugin" screen)
# =====================================================================
panel = Panel(about_bp, AboutSection, item="section", order=("order", "id"))
admin = about_bp.group("/admin/about", role_required(*PANEL_ROLES))


@admin.get("")
def admin_index():
    return panel.index()


@admin.route("/new", methods=["GET", "POST"])
def admin_new():
    return panel.new()


@admin.route("/<int:section_id>/edit", methods=["GET", "POST"])
def admin_edit(section_id):
    return panel.edit(section_id)


@admin.post("/<int:section_id>/move")
def admin_move(section_id):
    section = db.get_or_404(AboutSection, section_id)
    direction = (request.form.get("direction") or "").strip()
    ordered = panel.items()
    # Renumber sequentially so a swap is always well-defined, then swap with
    # the neighbour in the requested direction.
    for i, s in enumerate(ordered, start=1):
        s.order = i
    idx = ordered.index(section)
    target = idx - 1 if direction == "up" else idx + 1
    if 0 <= target < len(ordered):
        other = ordered[target]
        section.order, other.order = other.order, section.order
    db.session.commit()
    return redirect(url_for("about.admin_index"))


@admin.post("/<int:section_id>/delete")
def admin_delete(section_id):
    return panel.delete(section_id)
