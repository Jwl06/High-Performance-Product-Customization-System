import cv2
import numpy as np
import os
from django.conf import settings
from .utils import safe_imread, ensure_rgba, estimate_print_area_corners, build_displacement_map


class RenderingPipeline:
    def analyze_product_view(self, product_view):
        import logging
        logger = logging.getLogger(__name__)

        base_image_path = product_view.base_image.path
        base_img = safe_imread(base_image_path, cv2.IMREAD_COLOR)
        if base_img is None:
            raise ValueError(f"Could not read base image at {base_image_path}")

        grayscale = cv2.cvtColor(base_img, cv2.COLOR_BGR2GRAY)
        h, w = grayscale.shape[:2]

        print_area = product_view.print_areas.first()
        if print_area:
            px = max(0, min(int(print_area.x), w - 1))
            py = max(0, min(int(print_area.y), h - 1))
            pw = max(1, min(int(print_area.width), w - px))
            ph = max(1, min(int(print_area.height), h - py))
        else:
            px, py, pw, ph = 0, 0, w, h

        src_points = np.array([
            [0, 0],
            [pw, 0],
            [pw, ph],
            [0, ph],
        ], dtype=np.float32)

        dst_points = estimate_print_area_corners(grayscale, (px, py, pw, ph))
        homography_matrix = cv2.getPerspectiveTransform(src_points, dst_points)

        displacement_map = build_displacement_map(grayscale)

        analysis_dir = os.path.join(settings.MEDIA_ROOT, 'analysis')
        os.makedirs(analysis_dir, exist_ok=True)
        disp_path = os.path.join(analysis_dir, f"view_{product_view.id}.npz")
        np.savez_compressed(disp_path, dx=displacement_map['dx'], dy=displacement_map['dy'])

        product_view.homography_matrix = homography_matrix.tolist()
        product_view.displacement_map_path = disp_path
        product_view.analysis_done = True
        product_view.save()

        logger.info(f"Analysis complete for ProductView {product_view.id}")

    def render(self, product_view, design_image_path, job_id_str):
        base_img = safe_imread(product_view.base_image.path, cv2.IMREAD_UNCHANGED)
        if base_img is None:
            raise ValueError("Could not read base image.")

        base_img = ensure_rgba(base_img)
        design_img = safe_imread(design_image_path, cv2.IMREAD_UNCHANGED)
        if design_img is None:
            raise ValueError(f"Could not read design image {design_image_path}")

        design_img = ensure_rgba(design_img)

        print_area = product_view.print_areas.first()
        if print_area:
            pw = max(1, int(print_area.width))
            ph = max(1, int(print_area.height))
        else:
            ph, pw = base_img.shape[:2]

        design_img_resized = cv2.resize(design_img, (pw, ph), interpolation=cv2.INTER_AREA)
        h, w = base_img.shape[:2]

        h_matrix = np.array(product_view.homography_matrix, dtype=np.float32)
        warped_design = cv2.warpPerspective(
            design_img_resized,
            h_matrix,
            (w, h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

        displaced_design = warped_design
        if product_view.displacement_map_path and os.path.exists(product_view.displacement_map_path):
            disp_data = np.load(product_view.displacement_map_path)
            grad_x = disp_data['dx']
            grad_y = disp_data['dy']

            grid_x, grid_y = np.meshgrid(np.arange(w), np.arange(h))
            map_x = (grid_x.astype(np.float32) + grad_x).astype(np.float32)
            map_y = (grid_y.astype(np.float32) + grad_y).astype(np.float32)

            displaced_design = cv2.remap(
                warped_design,
                map_x,
                map_y,
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0, 0),
            )

        alpha_mask = displaced_design[:, :, 3].astype(np.float32) / 255.0
        alpha_mask = cv2.GaussianBlur(alpha_mask, (15, 15), 0)
        alpha_mask_3c = np.dstack([alpha_mask, alpha_mask, alpha_mask])

        displaced_rgb = displaced_design[:, :, :3].astype(np.float32)
        base_rgb = base_img[:, :, :3].astype(np.float32)

        base_gray = cv2.cvtColor(base_rgb.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        fabric_texture = np.dstack([base_gray, base_gray, base_gray])

        print_effect = displaced_rgb * (0.60 + fabric_texture * 0.30)
        shadow_boost = 1.0 - 0.12 * (1.0 - fabric_texture)
        print_effect = print_effect * shadow_boost

        composite_rgb = base_rgb * (1.0 - alpha_mask_3c) + print_effect * alpha_mask_3c
        final_rgb = np.clip(composite_rgb, 0, 255).astype(np.uint8)

        final_bgra = np.dstack([final_rgb, base_img[:, :, 3]])

        renders_dir = os.path.join(settings.MEDIA_ROOT, 'renders')
        os.makedirs(renders_dir, exist_ok=True)
        output_filename = f"{job_id_str}.png"
        output_path = os.path.join(renders_dir, output_filename)

        cv2.imwrite(output_path, final_bgra)
        return output_path
