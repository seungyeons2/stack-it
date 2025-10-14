import time
from collections import defaultdict
from trading.models import StockPortfolio
from trading.views import get_current_stock_price  # 시세 조회 재사용

SLEEP_BETWEEN_CALLS_SEC = 0.15  # API 호출 간격 완충


def compute_user_total_assets(user):
    """총자산 = 예수금 + Σ(보유수량 × 현재가)"""
    try:
        cash = float(getattr(user, "balance", 0.0))
    except (TypeError, ValueError):
        cash = 0.0

    qs = StockPortfolio.objects.filter(user=user).only("stock_code", "quantity")
    by_code = defaultdict(float)
    for p in qs:
        try:
            qty = float(p.quantity or 0)
            if qty > 0:
                by_code[p.stock_code] += qty
        except (TypeError, ValueError):
            continue

    if not by_code:
        return {"cash": round(cash, 2), "market_value": 0.0, "total_assets": round(cash, 2)}

    market_value = 0.0
    for idx, (code, qty) in enumerate(by_code.items()):
        if qty <= 0:
            continue
        if idx > 0:
            time.sleep(SLEEP_BETWEEN_CALLS_SEC)

        data = get_current_stock_price(code)
        if not data or "current_price" not in data:
            return None

        try:
            market_value += qty * float(data["current_price"])
        except (TypeError, ValueError):
            return None

    total_assets = cash + market_value
    return {
        "cash": round(cash, 2),
        "market_value": round(market_value, 2),
        "total_assets": round(total_assets, 2),
    }


def compute_user_pure_roi(user):
    """순수 수익률 = (현재평가액 - 투자원금) / 투자원금 × 100"""
    qs = StockPortfolio.objects.filter(user=user).only("stock_code", "quantity", "total_cost")
    by_code_qty = defaultdict(float)
    invested_cost = 0.0

    for p in qs:
        try:
            qty = float(p.quantity or 0)
            cost = float(p.total_cost or 0)
        except (TypeError, ValueError):
            continue

        invested_cost += max(cost, 0.0)
        if qty > 0:
            by_code_qty[p.stock_code] += qty

    if invested_cost <= 0:
        return None

    market_value = 0.0
    for idx, (code, qty) in enumerate(by_code_qty.items()):
        if qty <= 0:
            continue
        if idx > 0:
            time.sleep(SLEEP_BETWEEN_CALLS_SEC)

        data = get_current_stock_price(code)
        if not data or "current_price" not in data:
            return None

        try:
            market_value += qty * float(data["current_price"])
        except (TypeError, ValueError):
            return None

    pure_profit = market_value - invested_cost
    try:
        pure_return_rate = (pure_profit / invested_cost) * 100.0
    except ZeroDivisionError:
        return None

    return {
        "invested_cost": round(invested_cost, 2),
        "market_value": round(market_value, 2),
        "pure_profit": round(pure_profit, 2),
        "pure_return_rate": round(pure_return_rate, 4),
    }