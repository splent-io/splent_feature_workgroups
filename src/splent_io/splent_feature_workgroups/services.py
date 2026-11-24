from splent_io.splent_feature_workgroups.repositories import WorkgroupsRepository
from splent_framework.services.BaseService import BaseService


class WorkgroupsService(BaseService):
    def __init__(self):
        super().__init__(WorkgroupsRepository())
