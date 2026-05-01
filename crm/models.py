from decimal import Decimal

from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Product(TimeStampedModel):
    slug = models.SlugField(max_length=220, unique=True)
    category = models.CharField(max_length=120)
    title = models.CharField(max_length=220)
    description = models.TextField(blank=True)
    details = models.TextField(blank=True)
    price = models.CharField(max_length=120, default='Price on request')
    image = models.TextField()
    images = models.JSONField(default=list, blank=True)
    enable_design_upload = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class Customer(TimeStampedModel):
    full_name = models.CharField(max_length=180)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.full_name

    @property
    def orders_count(self):
        return self.orders.count()

    @property
    def is_returning_customer(self):
        return self.orders_count > 1


class Order(TimeStampedModel):
    class Source(models.TextChoices):
        ONLINE = 'online', 'Online'
        MANUAL = 'manual', 'Manual / Job Order'

    class PaymentStatus(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PARTIAL = 'partial', 'Partially Paid'
        PAID = 'paid', 'Paid'
        REFUNDED = 'refunded', 'Refunded'

    class OrderStatus(models.TextChoices):
        NEW = 'new', 'New'
        CONFIRMED = 'confirmed', 'Confirmed'
        IN_DESIGN = 'in_design', 'In Design'
        IN_PRODUCTION = 'in_production', 'In Production'
        READY = 'ready', 'Ready'
        DISPATCHED = 'dispatched', 'Dispatched'
        DELIVERED = 'delivered', 'Delivered'
        DELAYED = 'delayed', 'Delayed'
        CANCELLED = 'cancelled', 'Cancelled'

    code = models.CharField(max_length=40, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.ONLINE)
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    status = models.CharField(max_length=30, choices=OrderStatus.choices, default=OrderStatus.NEW)
    payment_date = models.DateTimeField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    currency = models.CharField(max_length=10, default='NGN')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    balance_due = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    has_been_messaged = models.BooleanField(default=False)
    last_messaged_at = models.DateTimeField(null=True, blank=True)
    internal_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.balance_due = max(Decimal('0.00'), self.total_amount - self.amount_paid)
        if self.payment_status == self.PaymentStatus.PAID and not self.payment_date:
            self.payment_date = timezone.now()
        super().save(*args, **kwargs)


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='order_items')
    title = models.CharField(max_length=220)
    description = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    line_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ['id']

    def save(self, *args, **kwargs):
        self.line_total = self.unit_price * Decimal(self.quantity)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.order.code} - {self.title}'


class MessageTemplate(TimeStampedModel):
    class Stage(models.TextChoices):
        NEW_ORDER = 'new_order', 'New Order'
        PAYMENT_CONFIRMED = 'payment_confirmed', 'Payment Confirmed'
        DELAY_NOTICE = 'delay_notice', 'Delay Notice'
        READY_FOR_DELIVERY = 'ready_for_delivery', 'Ready for Delivery'
        OUT_FOR_DELIVERY = 'out_for_delivery', 'Out for Delivery'
        DELIVERED = 'delivered', 'Delivered'
        POST_DELIVERY = 'post_delivery', 'Post-delivery Follow-up'
        CUSTOM = 'custom', 'Custom'

    name = models.CharField(max_length=120)
    stage = models.CharField(max_length=30, choices=Stage.choices, default=Stage.CUSTOM)
    body = models.TextField(help_text='Use placeholders like {{customer_name}}, {{order_code}}, {{amount}}')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['stage', 'name']

    def __str__(self):
        return f'{self.name} ({self.stage})'


class OrderMessageLog(TimeStampedModel):
    class Channel(models.TextChoices):
        WHATSAPP = 'whatsapp', 'WhatsApp'
        SMS = 'sms', 'SMS'
        EMAIL = 'email', 'Email'
        CALL = 'call', 'Call'
        OTHER = 'other', 'Other'

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='message_logs')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='message_logs')
    template = models.ForeignKey(MessageTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name='message_logs')
    stage = models.CharField(max_length=30, blank=True)
    channel = models.CharField(max_length=20, choices=Channel.choices, default=Channel.WHATSAPP)
    message_body = models.TextField()
    sent_by = models.CharField(max_length=120, blank=True)
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-sent_at']


class Announcement(TimeStampedModel):
    title = models.CharField(max_length=180)
    message = models.TextField()
    cta_text = models.CharField(max_length=80, blank=True)
    cta_url = models.URLField(max_length=1000, blank=True)
    is_active = models.BooleanField(default=False)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
