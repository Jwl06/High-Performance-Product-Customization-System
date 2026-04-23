from rest_framework import generics, views, status
from rest_framework.response import Response
from .models import Product, RenderJob, ProductView
from .serializers import ProductSerializer, RenderJobStatusSerializer, RenderJobCreateSerializer

class ProductListView(generics.ListAPIView):
    queryset = Product.objects.all().prefetch_related('views', 'views__print_areas')
    serializer_class = ProductSerializer

class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.all().prefetch_related('views', 'views__print_areas')
    serializer_class = ProductSerializer
class RenderRequestView(views.APIView):
    def post(self, request):
        serializer = RenderJobCreateSerializer(data=request.data, files=request.FILES)
        if not serializer.is_valid():
            return Response({"success": False, "error": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

        product_view_id = serializer.validated_data.get('product_view')
        if not product_view_id:
            return Response({"success": False, "error": "product_view is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product_view = ProductView.objects.get(id=product_view_id)
        except ProductView.DoesNotExist:
            return Response({"success": False, "error": "ProductView not found"}, status=status.HTTP_404_NOT_FOUND)

        if not product_view.analysis_done:
            return Response({"success": False, "error": "ProductView analysis not yet completed"}, status=status.HTTP_400_BAD_REQUEST)

        job = serializer.save(product_view=product_view, status='pending')

        from rendering.tasks import render_design_task
        task = render_design_task.delay(job.id)
        job.celery_task_id = task.id
        job.save(update_fields=['celery_task_id'])

        return Response({
            "success": True,
            "data": {"job_id": job.id, "status": job.status},
            "error": None
        })


class RenderStatusView(generics.RetrieveAPIView):
    queryset = RenderJob.objects.select_related('product_view').all()
    serializer_class = RenderJobStatusSerializer
    lookup_field = 'id'
    lookup_url_kwarg = 'job_id'

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            "success": True,
            "data": serializer.data,
            "error": None
        })
