from celery import shared_task
from django.utils import timezone
from products.models import ProductView, RenderJob
from .pipeline import RenderingPipeline
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, acks_late=True, soft_time_limit=240, time_limit=300)
def analyze_product_view_task(self, product_view_id):
    try:
        product_view = ProductView.objects.get(id=product_view_id)
        pipeline = RenderingPipeline()
        pipeline.analyze_product_view(product_view)
    except Exception as exc:
        logger.error(f"Error in analyze_product_view_task for {product_view_id}: {exc}")
        self.retry(exc=exc, countdown=60)

@shared_task(bind=True, max_retries=3, acks_late=True, soft_time_limit=300, time_limit=360)
def render_design_task(self, job_id):
    try:
        job = RenderJob.objects.select_related('product_view').get(id=job_id)
        job.status = 'processing'
        job.save(update_fields=['status'])

        pipeline = RenderingPipeline()
        result_path = pipeline.render(job.product_view, job.design_image.path, str(job.id))

        from django.conf import settings
        import os
        rel_path = os.path.relpath(result_path, settings.MEDIA_ROOT)

        job.result_image = rel_path
        job.status = 'done'
        job.completed_at = timezone.now()
        job.save()

    except Exception as exc:
        logger.error(f"Error in render_design_task for {job_id}: {exc}")
        try:
            job = RenderJob.objects.get(id=job_id)
            job.status = 'failed'
            job.error_message = str(exc)
            job.save(update_fields=['status', 'error_message'])
        except Exception:
            pass

        self.retry(exc=exc, countdown=60)
