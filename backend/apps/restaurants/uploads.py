from django.conf import settings
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsRestaurantOwner
from apps.cart.permissions import IsCustomer
from apps.orders.models import Order
from django.shortcuts import get_object_or_404

class FoodImageUploadView(APIView):
    permission_classes=[IsRestaurantOwner]
    upload_folder="foodrush/menu"
    def post(self,request):
        image=request.FILES.get("image")
        if not image: raise ValidationError({"image":"Choose an image file."})
        if image.size>8*1024*1024: raise ValidationError({"image":"Images must be 8 MB or smaller."})
        try:
            from PIL import Image
            image.seek(0)
            with Image.open(image) as decoded:
                if decoded.format not in {"JPEG","PNG","WEBP"} or decoded.width>6000 or decoded.height>6000:
                    raise ValidationError({"image":"Use a JPEG, PNG or WebP image up to 6000 × 6000."})
                decoded.verify()
            image.seek(0)
        except ValidationError:
            raise
        except Exception:
            raise ValidationError({"image":"The uploaded file is not a valid supported image."})
        if not (settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET):
            raise ValidationError({"image":"Cloudinary is not configured. Add its environment values to enable uploads."})
        import cloudinary
        from cloudinary.uploader import upload
        cloudinary.config(cloud_name=settings.CLOUDINARY_CLOUD_NAME,api_key=settings.CLOUDINARY_API_KEY,api_secret=settings.CLOUDINARY_API_SECRET,secure=True)
        try:
            result=upload(image,folder=self.upload_folder,resource_type="image",allowed_formats=["jpg","jpeg","png","webp"],max_file_size=8*1024*1024)
        except Exception:
            from rest_framework.exceptions import APIException
            raise APIException("Cloud image upload failed. Check the Cloudinary configuration and retry.")
        return Response({"image_url":result["secure_url"],"public_id":result["public_id"]},status=201)

class ReviewImageUploadView(FoodImageUploadView):
    permission_classes=[IsCustomer]
    upload_folder="foodrush/reviews"
    def post(self,request):
        get_object_or_404(Order,pk=request.data.get("order_id"),customer=request.user,status=Order.Status.DELIVERED)
        return super().post(request)
