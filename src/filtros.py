"""Filtros de segurança e de variedade dos produtos.

1. Bloqueio: descarta marcas, personagens licenciados e itens que as plataformas
   (TikTok, Meta, YouTube) ou o programa de afiliados costumam barrar.
   Para bloquear mais termos sem mexer no código, crie a variável BLOQUEIO no
   GitHub (Settings → Variables) com palavras separadas por vírgula.
2. Repetição: evita dois produtos parecidos no mesmo dia e produtos parecidos
   com os que já foram postados.
"""
import os
import re
import unicodedata

MARCAS_PERSONAGENS = """
marvel disney pixar dc comics batman superman spider spiderman homem-aranha homem aranha
vingadores avengers hulk iron man homem de ferro thor capitao america deadpool venom
frozen mickey minnie stitch lilo princesa ariel moana toy story star wars mandalorian
harry potter hogwarts pokemon pikachu sanrio hello kitty kuromi cinnamoroll my melody
chiikawa labubu pop mart bandai naruto one piece dragon ball goku demon slayer
jujutsu kaisen anime cosplay bluey peppa patrulha canina paw patrol barbie hot wheels
lego minecraft roblox fortnite sonic mario nintendo zelda playstation xbox
nike adidas puma jordan yeezy new balance vans converse supreme gucci louis vuitton
chanel prada dior hermes balenciaga rolex cartier pandora tiffany michael kors
ray-ban rayban oakley airpods stanley
the north face lacoste tommy hilfiger ralph lauren calvin klein versace burberry
fendi coach swarovski champion off-white bape mlb nba nfl fifa real madrid barcelona
flamengo corinthians palmeiras sao paulo fc camisa de time
"""

ITENS_ARRISCADOS = """
caixa surpresa caixa misteriosa mystery box blind box surpresa aleatoria
canivete punhal soco ingles arma airsoft pistola rifle taser spray de pimenta
cigarro vape narguile tabaco cannabis cbd thc bong
lingerie sexy erotico vibrador sex shop fetiche
emagrecedor queima gordura suplemento remedio medicamento anabolizante
pirata replica falsificado 1:1
camera espia escuta espia rastreador gps escondido
dinheiro falso nota falsa jogo de azar cassino aposta
tv box iptv jammer bloqueador de sinal desbloqueio iwatch apple watch
"""


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9:\- ]+", " ", t)


def _termos():
    extra = os.environ.get("BLOQUEIO", "")
    base = [l.strip() for l in (MARCAS_PERSONAGENS + ITENS_ARRISCADOS).splitlines() if l.strip()]
    termos = set()
    # cada linha tem termos de 1 a 3 palavras separados por espaço; nomes compostos
    # ficam juntos graças à lista explícita abaixo
    compostos = {"dc comics", "iron man", "homem de ferro", "capitao america", "toy story",
                 "star wars", "harry potter", "hello kitty", "my melody", "pop mart",
                 "one piece", "dragon ball", "demon slayer", "jujutsu kaisen", "patrulha canina",
                 "paw patrol", "hot wheels", "new balance", "louis vuitton", "michael kors",
                 "the north face", "tommy hilfiger", "ralph lauren", "calvin klein", "real madrid",
                 "sao paulo fc", "camisa de time", "homem aranha", "caixa surpresa",
                 "caixa misteriosa", "mystery box", "blind box", "surpresa aleatoria",
                 "soco ingles", "spray de pimenta", "sex shop", "queima gordura",
                 "camera espia", "escuta espia", "gps escondido", "dinheiro falso", "nota falsa",
                 "jogo de azar", "tv box", "bloqueador de sinal", "apple watch"}
    for linha in base:
        s = _norm(linha)
        for c in compostos:
            if c in s:
                termos.add(c)
                s = s.replace(c, " ")
        termos.update(w for w in s.split() if len(w) > 2 or w in {"dc"})
    termos -= {"de", "the", "fc", "man", "box", "time", "camisa", "kit", "jogo", "sao"}
    termos.update(_norm(t).strip() for t in extra.split(",") if t.strip())
    return termos


TERMOS = _termos()


def bloqueado(titulo: str) -> str | None:
    """Devolve o termo que bloqueou o produto, ou None se estiver liberado."""
    t = f" {_norm(titulo)} "
    for termo in TERMOS:
        if f" {termo} " in t or (" " in termo and termo in t):
            return termo
    return None


VAZIAS = {"de", "da", "do", "das", "dos", "para", "com", "sem", "e", "o", "a", "em", "kit",
          "pecas", "peca", "novo", "nova", "mm", "cm", "pcs", "unidades", "conjunto"}


SINONIMOS = {"lapela": "lavalier", "fone": "fones", "headphone": "fones", "earbuds": "fones",
             "luminaria": "luz", "lampada": "luz", "led": "luz"}


def _raiz(w):
    w = SINONIMOS.get(w, w)
    return w[:-1] if len(w) > 4 and w.endswith("s") else w


def _lista(t):
    return [_raiz(w) for w in _norm(t).split() if w not in VAZIAS and len(w) > 2]


def parecido(a: str, b: str, mesmo_dia: bool = False) -> bool:
    """mesmo_dia=True é mais rígido: dois produtos do mesmo tipo (ex.: dois
    microfones) no mesmo dia contam como repetição."""
    la, lb = _lista(a), _lista(b)
    if not la or not lb:
        return _norm(a) == _norm(b)
    if mesmo_dia and la[0] == lb[0]:
        return True
    wa, wb = set(la), set(lb)
    comum = len(wa & wb)
    return comum >= 2 and comum / min(len(wa), len(wb)) >= 0.5


# Produtos que não vendem por impulso em vídeo curto: peças, kits técnicos, atacado.
POUCO_ATRATIVO = [
    r"\b([2-9]\d|\d{3,})\s*(pcs|pc|pecas|unidades|un)\b",   # 20+ peças (atacado)
    r"\bparafusos?\b", r"\bporcas?\b", r"\barruelas?\b", r"\brolamentos?\b", r"\bmolas?\b",
    r"\bdiy\b", r"\bpersonaliza", r"\bsob medida\b", r"\bmodulos?\b", r"\bplacas? de\b", r"\bpcb\b",
    r"\bbms\b", r"\bzigbee\b", r"\bconectores?\b", r"\bterminais\b", r"\breposicao\b",
    r"\bsobressalente\b", r"\batacado\b", r"\bgranel\b", r"\bmateria[- ]prima\b", r"\bsensor\b",
    r"\bfaixa de\b.*\bv\b", r"\b\d+v\b.*\b\d+a\b",
]


def pouco_atrativo(titulo: str) -> str | None:
    t = _norm(titulo)
    for padrao in POUCO_ATRATIVO:
        if re.search(padrao, t):
            return padrao.replace("\\b", "")
    return None


# Nicho do Theo: só passa produto com cara de tecnologia / eletrônico / gadget.
TECH = """
fone fones headset headphone earbuds earphone tws bluetooth caixa de som speaker soundbar
power bank powerbank bateria externa carregador cabo usb usb-c tipo c type-c lightning magsafe
wireless sem fio inducao smartwatch smartband relogio inteligente pulseira inteligente
mouse teclado keyboard mousepad gamer webcam microfone lapela ring light iluminador gimbal
estabilizador tripe suporte celular notebook tablet computador pc monitor hub adaptador
pendrive pen drive cartao de memoria ssd hd externo leitor led fita led lampada inteligente
smart wifi wi-fi alexa tomada inteligente controle remoto projetor camera dashcam
eletronico eletronicos gadget digital recarregavel carregamento capa pelicula
"""
_TECH_TERMOS = None


def eh_tech(titulo: str) -> bool:
    """True se o título tem algum termo de tecnologia (lista acima + variável NICHO_EXTRA)."""
    global _TECH_TERMOS
    if _TECH_TERMOS is None:
        compostos = {"caixa de som", "power bank", "bateria externa", "sem fio", "relogio inteligente",
                     "pulseira inteligente", "ring light", "suporte celular", "pen drive",
                     "cartao de memoria", "hd externo", "fita led", "lampada inteligente",
                     "tomada inteligente", "controle remoto", "tipo c"}
        termos = set(compostos)
        resto = _norm(TECH)
        for c in compostos:
            resto = resto.replace(c, " ")
        termos.update(w for w in resto.split() if len(w) > 1)
        termos.update(_norm(t).strip() for t in os.environ.get("NICHO_EXTRA", "").split(",") if t.strip())
        _TECH_TERMOS = termos
    t = f" {_norm(titulo)} "
    return any(f" {w} " in t for w in _TECH_TERMOS)
