"""Cliente mínimo da API oficial de Afiliados do AliExpress (Open Platform / IOP).

Métodos usados:
  - aliexpress.affiliate.hotproduct.query  -> produtos em alta (mais vendidos)
  - aliexpress.affiliate.link.generate     -> link de afiliado rastreado
"""
import hashlib
import hmac
import time

import requests

GATEWAY = "https://api-sg.aliexpress.com/sync"


class AliExpressError(RuntimeError):
    pass


class AliExpressAffiliate:
    def __init__(self, app_key: str, app_secret: str, tracking_id: str,
                 currency="BRL", language="PT", country="BR"):
        if not (app_key and app_secret and tracking_id):
            raise AliExpressError("Defina ALI_APP_KEY, ALI_APP_SECRET e ALI_TRACKING_ID.")
        self.app_key = app_key
        self.app_secret = app_secret
        self.tracking_id = tracking_id
        self.currency, self.language, self.country = currency, language, country

    # ---------- assinatura ----------
    def _sign(self, params: dict) -> str:
        base = "".join(f"{k}{params[k]}" for k in sorted(params))
        return hmac.new(self.app_secret.encode(), base.encode(), hashlib.sha256).hexdigest().upper()

    def _call(self, method: str, **biz) -> dict:
        for tentativa in range(4):  # a API às vezes pede para esperar alguns segundos
            try:
                return self._call_once(method, **biz)
            except AliExpressError as e:
                if "ApiCallLimit" not in str(e) or tentativa == 3:
                    raise
                time.sleep(3 * (tentativa + 1))

    def _call_once(self, method: str, **biz) -> dict:
        params = {
            "app_key": self.app_key,
            "method": method,
            "sign_method": "sha256",
            "timestamp": str(int(time.time() * 1000)),
            "format": "json",
            "v": "2.0",
        }
        params.update({k: str(v) for k, v in biz.items() if v not in (None, "")})
        params["sign"] = self._sign(params)
        r = requests.post(GATEWAY, data=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        if "error_response" in data:
            raise AliExpressError(data["error_response"])
        key = method.replace(".", "_") + "_response"
        resp = data.get(key, {}).get("resp_result", {})
        if str(resp.get("resp_code")) != "200":
            raise AliExpressError(f"{method}: {resp.get('resp_msg') or data}")
        return resp.get("result", {})

    # ---------- produtos em alta ----------
    def hot_products(self, page_size=20, page_no=1, category_ids=None,
                     min_price=None, max_price=None, sort="LAST_VOLUME_DESC"):
        """Mais vendidos. Usa hotproduct.query (API Advanced); se a permissão não
        estiver ativa, cai para product.query (API Standard) ordenado por vendas."""
        for method in ("aliexpress.affiliate.hotproduct.query", "aliexpress.affiliate.product.query"):
            try:
                return self._products(method, page_size, page_no, category_ids,
                                      min_price, max_price, sort)
            except AliExpressError as e:
                if method.endswith("product.query") and "hotproduct" not in method:
                    raise
                print(f"[api] {method} indisponível ({e}); usando product.query")
        return []

    def _products(self, method, page_size, page_no, category_ids, min_price, max_price, sort):
        result = self._call(
            method,
            tracking_id=self.tracking_id,
            target_currency=self.currency,
            target_language=self.language,
            ship_to_country=self.country,
            page_size=page_size,
            page_no=page_no,
            sort=sort,
            category_ids=category_ids,
            min_sale_price=min_price,
            max_sale_price=max_price,
        )
        items = (result.get("products") or {}).get("product") or []
        return [normalize(p) for p in items]

    def product_detail(self, product_ids):
        """Produto(s) específico(s) pelo ID do anúncio."""
        result = self._call(
            "aliexpress.affiliate.productdetail.get",
            tracking_id=self.tracking_id,
            target_currency=self.currency,
            target_language=self.language,
            country=self.country,
            product_ids=",".join(str(i) for i in product_ids),
        )
        items = (result.get("products") or {}).get("product") or []
        return [normalize(p) for p in items]

    # ---------- link de afiliado ----------
    def generate_links(self, urls):
        if not urls:
            return {}
        result = self._call(
            "aliexpress.affiliate.link.generate",
            promotion_link_type=0,
            source_values=",".join(urls),
            tracking_id=self.tracking_id,
        )
        links = (result.get("promotion_links") or {}).get("promotion_link") or []
        return {l.get("source_value"): l.get("promotion_link") for l in links}


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def normalize(p: dict) -> dict:
    imgs = [p.get("product_main_image_url")]
    small = (p.get("product_small_image_urls") or {}).get("string") or []
    imgs += [u for u in small if u not in imgs]
    return {
        "id": str(p.get("product_id")),
        "title": (p.get("product_title") or "").strip(),
        "images": [u for u in imgs if u][:5],
        "price": _num(p.get("target_sale_price") or p.get("sale_price")),
        "original_price": _num(p.get("target_original_price") or p.get("original_price")),
        "discount": (p.get("discount") or "").replace("%", ""),
        "rating": (p.get("evaluate_rate") or "").replace("%", ""),
        "sold": p.get("lastest_volume") or 0,
        "category": p.get("second_level_category_name") or p.get("first_level_category_name") or "",
        "detail_url": p.get("product_detail_url") or f"https://pt.aliexpress.com/item/{p.get('product_id')}.html",
        "affiliate_link": p.get("promotion_link") or "",
        "video": p.get("product_video_url") or "",
        "commission": _num(str(p.get("hot_product_commission_rate") or p.get("commission_rate") or "").replace("%", "")),
    }
