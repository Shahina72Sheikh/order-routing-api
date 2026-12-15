
import math

from django.db import transaction

from .models import Driver, Truck, Order, Assignment


# Depot locations: latitude and longitude
DEPOTS = {
    "DEL": (28.6139, 77.2090),
    "BOM": (19.0760, 72.8777),
    "BLR": (12.9716, 77.5946),
    "HYD": (17.3850, 78.4867),
}


def haversine(lat1, lon1, lat2, lon2):
    radius = 6371

    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return radius * c


@transaction.atomic
def route_order(order_id):

    # Check whether this order was already assigned
    existing = Assignment.objects.filter(
        order_id=order_id,
        status="open"
    ).first()

    if existing:
        return {
            "success": True,
            "message": "Order already assigned",
            "assignment": existing,
        }

    try:
        order = Order.objects.get(order_id=order_id)
    except Order.DoesNotExist:
        return {
            "success": False,
            "message": "Order not found",
        }

    valid_pairs = []
    blocked_reasons = set()

    for depot, (depot_lat, depot_lon) in DEPOTS.items():

        # Distance from depot to pickup
        depot_distance = haversine(
            depot_lat, depot_lon,
            order.pickup_lat, order.pickup_lon
        )

        if depot_distance > 100:
            blocked_reasons.add(
                f"{depot}: Pickup is more than 100 km from depot"
            )
            continue

        # Total distance: depot to pickup + pickup to drop
        delivery_distance = haversine(
            order.pickup_lat, order.pickup_lon,
            order.drop_lat, order.drop_lon
        )

        total_distance = depot_distance + delivery_distance

        # Estimated driving time + handling time
        estimated_hours = total_distance / 40 + 0.5

        trucks = Truck.objects.filter(
            depot=depot,
            status="available"
        ).exclude(
            assignment__status="open"
        )

        drivers = Driver.objects.filter(
            depot=depot,
            on_duty=True
        ).exclude(
            assignment__status="open"
        )

        for truck in trucks:

            if truck.capacity_kg < order.weight_kg:
                blocked_reasons.add("Truck weight capacity insufficient")
                continue

            if truck.capacity_m3 < order.volume_m3:
                blocked_reasons.add("Truck volume capacity insufficient")
                continue

            if order.temp_controlled and not truck.refrigerated:
                blocked_reasons.add("Refrigerated truck required")
                continue

            if order.hazmat and not truck.hazmat_approved:
                blocked_reasons.add("Hazmat-approved truck required")
                continue

            for driver in drivers:

                if order.hazmat and not driver.hazmat_certified:
                    blocked_reasons.add("Hazmat-certified driver required")
                    continue

                if truck.gvw_kg > 7500 and driver.licence_class != "HMV":
                    blocked_reasons.add("HMV licence required")
                    continue

                if driver.hours_driven_today + estimated_hours > 9:
                    blocked_reasons.add("Driver daily 9-hour limit exceeded")
                    continue

                # Prefer smaller suitable trucks
                weight_waste = (
                    truck.capacity_kg - order.weight_kg
                ) / truck.capacity_kg

                volume_waste = (
                    truck.capacity_m3 - order.volume_m3
                ) / truck.capacity_m3

                truck_waste = (weight_waste + volume_waste) / 2

                # Avoid using hazmat-certified drivers unnecessarily
                hazmat_penalty = (
                    1 if driver.hazmat_certified and not order.hazmat else 0
                )

                # Express orders prefer higher-rated drivers
                rating_score = driver.rating if order.priority == "express" else driver.rating * 0.1

                score = (
                    hazmat_penalty,
                    truck_waste,
                    -rating_score
                )

                valid_pairs.append({
                    "driver": driver,
                    "truck": truck,
                    "distance": total_distance,
                    "hours": estimated_hours,
                    "score": score,
                })

    if not valid_pairs:
        return {
            "success": False,
            "message": "No valid driver and truck found",
            "reasons": sorted(blocked_reasons),
        }

    # Select the best pair
    best = min(valid_pairs, key=lambda pair: pair["score"])

    assignment, created = Assignment.objects.get_or_create(
        order=order,
        defaults={
            "driver": best["driver"],
            "truck": best["truck"],
            "estimated_distance_km": best["distance"],
            "estimated_hours": best["hours"],
            "reason": (
                "Selected based on eligibility rules, "
                "truck capacity efficiency and driver rating."
            ),
            "status": "open",
        }
    )

    if not created:
        if assignment.status != "cancelled":
            return {
                "success": True,
                "message": "Order already has an assignment",
                "assignment": assignment,
            }

        assignment.driver = best["driver"]
        assignment.truck = best["truck"]
        assignment.estimated_distance_km = best["distance"]
        assignment.estimated_hours = best["hours"]
        assignment.reason = (
            "Reassigned after cancellation using routing score."
        )
        assignment.status = "open"
        assignment.save()

    return {
        "success": True,
        "message": "Order routed successfully",
        "assignment": assignment,
    }
