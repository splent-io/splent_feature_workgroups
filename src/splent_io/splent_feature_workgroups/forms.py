from flask_wtf import FlaskForm
from wtforms import SubmitField


class SplentFeatureWorkgroupsForm(FlaskForm):
    submit = SubmitField("Save splent_feature_workgroups")
