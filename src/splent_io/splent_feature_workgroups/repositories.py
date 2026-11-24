from splent_io.splent_feature_workgroups.models import Workgroups
from splent_framework.repositories.BaseRepository import BaseRepository


class WorkgroupsRepository(BaseRepository):
    def __init__(self):
        super().__init__(Workgroups)
