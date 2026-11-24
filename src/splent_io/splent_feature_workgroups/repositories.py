from splent_framework.repositories.BaseRepository import BaseRepository

from splent_io.splent_feature_workgroups.models import Workgroup, WorkgroupMember


class WorkgroupRepository(BaseRepository):
    def __init__(self):
        super().__init__(Workgroup)

    def all_by_name(self):
        return self.model.query.order_by(Workgroup.name).all()

    def by_slug(self, slug):
        return self.model.query.filter_by(slug=slug).first()

    def of_user(self, user_id):
        return (
            self.model.query.join(WorkgroupMember)
            .filter(WorkgroupMember.user_id == user_id)
            .order_by(Workgroup.name)
            .all()
        )
