from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

class Product(models.Model):
    # Basic info
    name = models.CharField(max_length=255)
    description = models.TextField()
    sku = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)

    # Options
    SIZE_CHOICES = [
        ('S', 'Small'),
        ('M', 'Medium'),
        ('L', 'Large'),
        ('XL', 'Extra Large'),
    ]
    size = models.CharField(max_length=5, choices=SIZE_CHOICES, default='M')

    COLOR_CHOICES = [
        ('white', 'White'),
        ('black', 'Black'),
        ('navy', 'Navy'),
        ('red', 'Red'),
        ('green', 'Green'),
    ]
    color = models.CharField(max_length=20, choices=COLOR_CHOICES, default='white')

    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.sku})"

class ProductView(models.Model):
    ANGLE_CHOICES = (
        ('front', 'Front'),
        ('back', 'Back'),
        ('left', 'Left'),
        ('right', 'Right'),
    )
    product = models.ForeignKey(Product, related_name='views', on_delete=models.CASCADE)
    angle = models.CharField(max_length=50, choices=ANGLE_CHOICES)
    base_image = models.ImageField(upload_to='products/')
    homography_matrix = models.JSONField(null=True, blank=True)
    displacement_map_path = models.CharField(max_length=500, null=True, blank=True)
    analysis_done = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.product.name} - {self.angle}"

class PrintArea(models.Model):
    product_view = models.ForeignKey(ProductView, related_name='print_areas', on_delete=models.CASCADE)
    x = models.IntegerField()
    y = models.IntegerField()
    width = models.IntegerField()
    height = models.IntegerField()

    def __str__(self):
        return f"PrintArea for {self.product_view}"

class RenderJob(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('done', 'Done'),
        ('failed', 'Failed'),
    )
    product_view = models.ForeignKey(ProductView, related_name='render_jobs', on_delete=models.CASCADE)
    design_image = models.ImageField(upload_to='uploads/')
    # Store user‑uploaded logos for each placement (optional)
    logo_front = models.ImageField(upload_to='logos/', null=True, blank=True)
    logo_back = models.ImageField(upload_to='logos/', null=True, blank=True)
    logo_cap = models.ImageField(upload_to='logos/', null=True, blank=True)
    result_image = models.ImageField(upload_to='renders/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    celery_task_id = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"RenderJob {self.id} - {self.status}"

# Signals to trigger analysis
@receiver(post_save, sender=ProductView)
def product_view_post_save(sender, instance, created, **kwargs):
    if instance.base_image and not instance.analysis_done and not instance.homography_matrix:
        from rendering.tasks import analyze_product_view_task
        analyze_product_view_task.delay(instance.id)
