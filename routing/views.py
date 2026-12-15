
from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import Driver, Truck, Order, Assignment
from .serializers import (
    DriverSerializer,
    TruckSerializer,
    OrderSerializer,
    AssignmentSerializer,
)
from .services import route_order


@api_view(["GET"])
def health(request):
    return Response({
        "status": "healthy",
        "message": "Order Routing API is running"
    })


@api_view(["GET"])
def drivers_list(request):
    drivers = Driver.objects.all()

    if request.query_params.get("available_only") == "true":
        drivers = drivers.filter(on_duty=True).exclude(
            assignment__status="open"
        )

    return Response(DriverSerializer(drivers, many=True).data)


@api_view(["GET"])
def trucks_list(request):
    trucks = Truck.objects.all()

    if request.query_params.get("available_only") == "true":
        trucks = trucks.filter(status="available").exclude(
            assignment__status="open"
        )

    return Response(TruckSerializer(trucks, many=True).data)


@api_view(["POST"])
def route_single_order(request):
    serializer = OrderSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    order_id = serializer.validated_data.get("order_id")

    order, created = Order.objects.get_or_create(
        order_id=order_id,
        defaults=serializer.validated_data
    )

    if not created:
        return Response(
            {"error": "Order ID already exists."},
            status=status.HTTP_409_CONFLICT
        )

    result = route_order(order.order_id)

    if not result["success"]:
        return Response(result, status=status.HTTP_200_OK)

    return Response(
        AssignmentSerializer(result["assignment"]).data,
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
def route_batch(request):
    if not isinstance(request.data, list):
        return Response(
            {"error": "Send a list of orders."},
            status=status.HTTP_400_BAD_REQUEST
        )

    results = []

    for order_data in request.data:
        serializer = OrderSerializer(data=order_data)

        if not serializer.is_valid():
            results.append({
                "order_id": order_data.get("order_id"),
                "success": False,
                "errors": serializer.errors
            })
            continue

        order_id = serializer.validated_data["order_id"]

        order, created = Order.objects.get_or_create(
            order_id=order_id,
            defaults=serializer.validated_data
        )

        if not created:
            results.append({
                "order_id": order_id,
                "success": False,
                "message": "Order ID already exists."
            })
            continue

        result = route_order(order_id)

        if result["success"]:
            results.append({
                "order_id": order_id,
                "success": True,
                "assignment": AssignmentSerializer(
                    result["assignment"]
                ).data
            })
        else:
            results.append({
                "order_id": order_id,
                "success": False,
                "reasons": result.get("reasons", [])
            })

    return Response(results)


@api_view(["GET"])
def assignments_list(request):
    assignments = Assignment.objects.all()
    return Response(
        AssignmentSerializer(assignments, many=True).data
    )


@api_view(["GET"])
def assignment_detail(request, order_id):
    assignment = get_object_or_404(
        Assignment,
        order_id=order_id
    )
    return Response(AssignmentSerializer(assignment).data)


@api_view(["DELETE"])
@transaction.atomic
def cancel_assignment(request, order_id):
    assignment = get_object_or_404(
        Assignment.objects.select_for_update(),
        order_id=order_id
    )

    if assignment.status != "open":
        return Response(
            {"error": "Only open assignments can be cancelled."},
            status=status.HTTP_400_BAD_REQUEST
        )

    assignment.status = "cancelled"
    assignment.save()

    return Response({
        "message": "Assignment cancelled. Driver and truck are free."
    })


@api_view(["POST"])
@transaction.atomic
def complete_assignment(request, order_id):
    assignment = get_object_or_404(
        Assignment.objects.select_for_update(),
        order_id=order_id
    )

    if assignment.status != "open":
        return Response(
            {"error": "Assignment is not open."},
            status=status.HTTP_400_BAD_REQUEST
        )

    driver = Driver.objects.select_for_update().get(
        pk=assignment.driver_id
    )

    driver.hours_driven_today += assignment.estimated_hours
    driver.save()

    assignment.status = "completed"
    assignment.save()

    return Response({
        "message": "Order completed successfully.",
        "driver_hours_today": driver.hours_driven_today
    })
