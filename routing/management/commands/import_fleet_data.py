
import csv
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from routing.models import Driver, Truck, Order


def read_bool(value):
    value = value.strip().lower()

    if value == "true":
        return True
    if value == "false":
        return False

    raise ValueError("Invalid boolean value")


class Command(BaseCommand):
    help = "Import drivers, trucks and orders from CSV files"

    def handle(self, *args, **kwargs):

        data_path = Path(settings.BASE_DIR) / "order_routing_api" / "data"

        files = {
            "drivers": data_path / "drivers.csv",
            "trucks": data_path / "trucks.csv",
            "orders": data_path / "orders.csv",
        }

        for name, path in files.items():
            if not path.exists():
                self.stdout.write(self.style.ERROR(
                    f"{name}.csv not found: {path}"
                ))
                return

        self.import_drivers(files["drivers"])
        self.import_trucks(files["trucks"])
        self.import_orders(files["orders"])

        self.stdout.write(self.style.SUCCESS(
            "CSV import completed!"
        ))

    def import_drivers(self, path):
        count = 0

        with open(path, newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    if row["licence_class"] not in ["LMV", "HMV"]:
                        raise ValueError("Invalid licence class")

                    if row["depot"] not in ["DEL", "BOM", "BLR", "HYD"]:
                        raise ValueError("Invalid depot")

                    rating = float(row["rating"])
                    hours = float(row["hours_driven_today"])

                    if not 1 <= rating <= 5 or hours < 0:
                        raise ValueError("Invalid rating or hours")

                    Driver.objects.get_or_create(
                        driver_id=row["driver_id"],
                        defaults={
                            "name": row["name"],
                            "licence_class": row["licence_class"],
                            "hazmat_certified": read_bool(row["hazmat_certified"]),
                            "depot": row["depot"],
                            "hours_driven_today": hours,
                            "on_duty": read_bool(row["on_duty"]),
                            "rating": rating,
                        }
                    )
                    count += 1

                except (ValueError, KeyError) as error:
                    self.stdout.write(
                        f"Skipped driver {row.get('driver_id')}: {error}"
                    )

        self.stdout.write(f"Drivers imported: {count}")

    def import_trucks(self, path):
        count = 0

        with open(path, newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    if row["depot"] not in ["DEL", "BOM", "BLR", "HYD"]:
                        raise ValueError("Invalid depot")

                    if row["status"] not in ["available", "maintenance"]:
                        raise ValueError("Invalid status")

                    kg = float(row["capacity_kg"])
                    volume = float(row["capacity_m3"])
                    gvw = float(row["gvw_kg"])

                    if kg <= 0 or volume <= 0 or gvw <= 0:
                        raise ValueError("Invalid capacity")

                    Truck.objects.get_or_create(
                        truck_id=row["truck_id"],
                        defaults={
                            "type": row["type"],
                            "capacity_kg": kg,
                            "capacity_m3": volume,
                            "gvw_kg": gvw,
                            "refrigerated": read_bool(row["refrigerated"]),
                            "hazmat_approved": read_bool(row["hazmat_approved"]),
                            "depot": row["depot"],
                            "status": row["status"],
                        }
                    )
                    count += 1

                except (ValueError, KeyError) as error:
                    self.stdout.write(
                        f"Skipped truck {row.get('truck_id')}: {error}"
                    )

        self.stdout.write(f"Trucks imported: {count}")

    def import_orders(self, path):
        count = 0

        with open(path, newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    if row["priority"] not in ["express", "standard"]:
                        raise ValueError("Invalid priority")

                    pickup_lat = float(row["pickup_lat"])
                    pickup_lon = float(row["pickup_lon"])
                    drop_lat = float(row["drop_lat"])
                    drop_lon = float(row["drop_lon"])
                    weight = float(row["weight_kg"])
                    volume = float(row["volume_m3"])

                    if not (-90 <= pickup_lat <= 90 and -90 <= drop_lat <= 90):
                        raise ValueError("Invalid latitude")

                    if not (-180 <= pickup_lon <= 180 and -180 <= drop_lon <= 180):
                        raise ValueError("Invalid longitude")

                    if weight <= 0 or volume <= 0:
                        raise ValueError("Invalid weight or volume")

                    Order.objects.get_or_create(
                        order_id=row["order_id"],
                        defaults={
                            "customer": row["customer"],
                            "pickup_lat": pickup_lat,
                            "pickup_lon": pickup_lon,
                            "drop_lat": drop_lat,
                            "drop_lon": drop_lon,
                            "weight_kg": weight,
                            "volume_m3": volume,
                            "temp_controlled": read_bool(row["temp_controlled"]),
                            "hazmat": read_bool(row["hazmat"]),
                            "priority": row["priority"],
                        }
                    )
                    count += 1

                except (ValueError, KeyError) as error:
                    self.stdout.write(
                        f"Skipped order {row.get('order_id')}: {error}"
                    )

        self.stdout.write(f"Orders imported: {count}")
