from django.urls import path
from .views import AssetRankingView, RoiRankingView

urlpatterns = [
    path("assets/", AssetRankingView.as_view(), name="asset-ranking"),
    path("roi/", RoiRankingView.as_view(), name="roi-ranking"),  # ✅ 추가
]