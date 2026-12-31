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
    section = about_service.get_or_404(section_id)
    direction = (request.form.get("direction") or "").strip()
    about_service.move(section, up=direction == "up")
    return redirect(url_for("about.admin_index"))


@admin.post("/<int:section_id>/delete")
def admin_delete(section_id):
    return panel.delete(section_id)
