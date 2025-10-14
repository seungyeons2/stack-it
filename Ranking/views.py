from django.contrib.auth import get_user_model
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

from .services import compute_user_total_assets, compute_user_pure_roi

def display_name(u):
    """
    랭킹 보드 표시용 닉네임.
    우선순위:
      1. user.nickname
      2. user.profile.nickname
      3. user.username
      4. fallback → Trader #0001 형식 자동 생성
    """
    # 1️⃣ user.nickname 직접 보유 시
    nick = getattr(u, "nickname", None)
    if nick and str(nick).strip():
        return nick

    # 2️⃣ profile.nickname 존재 시
    profile = getattr(u, "profile", None)
    if profile:
        profile_nick = getattr(profile, "nickname", None)
        if profile_nick and str(profile_nick).strip():
            return profile_nick

    # 3️⃣ username 존재 시
    username = getattr(u, "username", None)
    if username and str(username).strip():
        return username

    # 4️⃣ 전부 없을 때 fallback → Trader #0001
    user_id = getattr(u, "id", 0)
    return f"Trader #{user_id:04d}"

# 총자산 TOP
@method_decorator(cache_page(10), name="get")  # 짧은 캐시로 부하 완충 (10초)
class AssetRankingView(APIView):
    """
    GET /api/rankings/assets/?limit=10
    총자산(예수금 + 평가액) 기준 내림차순 TOP N
    """
    permission_classes = [AllowAny]

    def get(self, request):
        User = get_user_model()
        try:
            limit = int(request.GET.get("limit", 10))
        except (TypeError, ValueError):
            limit = 10
        limit = max(1, min(200, limit))

        rows = []
        for u in User.objects.filter(is_active=True):
            calc = None
            try:
                calc = compute_user_total_assets(u)
            except Exception as e:
                print(f"[Ranking/assets] user {getattr(u,'id',None)} error: {e}")

            if not calc:
                continue

            rows.append({
                "user_id": getattr(u, "id", None),
                "nickname": display_name(u),     # ✅ 닉네임 표기
                "total_assets": calc["total_assets"],
            })

        rows.sort(key=lambda x: (x.get("total_assets") or 0.0), reverse=True)
        ranking = rows[:limit]
        for i, item in enumerate(ranking, start=1):
            item["rank"] = i

        return Response({
            "status": "success",
            "basis": "total_assets",
            "count": len(ranking),
            "ranking": ranking
        }, status=200)

# 수익률 TOP
@method_decorator(cache_page(10), name="get")
class RoiRankingView(APIView):
    """
    GET /api/rankings/roi/?limit=10
    투자원금 대비 순수 수익률(%) 기준 내림차순 TOP N
    - 투자원금(Σ total_cost)가 0 이하인 유저는 제외
    - 시세 실패 시 제외
    """
    permission_classes = [AllowAny]

    def get(self, request):
        User = get_user_model()
        try:
            limit = int(request.GET.get("limit", 10))
        except (TypeError, ValueError):
            limit = 10
        limit = max(1, min(200, limit))

        rows = []
        for u in User.objects.filter(is_active=True):
            calc = None
            try:
                calc = compute_user_pure_roi(u)
            except Exception as e:
                print(f"[Ranking/roi] user {getattr(u,'id',None)} error: {e}")

            if not calc:
                continue

            rows.append({
                "user_id": getattr(u, "id", None),
                "nickname": display_name(u),          # ✅ 닉네임 표기
                "roi": calc["pure_return_rate"],      # %
            })

        rows.sort(key=lambda x: (x.get("roi") or 0.0), reverse=True)
        ranking = rows[:limit]
        for i, item in enumerate(ranking, start=1):
            item["rank"] = i

        return Response({
            "status": "success",
            "basis": "pure_roi_percent",
            "count": len(ranking),
            "ranking": ranking
        }, status=200)