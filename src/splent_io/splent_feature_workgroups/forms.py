from flask_wtf import FlaskForm


class ActionForm(FlaskForm):
    """CSRF only: the pages read their few fields from the form themselves."""
