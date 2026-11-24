from splent_framework.db import db


class Workgroups(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    def __repr__(self):
        return f"Workgroups<{self.id}>"
