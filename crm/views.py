from datetime import datetime

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework import decorators, response, viewsets

from .models import Announcement, Customer, MessageTemplate, Order, OrderMessageLog, Product
from .serializers import (
    AnnouncementSerializer,
    CustomerSerializer,
    MessageTemplateSerializer,
    OrderMessageLogSerializer,
    OrderSerializer,
    ProductSerializer,
)


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    search_fields = ['title', 'category', 'description', 'details']
    ordering_fields = ['title', 'created_at', 'updated_at']


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all().prefetch_related('orders')
    serializer_class = CustomerSerializer
    search_fields = ['full_name', 'phone', 'email', 'city']
    ordering_fields = ['full_name', 'created_at', 'updated_at']


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().select_related('customer').prefetch_related('items')
    serializer_class = OrderSerializer
    search_fields = ['code', 'customer__full_name', 'customer__phone', 'internal_notes']
    ordering_fields = ['created_at', 'updated_at', 'payment_date', 'due_date', 'total_amount']

    @decorators.action(detail=False, methods=['get'])
    def monthly_report(self, request):
        month_param = request.query_params.get('month')
        queryset = self.get_queryset()

        if month_param:
            try:
                selected = datetime.strptime(month_param, '%Y-%m').date()
                queryset = queryset.filter(created_at__year=selected.year, created_at__month=selected.month)
            except ValueError:
                return response.Response({'detail': 'Invalid month format. Use YYYY-MM.'}, status=400)

        total_jobs = queryset.count()
        total_revenue = queryset.aggregate(total=Sum('total_amount')).get('total') or 0
        paid_revenue = queryset.filter(payment_status=Order.PaymentStatus.PAID).aggregate(total=Sum('amount_paid')).get('total') or 0
        delivered_count = queryset.filter(status=Order.OrderStatus.DELIVERED).count()
        pending_count = queryset.exclude(status=Order.OrderStatus.DELIVERED).count()

        by_status = list(
            queryset.values('status').annotate(count=Count('id')).order_by('status')
        )

        by_source = list(
            queryset.values('source').annotate(count=Count('id')).order_by('source')
        )

        monthly_breakdown = list(
            queryset.annotate(month=TruncMonth('created_at'))
            .values('month')
            .annotate(
                jobs=Count('id'),
                revenue=Sum('total_amount'),
            )
            .order_by('month')
        )

        return response.Response(
            {
                'generated_at': timezone.now(),
                'filters': {'month': month_param or 'all'},
                'summary': {
                    'total_jobs': total_jobs,
                    'total_revenue': total_revenue,
                    'paid_revenue': paid_revenue,
                    'delivered_count': delivered_count,
                    'pending_count': pending_count,
                },
                'by_status': by_status,
                'by_source': by_source,
                'monthly_breakdown': monthly_breakdown,
            }
        )


class MessageTemplateViewSet(viewsets.ModelViewSet):
    queryset = MessageTemplate.objects.all()
    serializer_class = MessageTemplateSerializer
    search_fields = ['name', 'stage', 'body']
    ordering_fields = ['stage', 'name', 'updated_at']


class OrderMessageLogViewSet(viewsets.ModelViewSet):
    queryset = OrderMessageLog.objects.all().select_related('order', 'customer', 'template')
    serializer_class = OrderMessageLogSerializer
    search_fields = ['order__code', 'customer__full_name', 'stage', 'message_body']
    ordering_fields = ['sent_at', 'created_at']


class AnnouncementViewSet(viewsets.ModelViewSet):
    queryset = Announcement.objects.all()
    serializer_class = AnnouncementSerializer
    search_fields = ['title', 'message']
    ordering_fields = ['created_at', 'starts_at', 'ends_at']

    @decorators.action(detail=False, methods=['get'])
    def active(self, request):
        now = timezone.now()
        current = self.get_queryset().filter(
            is_active=True,
        ).filter(
            Q(starts_at__isnull=True) | Q(starts_at__lte=now),
            Q(ends_at__isnull=True) | Q(ends_at__gte=now),
        ).order_by('-created_at').first()

        if not current:
            return response.Response({'detail': 'No active announcement.'}, status=404)

        return response.Response(self.get_serializer(current).data)
