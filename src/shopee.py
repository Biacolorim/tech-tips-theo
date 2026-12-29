"""Cliente mínimo da API oficial de Afiliados da Shopee Brasil (Open API, GraphQL).

Consulta usada:
  - productOfferV2 -> produtos com comissão, vendas e link de afiliado (offerLink)

Assinatura: SHA256(AppId + Timestamp + Payload + Secret), enviada no cabeçalho Authorization.
"""
import hashlib
import json
import time

import requests

ENDPOINT = "https://open-api.affiliate.shopee.com.br/graphql"

# sortType da productOfferV2: 1 relevância, 2 mais vendidos, 3 maior preço, 4 menor preço, 5 maior comissão
MAIS_VENDIDOS, MAIOR_COMISSAO = 2, 5

CAMPOS_COMPLETOS = ("itemId productName commissionRate commission price priceMin priceMax sales "
                    "imageUrl shopName productLink offerLink ratingStar priceDiscountRate")
CAMPOS_EXTRA = CAMPOS_COMPLETOS + " sellerCommissionRate shopeeCommissionRate"
CAMPOS_MINIMOS = "itemId productName commissionRate price sales imageUrl productLink offerLink"


class ShopeeError(RuntimeError):
    pass


class ShopeeAffiliate:
    def __init__(self, app_id: str, secret: str):
        if not (app_id and secret):
            raise ShopeeError("Defina SHOPEE_APP_ID e SHOPEE_APP_SECRET.")
        self.app_id, self.secret = str(app_id).strip(), secret.strip()
        self._campos = CAMPOS_COMPLETOS

    def _call(self, query: str, variables: dict | None = None) -> dict:
        payload = json.dumps({"query": query, "variables": variables or {}}, separators=(",", ":"))
        ts = str(int(time.time()))
        assinatura = hashlib.sha256(f"{self.app_id}{ts}{payload}{self.secret}".encode()).hexdigest()
        r = requests.post(ENDPOINT, data=payload.encode(), timeout=30, headers={
            "Content-Type": "application/json",
            "Authorization": f"SHA256 Credential={self.app_id}, Timestamp={ts}, Signature={assinatura}",
        })
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            raise ShopeeError(data["errors"])
        return data.get("data") or {}

    def _consulta(self, campos, sort_type, page, limit, keyword, categoria, item_id="", shop_id="", so_extra=False):
        args = [f"sortType:{int(sort_type)}", f"page:{int(page)}", f"limit:{int(limit)}"]
        if item_id:
            args.append(f"itemId:{int(item_id)}")
        if shop_id:
            args.append(f"shopId:{int(shop_id)}")
        if so_extra:
            args.append("isAMSOffer:true")  # só produtos com Comissão Extra (paga pelo vendedor)
        if keyword:
            args.append(f"keyword:{json.dumps(keyword, ensure_ascii=False)}")
        if categoria:
            args.append(f"productCatId:{int(categoria)}")
        q = f"{{productOfferV2({','.join(args)}){{nodes{{{campos}}}pageInfo{{page limit hasNextPage}}}}}}"
        nodes = (self._call(q).get("productOfferV2") or {}).get("nodes") or []
        return [normalize(n) for n in nodes]

    def produtos_extra(self, sort_type=MAIS_VENDIDOS, page=1, keyword=""):
        """Produtos do programa Comissão Extra (a loja paga um percentual além do da Shopee)."""
        erro = None
        for lim in (50, 20):
            try:
                res = self._consulta(CAMPOS_EXTRA, sort_type, page, lim, keyword, "", so_extra=True)
                return [p for p in res if p["commission_extra"] > 0]
            except (ShopeeError, requests.RequestException) as e:
                erro = e
                time.sleep(1.5)
        raise ShopeeError(f"busca de comissão extra falhou: {erro}")

    def produtos(self, sort_type=MAIS_VENDIDOS, page=1, limit=50, keyword="", categoria="", item_id="", shop_id=""):
        """Tenta a consulta completa e, se a API reclamar (ex.: 'System Error' 10000),
        vai simplificando: menos itens por página, só campos essenciais e, por fim, com palavra-chave."""
        tentativas = [(self._campos, limit, keyword),
                      (self._campos, 20, keyword),
                      (CAMPOS_MINIMOS, 20, keyword)]
        if not keyword and not item_id:
            tentativas.append((CAMPOS_MINIMOS, 20, "casa"))
        erro = None
        for n, (campos, lim, kw) in enumerate(tentativas):
            try:
                res = self._consulta(campos, sort_type, page, lim, kw, categoria, item_id, shop_id)
                if n:
                    print(f"[shopee] consulta funcionou na tentativa {n + 1} "
                          f"(limit={lim}, campos={'mínimos' if campos == CAMPOS_MINIMOS else 'completos'}"
                          f"{', palavra=' + kw if kw != keyword else ''})")
                    self._campos = campos
                return res
            except (ShopeeError, requests.RequestException) as e:
                erro = e
                time.sleep(1.5)
        raise ShopeeError(f"todas as tentativas falharam; último erro: {erro}")


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def normalize(n: dict) -> dict:
    preco = _num(n.get("price")) or _num(n.get("priceMin"))
    desc = _num(n.get("priceDiscountRate")) or 0
    if desc and desc < 1:          # às vezes vem como fração (0.25)
        desc *= 100
    original = round(preco / (1 - desc / 100), 2) if preco and 0 < desc < 95 else None
    com = _num(n.get("commissionRate")) or 0
    if com and com < 1:            # vem como fração (0.08 = 8%)
        com *= 100
    extra = _num(n.get("sellerCommissionRate")) or 0
    if extra and extra < 1:
        extra *= 100
    estrelas = _num(n.get("ratingStar"))
    return {
        "id": f"sp-{n.get('itemId')}",
        "store": "Shopee",
        "title": (n.get("productName") or "").strip(),
        "images": [u for u in [n.get("imageUrl")] if u],
        "price": preco,
        "original_price": original,
        "discount": str(int(round(desc))) if desc >= 5 and original else "",
        "rating": str(int(round(estrelas * 20))) if estrelas else "",
        "sold": int(_num(n.get("sales")) or 0),
        "category": "",
        "detail_url": n.get("productLink") or "",
        "affiliate_link": n.get("offerLink") or "",
        "video": "",
        "commission": com,
        "commission_extra": extra,
    }
