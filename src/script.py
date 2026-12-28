"""Roteiro de narração + legenda do post do Theo (Tech_tips.br).

Regras de transparência embutidas:
  - O Theo NÃO diz que comprou/testou/usa o produto (evita depoimento falso).
  - As dicas são gerais sobre a categoria (o que conferir antes de comprar),
    nunca promessas sobre o produto específico.
  - Legenda sempre traz #publi, aviso de link de afiliado e aviso de IA.
"""
import random
import re

NOME = "Theo"
INSTAGRAM = "@tech_tips.br"

# Por categoria: (palavras do título, ganchos [(fala, texto na tela)], dicas)
CATEGORIAS = [
    ("aparador,trimmer,barbeador,depilador,maquina de barbear,cortador de pelos,shaver",
     [("Cuidado pessoal com tecnologia? Olha esse aparador!", "CUIDADO\nPESSOAL TECH"),
      ("Esse aparador está entre os mais vendidos!", "APARADOR\nTOP VENDAS")],
     ["Dica: lâmina de cerâmica esquenta menos e é mais suave na pele. Prefira modelos à prova d'água e com pente regulável.",
      "Dica: limpe a lâmina depois de cada uso e use só na pele seca, a não ser que o modelo seja à prova d'água."]),
    ("fone,fones,headset,headphone,earbuds,earphone,tws,auricular",
     [("Fone bom e barato existe? Olha esse!", "FONE BOM\nE BARATO?"),
      ("Seu fone vive dando problema? Olha isso.", "TROCA ESSE\nFONE")],
     ["Dica: confira a versão do Bluetooth. Cinco ponto zero ou mais conecta mais rápido e gasta menos bateria.",
      "Dica: veja quantas horas de bateria o fone tem e quantas a mais o estojo carrega."]),
    ("caixa de som,speaker,soundbar,alto-falante,alto falante,caixinha",
     [("Essa caixinha de som está entre as mais vendidas!", "CAIXINHA\nTOP VENDAS")],
     ["Dica: se for usar perto de piscina ou na praia, procure a sigla I P X sete, que indica resistência à água."]),
    ("power bank,powerbank,bateria externa,carregador portatil",
     [("Seu celular nunca mais vai morrer na rua.", "BATERIA\nNUNCA MAIS"),
      ("Isso aqui salva o seu dia quando a bateria acaba.", "SALVA O\nSEU DIA")],
     ["Dica: dez mil miliampères carregam a maioria dos celulares umas duas vezes. Veja também se tem carga rápida.",
      "Dica: para levar no avião, a bateria externa vai na bagagem de mão, nunca na despachada."]),
    ("carregador,fonte,cabo,usb-c,usb c,tipo c,type-c,lightning,magsafe,wireless,sem fio,inducao",
     [("Seu carregador está lento? Olha isso.", "CARREGADOR\nLENTO?"),
      ("Esse acessório faz falta em toda casa.", "TODO MUNDO\nPRECISA")],
     ["Dica: para carga rápida, o carregador e o cabo precisam suportar a mesma potência, em watts.",
      "Dica: prefira cabos com capa trançada, que costumam durar mais no dia a dia."]),
    ("smartwatch,relogio inteligente,smartband,smart band,pulseira inteligente",
     [("Relógio inteligente por esse preço?", "SMARTWATCH\nBARATINHO"),
      ("Olha o que esse relógio faz!", "OLHA O QUE\nELE FAZ")],
     ["Dica: confira se o relógio é compatível com o seu celular e se o aplicativo está em português."]),
    ("mouse,teclado,keyboard,mousepad,mouse pad,gamer,headset gamer",
     [("Seu setup merece esse upgrade.", "UPGRADE\nNO SETUP"),
      ("Quem joga ou trabalha no PC precisa ver isso.", "PARA O\nSEU PC")],
     ["Dica: para trabalhar muitas horas, um mouse ergonômico ajuda a cansar menos o punho.",
      "Dica: teclado mecânico tem switches diferentes. Os azuis fazem clique, os vermelhos são mais silenciosos."]),
    ("suporte,tripe,tripé,stand,suporte de celular,suporte notebook,braco articulado",
     [("Chega de torcicolo! Olha isso.", "CHEGA DE\nTORCICOLO")],
     ["Dica: deixar a tela na altura dos olhos ajuda muito a postura de quem passa horas no computador."]),
    ("ring light,iluminador,microfone,lapela,webcam,camera,gimbal,estabilizador",
     [("Quer gravar vídeos melhores? Começa por aqui.", "VÍDEOS\nMELHORES"),
      ("Esse é o segredo de quem grava conteúdo.", "SEGREDO DOS\nCRIADORES")],
     ["Dica: antes de trocar a câmera, melhore a luz e o áudio. É o que mais muda a qualidade do vídeo.",
      "Dica: microfone de lapela perto da boca capta a voz bem melhor que o microfone do celular."]),
    ("smart,inteligente,wifi,wi-fi,alexa,google home,tomada inteligente,lampada inteligente",
     [("Deixa a sua casa inteligente gastando pouco.", "CASA\nINTELIGENTE")],
     ["Dica: em produtos inteligentes, confira se funcionam com a assistente de voz que você já usa.",
      "Dica: veja se o aparelho é compatível com Wi-Fi de dois ponto quatro gigahertz, o mais comum nesses produtos."]),
    ("led,fita led,cortina de luz,pisca pisca,lampada,luminaria,abajur,neon,projetor,controle remoto",
     [("Esse detalhe deixa o seu quarto outro.", "MUDA O\nSEU QUARTO"),
      ("Iluminação que muda o clima de qualquer cômodo.", "MUDA O\nCLIMA")],
     ["Dica: em iluminação de LED, veja se funciona na tomada, no USB ou com pilha, e se o controle remoto vem junto.",
      "Dica: luz branca fria é boa para trabalhar e estudar. Para relaxar, prefira a luz branca quente."]),
    ("hub,adaptador,pendrive,pen drive,cartao de memoria,ssd,hd externo,leitor",
     [("Pouca entrada USB no notebook? Resolve assim.", "FALTA USB?"),
      ("Esse acessório simples resolve um problemão.", "RESOLVE UM\nPROBLEMÃO")],
     ["Dica: para transferir arquivos rápido, procure USB três ponto zero ou mais, que costuma vir com a ponta azul."]),
    ("controle remoto,controle universal,smart tv,tv box,chromecast,fire stick",
     [("Sua TV pode ficar muito mais esperta.", "TV MAIS\nESPERTA")],
     ["Dica: confira se é compatível com a marca e o modelo da sua TV antes de comprar."]),
    # games vem antes de "capa": capa de controle não é capa de celular
    ("controle,joystick,gamepad,playstation,ps4,ps5,ps3,xbox,nintendo,nintendo switch,dualsense,dualshock,gamer,console",
     [("Gamer, olha esse achado pro seu setup!", "ACHADO\nGAMER"),
      ("Cuide bem do seu controle gastando pouco.", "PROTEJA SEU\nCONTROLE")],
     ["Dica: confira se é compatível com o modelo exato do seu controle ou console antes de comprar."]),
    ("capa celular,capinha,pelicula,iphone,galaxy,xiaomi,redmi,motorola,smartphone",
     [("Proteja o seu celular gastando pouco.", "PROTEJA SEU\nCELULAR")],
     ["Dica: confira o modelo exato do seu celular antes de comprar capa ou película."]),
    ("capa,case,protetor,estojo",
     [("Proteção caprichada gastando pouco.", "PROTEÇÃO\nBARATINHA")],
     ["Dica: confira o modelo exato do seu aparelho antes de comprar a capa."]),
    ("carro,automotivo,veicular,moto,dashcam",
     [("Seu carro merece essa tecnologia.", "TECNOLOGIA\nNO CARRO")],
     ["Dica: suporte veicular firme no painel ajuda a usar o GPS sem tirar a atenção da estrada."]),
]
GANCHOS_GERAIS = [
    ("Gadget barato que vale a pena? Olha esse!", "GADGET QUE\nVALE A PENA"),
    ("Um dos eletrônicos mais vendidos {art} {loja} agora!", "TOP VENDAS\n{LOJA}"),
    ("Para tudo e olha esse achado tech!", "ACHADO\nTECH"),
]
DICAS_GERAIS = [
    "Dica: antes de comprar eletrônico, leia as avaliações com foto e veja a voltagem e a garantia.",
    "Dica: compare as especificações na página do produto, não só a foto do anúncio.",
]

APRESENTA = [
    "Fala, pessoal! Aqui é o Theo, do Tech Tips. Hoje é: {name}.",
    "E aí! Theo aqui, com mais um achado de tecnologia: {name}.",
    "Fala, galera! Theo do Tech Tips. Olha esse aqui: {name}.",
]
CTAS = [
    "O link está na bio. Me segue para ver uma dica de tecnologia todo dia!",
    "Quer o link? Está na bio. E me segue que amanhã tem mais achado tech!",
    "Link na bio! Salva esse vídeo e manda para aquele amigo que ama tecnologia.",
]

STOP = {"para", "com", "de", "do", "da", "e", "o", "a", "em", "novo", "nova", "2024", "2025", "2026",
        "hot", "sale", "new", "free", "shipping", "frete", "grátis", "original"}


def _norm(t):
    from .filtros import _norm as n
    return n(t)


def categoria(titulo: str):
    t = f" {_norm(titulo)} "
    for palavras, ganchos, dicas in CATEGORIAS:
        if any(f" {_norm(w).strip()} " in t for w in palavras.split(",")):
            return ganchos, dicas
    return None, None


def gancho(titulo, preco, rnd, loja="AliExpress"):
    ganchos, _ = categoria(titulo)
    opcoes = ganchos or (GANCHOS_GERAIS + ([("Tecnologia por menos que um lanche!", "MENOS QUE\nUM LANCHE")]
                                           if preco is not None and preco < 30 else []))
    fala, tela = rnd.choice(opcoes)
    art = "da" if loja == "Shopee" else "do"
    return fala.replace("{art}", art).replace("{loja}", loja), tela.replace("{LOJA}", loja.upper())


def short_name(title: str, max_words=6) -> str:
    t = re.sub(r"[\[\(\{].*?[\]\)\}]", " ", title)
    t = re.sub(r"[^\wÀ-ÿ\s\-]", " ", t)
    words = [w for w in t.split() if not w.isdigit()]
    out = []
    for w in words:
        if len(out) >= max_words:
            break
        if out and w.lower() in STOP and len(out) >= 3:
            continue
        out.append(w)
    while out and out[-1].lower() in STOP | {"sem", "por", "e", "ou", "tipo"}:
        out.pop()
    name = " ".join(out).strip()
    # se o nome cortado perdeu para que aparelho o produto serve, acrescenta (ex.: "para PS5")
    alvo = None
    for w in words[len(out):]:
        if _norm(w).strip() in ALVOS:
            alvo = w.upper() if re.match(r"(?i)ps\d|xbox", w) else w
            break
    if alvo and _norm(alvo) not in _norm(name):
        name = f"{name} para {alvo}"
    return name[:1].upper() + name[1:] if name else "Esse gadget"


ALVOS = {"ps3", "ps4", "ps5", "playstation", "xbox", "nintendo", "dualsense", "dualshock",
         "controle", "joystick", "gamepad", "iphone", "galaxy", "airpods", "kindle", "macbook", "notebook", "ipad"}


def brl(v) -> str:
    if v is None:
        return ""
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$\u00a0{s}"


ESCRITA = {"cinco ponto zero": "5.0", "i p x sete": "IPX7", "dez mil miliampères": "10.000 mAh",
           "três ponto zero": "3.0", "dois ponto quatro gigahertz": "2,4 GHz", "em watts": "em watts (W)"}


def texto_escrito(fala: str) -> str:
    """Troca números falados por extenso pela forma escrita, para a legenda."""
    for falado, escrito in ESCRITA.items():
        fala = re.sub(re.escape(falado), escrito, fala, flags=re.I)
    return fala


# Final do vídeo com o número do produto na vitrine
CTAS_NUM = [
    "Compre já! O link está no perfil: é o produto número {num}.",
    "Quer um? Compre já pelo link no perfil, produto número {num}.",
    "Gostou? Compre já: link no perfil, produto número {num}. E me segue!",
]


def build(product: dict, seed=None) -> dict:
    rnd = random.Random(seed or product["id"])
    name = product.get("short_name") or short_name(product["title"])
    price = brl(product.get("price"))
    orig = brl(product.get("original_price"))
    disc = product.get("discount")
    sold = int(product.get("sold") or 0)
    rating = product.get("rating")
    loja = product.get("store", "AliExpress")

    fala_gancho, tela_gancho = gancho(product["title"], product.get("price"), rnd, loja)
    lines = [fala_gancho, rnd.choice(APRESENTA).format(name=name)]
    if price and orig and disc and disc not in ("0", ""):
        lines.append(f"De {orig} por apenas {price}. São {disc} por cento de desconto.")
    elif price:
        lines.append(f"Está saindo por {price}.")
    social = []
    if sold >= 100:
        social.append(f"mais de {sold:,}".replace(",", ".") + " pedidos")
    if rating:
        social.append(f"{rating} por cento de avaliações positivas")
    if social:
        lines.append("Já são " + " e ".join(social) + ".")
    _, dicas = categoria(product["title"])
    dica = rnd.choice(dicas or DICAS_GERAIS)
    lines.append(dica)
    num = product.get("num")
    lines.append(rnd.choice(CTAS_NUM).format(num=num) if num else rnd.choice(CTAS))

    tag_loja = loja.lower()
    tags = ["#techtips", "#tecnologia", "#gadgets", "#achadostech", f"#{tag_loja}", f"#achados{tag_loja}",
            "#dicasdetecnologia", "#publi"]
    dica_legenda = texto_escrito(dica.replace("Dica: ", ""))
    caption = (
        f"⚡ {name}\n"
        + (f"💸 {price}" + (f" (de {orig}, -{disc}%)" if disc and disc != "0" else "") + "\n" if price else "")
        + f"🛒 Loja: {loja}\n"
        + f"💡 Dica do Theo: {dica_legenda}\n"
        + (f"🛒 Compre já: link no perfil, produto nº {num}\n\n" if num else "🔗 Link na bio / comentários\n\n")
        + "Preço e disponibilidade podem mudar no site. Link de afiliado: posso receber comissão.\n"
        f"{NOME} é um personagem criado por IA.\n\n" + " ".join(tags)
    )
    return {"name": name, "lines": lines, "hook_screen": tela_gancho, "caption": caption, "price": price,
            "orig": orig, "disc": disc, "sold": sold, "rating": rating, "store": loja, "persona_nome": NOME,
            "dica": dica, "num": num,
            "cta_screen": f"COMPRE JÁ\nLINK NO PERFIL\nPRODUTO Nº {num}" if num else "LINK NA BIO\nSIGA O THEO"}
