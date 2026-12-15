
from rest_framework.test import APITestCase
from rest_framework import status

from .models import Driver, Truck, Assignment


class RoutingAPITests(APITestCase):

    def setUp(self):
        self.driver = Driver.objects.create(
            driver_id="DTEST",
            name="Test Driver",
            licence_class="HMV",
            hazmat_certified=False,
            depot="BOM",
            hours_driven_today=1.0,
            on_duty=True,
            rating=4.5
        )

        self.truck = Truck.objects.create(
            truck_id="TTEST",
            type="mini",
            capacity_kg=750,
            capacity_m3=4,
            gvw_kg=1800,
            refrigerated=False,
            hazmat_approved=False,
            depot="BOM",
            status="available"
        )

        self.order_data = {
            "order_id": "OTEST",
            "customer": "Test Customer",
            "pickup_lat": 19.0760,
            "pickup_lon": 72.8777,
            "drop_lat": 19.1000,
            "drop_lon": 72.9000,
            "weight_kg": 300,
            "volume_m3": 2,
            "temp_controlled": False,
            "hazmat": False,
            "priority": "express"
        }

    def test_health_api(self):
        response = self.client.get("/health")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_drivers_api(self):
        response = self.client.get("/drivers")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_trucks_api(self):
        response = self.client.get("/trucks")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_route_single_order(self):
        response = self.client.post(
            "/orders/route",
            self.order_data,
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(Assignment.objects.count(), 1)

    def test_cancel_assignment(self):
        self.client.post(
            "/orders/route",
            self.order_data,
            format="json"
        )

        response = self.client.delete(
            "/assignments/OTEST/cancel"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_complete_assignment(self):
        self.client.post(
            "/orders/route",
            self.order_data,
            format="json"
        )

        response = self.client.post(
            "/assignments/OTEST/complete"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.driver = Driver.objects.get(driver_id="DTEST")

        self.assertGreater(
            self.driver.hours_driven_today,
            1.0
        )
