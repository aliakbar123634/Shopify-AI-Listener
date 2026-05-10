import os
import requests
from io import BytesIO
from PIL import Image
from rembg import remove


def download_image(url):
    """AliExpress se image download karo"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://www.aliexpress.com/',
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return BytesIO(response.content)


def remove_background(image_bytes):
    """rembg se background remove karo — transparent PNG return karta hai"""
    input_image = Image.open(image_bytes).convert('RGBA')
    output_image = remove(input_image)
    output_bytes = BytesIO()
    output_image.save(output_bytes, format='PNG')
    output_bytes.seek(0)
    return output_bytes


def save_locally(image_bytes, filename):
    """Cleaned image locally save karo media folder mein"""
    media_dir = os.path.join(os.getcwd(), 'media', 'cleaned_images')
    os.makedirs(media_dir, exist_ok=True)
    filepath = os.path.join(media_dir, filename)
    with open(filepath, 'wb') as f:
        f.write(image_bytes.read())
    return f"/media/cleaned_images/{filename}"


def process_product_images(product_id):
    """
    Main function:
    1. DB se product images lo
    2. Har image download karo
    3. Background remove karo
    4. Locally save karo
    5. DB mein cleaned_url update karo
    """
    from scraper.models import Product

    product = Product.objects.get(id=product_id)

    # Sirf woh images lo jinki cleaned_url abhi empty hai
    images = product.images.filter(cleaned_url='')

    if not images.exists():
        print(f"✅ Sab images already processed hain")
        return product

    print(f"\n🖼️  {images.count()} images process hongi")
    print(f"📦 Product: {product.raw_title[:60]}")
    print("-" * 50)

    success = 0
    failed = 0

    for img in images:
        try:
            print(f"\n→ Image {img.order + 1}: Downloading...")
            image_bytes = download_image(img.original_url)

            print(f"→ Image {img.order + 1}: Removing background...")
            cleaned_bytes = remove_background(image_bytes)

            filename = f"product_{product_id}_img_{img.id}.png"
            cleaned_url = save_locally(cleaned_bytes, filename)

            # DB update karo
            img.cleaned_url = cleaned_url
            img.save()

            success += 1
            print(f"✅ Image {img.order + 1}: Done → {filename}")

        except Exception as e:
            failed += 1
            print(f"❌ Image {img.order + 1}: Failed → {str(e)}")
            continue

    print("-" * 50)
    print(f"✅ Success: {success} | ❌ Failed: {failed}")

    if success > 0:
        product.status = 'image_done'
        product.save()

    return product