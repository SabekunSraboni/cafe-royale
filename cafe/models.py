from django.db import models
from django.contrib.auth.models import User


class CafeTable(models.Model):
    table_number = models.CharField(max_length=50)
    seats = models.IntegerField(default=2)
    is_occupied = models.BooleanField(default=False)

    def __str__(self):
        return f"Table {self.table_number} ({self.seats} Seats)"


class MenuItem(models.Model):
    name = models.CharField(max_length=100)
    price = models.IntegerField()
    image = models.ImageField(upload_to='menu_images/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} - ৳{self.price}"


class OfferEvent(models.Model):
    title = models.CharField(max_length=120)
    description = models.TextField()
    is_live_offer = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class CoffeeOrder(models.Model):
    STATUS_CHOICES = [
        ('Brewing', 'Brewing ☕'),
        ('Ready', 'Ready to Serve ✨'),
        ('Completed', 'Served & Completed ✓'),
    ]
    PAYMENT_CHOICES = [
        ('Cash', 'Cash at Counter'),
        ('bKash', 'bKash Payment'),
        ('Nagad', 'Nagad Payment'),
    ]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=100)
    table = models.ForeignKey(CafeTable, on_delete=models.SET_NULL, null=True, blank=True)
    coffee_type = models.CharField(max_length=50)
    milk_type = models.CharField(max_length=50, default="Regular")
    flavor = models.CharField(max_length=50, default="None")
    snacks = models.CharField(max_length=150, default="No Snacks")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='Cash')
    transaction_id = models.CharField(max_length=50, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Brewing')
    is_redeemed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer_name} - {self.coffee_type} ({self.payment_method} • {self.status})"


class CustomerReview(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    customer_name = models.CharField(max_length=100)
    rating = models.IntegerField(default=5)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer_name} ({self.rating} ★)"