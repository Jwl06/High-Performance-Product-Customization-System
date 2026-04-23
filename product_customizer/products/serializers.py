from rest_framework import serializers
from .models import Product, ProductView, PrintArea, RenderJob

class PrintAreaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrintArea
        fields = '__all__'

class ProductViewSerializer(serializers.ModelSerializer):
    print_areas = PrintAreaSerializer(many=True, read_only=True)
    
    class Meta:
        model = ProductView
        fields = '__all__'
        read_only_fields = ('homography_matrix', 'displacement_map_path', 'analysis_done')

class ProductSerializer(serializers.ModelSerializer):
    views = ProductViewSerializer(many=True, read_only=True)
    
    class Meta:
        model = Product
        fields = '__all__'

class RenderJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = RenderJob
        fields = ('id', 'design_image', 'logo_front', 'logo_back', 'logo_cap', 'result_image', 'status', 'celery_task_id', 'created_at', 'completed_at', 'error_message')
        read_only_fields = ('result_image', 'status', 'celery_task_id', 'completed_at', 'error_message')

class RenderJobCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = RenderJob
        fields = ('product_view', 'design_image', 'logo_front', 'logo_back', 'logo_cap')
        extra_kwargs = {
            'product_view': {'write_only': True},
            'design_image': {'write_only': True},
            'logo_front': {'write_only': True, 'required': False, 'allow_null': True},
            'logo_back': {'write_only': True, 'required': False, 'allow_null': True},
            'logo_cap': {'write_only': True, 'required': False, 'allow_null': True},
        }

    def validate_design_image(self, value):
        from PIL import Image
        max_width, max_height = 2048, 2048
        img = Image.open(value)
        if img.width > max_width or img.height > max_height:
            raise serializers.ValidationError(f"Design image exceeds maximum size of {max_width}x{max_height} pixels.")
        return value

class RenderJobStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = RenderJob
        fields = ('id', 'status', 'result_image', 'error_message')
