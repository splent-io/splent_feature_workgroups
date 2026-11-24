from locust import HttpUser, TaskSet, between, task
from splent_framework.environment.host import get_host_for_locust_testing


class SplentFeatureWorkgroupsBehavior(TaskSet):
    def on_start(self):
        self.index()

    @task
    def index(self):
        # 200 when the route is public, 302 when it requires login.
        with self.client.get(
            "/workgroups", allow_redirects=False, catch_response=True
        ) as response:
            if response.status_code in (200, 302):
                response.success()
            else:
                response.failure(
                    f"SplentFeatureWorkgroups index returned {response.status_code}"
                )


class SplentFeatureWorkgroupsUser(HttpUser):
    tasks = [SplentFeatureWorkgroupsBehavior]
    wait_time = between(5, 9)
    host = get_host_for_locust_testing()
