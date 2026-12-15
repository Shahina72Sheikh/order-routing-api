from django.db import models


class Driver(models.Model):
    driver_id = models.CharField(max_length=50, primary_key=True)
    name = models.CharField(max_length=100)
    licence_class = models.CharField(max_length=10)
    hazmat_certified = models.BooleanField(default=False)
    depot = models.CharField(max_length=10)
    hours_driven_today = models.FloatField(default=0)
    on_duty = models.BooleanField(default=True)
    rating = models.FloatField(default=0)

    def __str__(self):
        return self.name


class Truck(models.Model):
    truck_id = models.CharField(max_length=50, primary_key=True)
    type = models.CharField(max_length=30)
    capacity_kg = models.FloatField()
    capacity_m3 = models.FloatField()
    gvw_kg = models.FloatField()
    refrigerated = models.BooleanField(default=False)
    hazmat_approved = models.BooleanField(default=False)
    depot = models.CharField(max_length=10)
    status = models.CharField(max_length=20, default="available")

    def __str__(self):
        return self.truck_id


class Order(models.Model):
    order_id = models.CharField(max_length=50, primary_key=True)
    customer = models.CharField(max_length=100)
    pickup_lat = models.FloatField()
    pickup_lon = models.FloatField()
    drop_lat = models.FloatField()
    drop_lon = models.FloatField()
    weight_kg = models.FloatField()
    volume_m3 = models.FloatField()
    temp_controlled = models.BooleanField(default=False)
    hazmat = models.BooleanField(default=False)
    priority = models.CharField(max_length=20)

    def __str__(self):
        return self.order_id


class Assignment(models.Model):
    STATUS_CHOICES = [
        ("open", "Open"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE)
    driver = models.ForeignKey(Driver, on_delete=models.PROTECT)
    truck = models.ForeignKey(Truck, on_delete=models.PROTECT)
    estimated_distance_km = models.FloatField()
    estimated_hours = models.FloatField()
    reason = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="open"
    )

    def __str__(self):
        return self.order.order_id
