# Product Customization System

A high-performance web system that allows users to upload custom designs and visualize them realistically on products like clothing.

## Prerequisites
- Python 3.11+
- Redis Server (running on localhost:6379)
- PostgreSQL (running locally or accessible via network)

## Setup Steps
1. Clone the repository and navigate into it.
```bash
cd product_customizer
```
2. Create and activate a virtual environment.
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```
3. Install dependencies.
```bash
pip install -r requirements.txt
```
4. Setup environment variables. Copy `.env.example` to `.env` and fill out your local Postgres details.
```bash
cp .env.example .env
```
5. Apply database migrations.
```bash
python manage.py makemigrations
python manage.py migrate
```
6. Create an admin user.
```bash
python manage.py createsuperuser
```

## How to Run

You need two separate terminal windows.

**Terminal 1: Django Server**
```bash
python manage.py runserver
```

**Terminal 2: Celery Worker**
```bash
# Wait for Redis to be running, then execute
celery -A config worker -l info -P eventlet --concurrency=4
# Note: On Windows, Celery might require eventlet or gevent pool as written above.
```

This system automatically detects product perspective from base image edges and computes a displacement map for fabric wrinkles and shading. That lets user artwork conform to the garment angle and look blended into the underlying fabric.

## API Usage Examples

**1. List Products**
```bash
curl http://localhost:8000/api/products/
```

**2. Product Detail**
```bash
curl http://localhost:8000/api/products/1/
```

**3. Render Request**
Submit a design directly (assuming ProductView with ID=1 holds `analysis_done=True`).
```bash
curl -X POST http://localhost:8000/api/render/ \
  -F "product_view_id=1" \
  -F "design_image=@/path/to/your/design.png"
```
*Expected response:*
```json
{"success": true, "data": {"job_id": 1, "status": "pending"}, "error": null}
```

**4. Render Status**
Check the status of a scheduled render job:
```bash
curl http://localhost:8000/api/render/1/
```
*Expected response when done:*
```json
{"success": true, "data": {"id": 1, "status": "done", "result_image": "/media/renders/1.png", "error_message": null}, "error": null}
```

## How to Add a Product via Admin
1. Go to `http://localhost:8000/admin/` and login.
2. Under "Products", click "Add Product". Create a test product (e.g. "T-Shirt").
3. Under "Product views", click "Add Product View". Select your T-Shirt product, assign it an angle (e.g. "front"), and upload a base image. Wait for Celery to mark `analysis_done` to True.
4. Under "Print areas", specify the `x`, `y`, `width`, and `height` coordinates for the printable area on your product view. You can also manually trigger "Run Analysis" on selected views from the Product Views list in the admin panel if you need to re-run it.
