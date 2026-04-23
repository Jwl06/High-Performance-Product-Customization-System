from django.contrib import admin
from .models import Product, ProductView, PrintArea, RenderJob

@admin.action(description='Run Analysis for selected views')
def run_analysis(modeladmin, request, queryset):
    from rendering.tasks import analyze_product_view_task
    for view in queryset:
        analyze_product_view_task.delay(view.id)
    modeladmin.message_user(request, "Analysis tasks triggered.")

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')

@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ('product', 'angle', 'analysis_done')
    actions = [run_analysis]

@admin.register(PrintArea)
class PrintAreaAdmin(admin.ModelAdmin):
    list_display = ('product_view', 'x', 'y', 'width', 'height')

@admin.register(RenderJob)
class RenderJobAdmin(admin.ModelAdmin):
    list_display = ('product_view', 'status', 'created_at', 'completed_at')
