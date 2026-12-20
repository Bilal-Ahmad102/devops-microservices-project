from locust import HttpUser, between, task


class Shopper(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(9)
    def browse(self):
        self.client.get("/")

    @task(1)
    def order(self):
        self.client.post("/order", data={"product_id": 1, "quantity": 1})
