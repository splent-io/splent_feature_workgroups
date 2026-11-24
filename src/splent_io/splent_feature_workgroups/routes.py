from flask import render_template
from splent_io.splent_feature_workgroups import workgroups_bp


@workgroups_bp.route("/workgroups", methods=["GET"])
def index():
    return render_template("workgroups/index.html")
