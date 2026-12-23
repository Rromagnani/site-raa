#!/usr/bin/env python3
"""Gera o site www.raa.com.br em ./public.

Busca notícias jurídicas (Google Notícias, filtrado por fontes confiáveis) e
vídeos (canais do STF e do STJ), e monta as páginas a partir de
templates/. Só usa a biblioteca padrão do Python — roda em qualquer lugar,
inclusive no GitHub Actions, sem instalar nada.
"""
import datetime as dt
import email.utils
import html
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "public"
UA = "Mozilla/5.0 (compatible; RAA-site-bot/1.0; +https://www.raa.com.br)"

FONTES = "(site:migalhas.com.br OR site:conjur.com.br OR site:jota.info OR site:stj.jus.br OR site:stf.jus.br OR site:tst.jus.br OR site:cnj.jus.br)"

AREAS = [
    ("tributario", "Tributário", "(tributário OR tributária OR ICMS OR PIS OR Cofins OR IBS OR CBS OR Receita Federal OR execução fiscal)"),
    ("trabalhista", "Trabalhista", "(trabalhista OR TST OR empregado OR empregador OR CLT)"),
    ("civil", "Civil e Empresarial", "(STJ contrato OR responsabilidade civil OR recuperação judicial OR societário OR empresarial)"),
    ("imobiliario", "Imobiliário", "(imóvel OR imobiliário OR locação OR usucapião OR condomínio OR ITBI)"),
    ("familia", "Família e Sucessões", "(família OR divórcio OR inventário OR herança OR pensão alimentícia OR partilha OR guarda)"),
]

CANAIS = [
    ("UCETskzV5b4--3Qu1l0R6wug", "Romagnani Advogados", 6),
    ("UCsW4QSB1USsu9ouuFUWe4Iw", "STF", 6),
    ("UCfO_b7sApXI23VnsljvSAJg", "STJ", 6),
]

# Vídeos do escritório: só os publicados a partir desta data, menos os substituídos por versão mais nova.
PROPRIOS_DESDE = "2026-12-01"
PROPRIOS_FORA = {"S4fC9CoBWGU", "05ZfhDG-S1g"}

# Classificação pelo TÍTULO (o Google casa termos no corpo e mistura as áreas).
# A ordem importa: a primeira área que casar fica com a notícia.
# "fora" = direito do consumidor, que o site não publica (decisão do Roberto, 23/12/2026). As regras ficam aqui para a
# notícia ser descartada, em vez de cair em outra área. Vêm depois de tributário e trabalhista porque "consumidor" e
# "plano de saúde" também aparecem em notícias dessas áreas (ex.: ICMS ao consumidor final, plano de saúde do empregado).
REGRAS = [
    ("tributario", r"tribut|icms|\biss\b|\bpis\b|cofins|\bibs\b|\bcbs\b|\bipi\b|irpj|csll|itbi|itcmd|iptu|receita federal|\bfisco|fiscal|imposto|split payment|carf|\bctn\b|contribuinte|\btaxas?\b|pgfn|d[ií]vida ativa|simples nacional"),
    ("trabalhista", r"\btst\b|\btrt|trabalh|empregad|emprego|\bclt\b|demiss|dispensad|rescis|sindica|jornada|horas? extras?|fgts|periculosidade|insalubridade|aprendiz|ass[eé]dio moral|terceiriza"),
    ("fora", r"consumidor|consumerista|rela[cç][aã]o de consumo|\bcdc\b|planos? de sa[uú]de|operadora de sa[uú]de|procon\b|companhias? a[eé]reas?|empresas? a[eé]reas?|\bvoos?\b|passageir|superendivid|plataforma de hospedagem|airbnb|ag[eê]ncias? de (viage|turismo)|e-commerce|propaganda enganosa|fraude banc|cobran[cç]a indevida|\bbancos?\b.*\bclientes?\b|\bclientes?\b.*\bbancos?\b"),
    ("familia", r"div[oó]rcio|uni[aã]o est[aá]vel|invent[aá]rio|heran[cç]a|herdeir|partilha|pens[aã]o aliment|guarda d|c[oô]njuge|casamento|testamento|sucess[aãó]|ado[cç][aã]o|paternidade|filiação|\bm[aã]e\b|\bpai\b|\bfilh[oa]s?\b"),
    ("imobiliario", r"im[oó]ve|imobili|loca[cç][aã]o|locat[aá]ri|aluguel|usucapi[aã]o|condom[ií]n|incorporador|registro de im|fundi[aá]ri|despejo|aliena[cç][aã]o fiduci|\bterreno"),
    ("fora", r"negativa[cç]|indenizar[aá]|\bgolpe|\bpix\b|\boferta"),
    ("civil", r"\bstj\b|contrat|responsabilidade civil|recupera[cç][aã]o judicial|fal[eê]ncia|societ[aá]r|\bs[oó]cios?\b|empresa|execu[cç][aã]o|coisa julgada|credor|d[ií]vida|arbitra|danos? mora|indeniza|repetitivo|cpc\b|processo civil"),
]
REGRAS = [(a, re.compile(r, re.I)) for a, r in REGRAS]
# Fora do foco do escritório ou sem valor como notícia.
FORA = re.compile(r"pris[aã]o|\bpres[oa]\b|pena de|homic|crime|criminal|pol[ií]cia|elei[cç]|eleitoral|\blula\b|bolsonaro|impeachment|intranet|edi[cç][oõ]es|\bpauta\b|podcast|lan[cç]a (obra|livro|guia)|inscri[cç][oõ]es|assessora|pr[eê]mio|f[oó]rum|webinar|evento|^arquivos? |p[aá]gina \d|\bjota principal\b|morta\b|morto\b|estelionato|prisional|terras raras|confira a programa|^banca |defende redes|encontro (no|debate)", re.I)


def classificar(titulo):
    if len(titulo) < 30 or titulo.upper() == titulo or FORA.search(titulo):
        return None
    area = next((a for a, r in REGRAS if r.search(titulo)), None)
    return None if area == "fora" else area


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def google_news(consulta, janela):
    q = urllib.parse.quote(f"{FONTES} {consulta} when:{janela}")
    url = f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    raiz = ET.fromstring(baixar(url))
    itens = []
    for it in raiz.iter("item"):
        titulo = (it.findtext("title") or "").strip()
        fonte = (it.findtext("source") or "").strip()
        if fonte and titulo.endswith(" - " + fonte):
            titulo = titulo[: -len(fonte) - 3]
        titulo = re.sub(r"\s+-\s+(Migalhas|Consultor Jurídico|JOTA Info|STJ|STF|TST)$", "", titulo)
        if not titulo:
            continue
        data = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
        itens.append({"titulo": titulo, "link": it.findtext("link"), "fonte": fonte,
                      "data": data.astimezone(dt.timezone.utc).isoformat()})
    return itens


def noticias():
    consultas = [c for _, _, c in AREAS] + ["(STJ OR TST OR STF) decide", "(STJ OR TST) tese OR repetitivo"]
    pool = []
    for c in consultas:
        try:
            pool += google_news(c, "3d")
        except Exception as e:  # uma consulta falhar não derruba o site
            print(f"[aviso] notícias '{c[:30]}': {e}", file=sys.stderr)
    pool.sort(key=lambda x: x["data"], reverse=True)
    vistos, por_area, saida = set(), {}, []
    for it in pool:
        chave = re.sub(r"\W+", "", it["titulo"].lower())[:60]
        area = classificar(it["titulo"])
        if not area or chave in vistos or por_area.get(area, 0) >= 9:
            continue
        vistos.add(chave)
        por_area[area] = por_area.get(area, 0) + 1
        saida.append({**it, "area": area})
    return saida


def _iso(d):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d or "")
    return m and sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1)))


def _player(video_id, cliente, versao):
    corpo = json.dumps({"videoId": video_id, "context": {"client": {
        "clientName": cliente, "clientVersion": versao, "hl": "pt", "gl": "BR"}}}).encode()
    req = urllib.request.Request("https://www.youtube.com/youtubei/v1/player?prettyPrint=false", data=corpo,
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("videoDetails", {}).get("lengthSeconds")


CACHE_VIDEOS = ROOT / "content/videos_duracao.json"
_cache = json.loads(CACHE_VIDEOS.read_text()) if CACHE_VIDEOS.exists() else {}


def duracao(video_id):
    """Duração em segundos (0 = ao vivo/agendado; None = não foi possível ler).

    O YouTube às vezes entrega a servidores uma página sem dados do vídeo; por isso
    há mais de um caminho de consulta.
    """
    pagina = lambda: baixar(f"https://www.youtube.com/watch?v={video_id}").decode("utf-8", "ignore")
    tentativas = [
        ("página", lambda: re.search(r'"lengthSeconds":"(\d+)"', pagina()).group(1)),
        ("web", lambda: _player(video_id, "WEB", "2.20250925.01.00")),
        ("mweb", lambda: _player(video_id, "MWEB", "2.20250925.01.00")),
        ("ios", lambda: _player(video_id, "IOS", "20.10.4")),
        ("meta", lambda: _iso(re.search(r'itemprop="duration" content="([^"]+)"', pagina()).group(1))),
    ]
    # Durações já conhecidas ficam guardadas: o YouTube bloqueia essas consultas a partir
    # dos servidores do GitHub, então o arquivo é alimentado quando o site é gerado neste
    # computador. Transmissões (0 s) são consultadas de novo, pois mudam depois de gravadas.
    if _cache.get(video_id):
        return _cache[video_id]
    for nome, f in tentativas:
        try:
            v = f()
            if v is not None:
                _cache[video_id] = int(v)
                return int(v)
        except Exception:
            continue
    print(f"[aviso] duração desconhecida de {video_id}; vídeo fica de fora", file=sys.stderr)
    return None


def videos():
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    saida = []
    for cid, nome, limite in CANAIS:
        try:
            raiz = ET.fromstring(baixar(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
        except Exception as e:
            print(f"[aviso] vídeos de {nome}: {e}", file=sys.stderr)
            continue
        n = 0
        for en in raiz.findall("a:entry", ns):
            vid = en.findtext("yt:videoId", namespaces=ns)
            titulo = en.findtext("a:title", namespaces=ns) or ""
            proprio = nome.startswith("Romagnani")
            if proprio:
                data = en.findtext("a:published", namespaces=ns) or ""
                link = en.find("a:link", ns)
                if data < PROPRIOS_DESDE or vid in PROPRIOS_FORA or "/shorts/" in (link.get("href") if link is not None else ""):
                    continue
                titulo = re.sub(r"\s{2,}", " · ", re.sub(r"\s*\bFINAL YouTube$", "", titulo.strip()))
            elif FORA.search(titulo):
                continue
            # Fora: chamadas curtas/Shorts, transmissões ao vivo e sessões de várias horas.
            seg = duracao(vid)
            if seg is None and proprio:
                seg = 0  # vídeo nosso entra mesmo sem a duração, que o YouTube nega aos servidores do GitHub
            elif seg is None or not 60 <= seg <= 90 * 60:
                continue
            saida.append({"id": vid, "titulo": titulo, "duracao": seg,
                          "data": en.findtext("a:published", namespaces=ns),
                          "canal": nome, "proprio": proprio})
            n += 1
            if n == limite:
                break
    CACHE_VIDEOS.write_text(json.dumps(_cache, indent=1, sort_keys=True) + "\n")
    return saida


META = re.compile(r"^(Resumo|Área|Capa):\s*(.+)$")
IMG = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)$")


def caminho_img(nome):
    """'foto.webp' → img/newsletter/foto.webp; 'fotos/x.webp' → img/fotos/x.webp."""
    return nome if nome.startswith("http") else "img/" + (nome if "/" in nome else f"newsletter/{nome}")


def newsletters():
    """Arquivos em content/newsletter/AAAA-MM-DD.md (ou .txt, formato antigo).

    1ª linha: título (com ou sem '# '). Logo abaixo, opcionais: 'Resumo:', 'Área:', 'Capa:'.
    No texto (.md): '## subtítulo', '- item', '> destaque', '![legenda](foto.webp)',
    **negrito** e [link](https://...).
    """
    lista = []
    for f in sorted((ROOT / "content/newsletter").glob("*.*"), reverse=True):
        if f.suffix not in (".md", ".txt"):
            continue
        linhas = f.read_text(encoding="utf-8").strip().splitlines()
        titulo, meta, corpo = linhas[0].lstrip("# ").strip(), {}, []
        for l in linhas[1:]:
            m = META.match(l.strip())
            if m and not corpo:
                meta[m.group(1)] = m.group(2).strip()
            elif l.strip() or f.suffix == ".md":
                corpo.append(l)
        imgs = [IMG.match(l.strip()) for l in corpo]
        capa = meta.get("Capa") or next((m.group(2) for m in imgs if m), "fotos/escritorio-3.webp")
        # a primeira foto do texto vira a capa; não repete logo abaixo dela
        primeira = next((i for i, l in enumerate(corpo) if l.strip()), None)
        if primeira is not None and imgs[primeira] and imgs[primeira].group(2) == capa:
            del corpo[primeira]
        texto = [l for l in corpo if l.strip() and not IMG.match(l.strip()) and not l.startswith(("#", "- ", ">"))]
        resumo = meta.get("Resumo") or next((l for l in texto if len(l) > 90), texto[0] if texto else "")
        resumo = re.sub(r"\*\*|\[|\]\([^)]*\)", "", resumo)
        palavras = sum(len(l.split()) for l in corpo)
        lista.append({"slug": f.stem, "titulo": titulo, "corpo": corpo, "md": f.suffix == ".md",
                      "area": meta.get("Área", ""), "capa": caminho_img(capa),
                      "minutos": max(1, round(palavras / 200)),
                      "resumo": resumo[:220] + ("…" if len(resumo) > 220 else "")})
    return lista


def inline(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    return t


def md_html(linhas):
    """Markdown simples → HTML (só o que as newsletters usam)."""
    partes, lista = [], []
    def fecha_lista():
        if lista:
            partes.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in lista) + "</ul>")
            lista.clear()
    for l in linhas:
        l = l.strip()
        m = IMG.match(l)
        if l.startswith("- "):
            lista.append(l[2:]); continue
        fecha_lista()
        if not l:
            continue
        if m:
            partes.append(f'<figure><img src="../{caminho_img(m.group(2))}" alt="{html.escape(m.group(1))}" loading="lazy"></figure>')
        elif l.startswith("## "):
            partes.append(f"<h2>{inline(l[3:])}</h2>")
        elif l.startswith("> "):
            partes.append(f"<blockquote>{inline(l[2:])}</blockquote>")
        else:
            partes.append(f"<p>{inline(l)}</p>")
    fecha_lista()
    return "\n".join(partes)


def corpo_html(linhas):
    """Formato antigo (.txt): heurística de subtítulos."""
    partes = []
    for l in linhas:
        e = html.escape(l)
        e = re.sub(r"(https?://\S+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', e)
        if re.match(r"^\d+(\.\d+)*[\.\)]\s", l) and len(l) < 120:
            partes.append(f"<h2>{e}</h2>")
        elif len(l) < 70 and l.endswith(":"):
            partes.append(f"<h3>{e}</h3>")
        else:
            partes.append(f"<p>{e}</p>")
    return "\n".join(partes)


SITE = "https://www.raa.com.br"


def imagem_email(caminho):
    """Endereço absoluto da foto para o e-mail. O Outlook não mostra WebP: com o Pillow instalado
    (GitHub Actions), gera uma cópia JPG de 1200 px em img/email/; sem ele, usa a própria WebP."""
    if caminho.startswith("http"):
        return caminho
    origem = OUT / caminho
    try:
        from PIL import Image
        destino = OUT / "img/email" / (Path(caminho).stem + ".jpg")
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists():
            with Image.open(origem) as im:
                im = im.convert("RGB")
                im.thumbnail((1200, 1200))
                im.save(destino, "JPEG", quality=82, optimize=True, progressive=True)
        return f"{SITE}/img/email/{destino.name}"
    except Exception:  # sem Pillow ou foto ausente
        return f"{SITE}/{caminho}"


def edicoes_email(nls, quantas=6):
    """newsletter/edicoes.json: as últimas edições com o texto completo, lido pelo sistema
    (sistema.raa.com.br), que envia cada edição nova por e-mail para a lista de contatos.
    O texto vai no mesmo Markdown simples dos arquivos, com as fotos em endereço absoluto."""
    saida = []
    for n in [n for n in nls if n["md"]][:quantas]:
        corpo = []
        for l in n["corpo"]:
            m = IMG.match(l.strip())
            corpo.append(f"![{m.group(1)}]({imagem_email(caminho_img(m.group(2)))})" if m else l.rstrip())
        saida.append({
            "slug": n["slug"], "titulo": n["titulo"], "resumo": n["resumo"], "area": n["area"],
            "minutos": n["minutos"], "data": data_br(n["slug"]),
            "url": f"{SITE}/newsletter/{n['slug']}.html",
            "capa": imagem_email(n["capa"]),
            "corpo": "\n".join(corpo).strip(),
        })
    return {"gerado": dt.datetime.now(dt.timezone.utc).isoformat(), "edicoes": saida}


def data_br(slug):
    a, m, d = slug.split("-")
    meses = "jan fev mar abr mai jun jul ago set out nov dez".split()
    return f"{int(d)} {meses[int(m) - 1]} {a}"


# Índices do Banco Central para o simulador trabalhista (correção e juros, ADC 58 e Lei 14.905/2024).
# Guardados em content/indices_bcb.json: se a API estiver fora do ar, usa a última cópia.
SERIES_BCB = {"ipca": 433, "ipcae": 10764, "selic": 4390}
CACHE_INDICES = ROOT / "content/indices_bcb.json"


def indices():
    dados = json.loads(CACHE_INDICES.read_text()) if CACHE_INDICES.exists() else {}
    novos = {}
    try:
        for nome, cod in SERIES_BCB.items():
            url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{cod}/dados?formato=json&dataInicial=01/01/2010"
            serie = json.loads(baixar(url))
            novos[nome] = {f"{d['data'][6:]}-{d['data'][3:5]}": float(d["valor"]) for d in serie}
        if all(len(v) > 100 for v in novos.values()):
            dados = novos | {"atualizado": dt.date.today().isoformat()}
            CACHE_INDICES.write_text(json.dumps(dados, separators=(",", ":")), encoding="utf-8")
    except Exception as e:
        print(f"[aviso] índices do Banco Central indisponíveis ({e}); usando a cópia guardada", file=sys.stderr)
    return dados


def texto_puro(h):
    """HTML → texto corrido, sem estilos, scripts, cabeçalho e rodapé."""
    h = re.sub(r"(?s)<(script|style|head|footer|svg)\b.*?</\1>|<!--.*?-->", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def indice_busca(news, vids, nls):
    """busca.json: tudo o que a página /busca/ pesquisa (newsletters com o texto completo, notícias no ar,
    vídeos, calculadoras, páginas e áreas de atuação). Página nova em static/ entra sozinha."""
    nome_area = {s: n for s, n, _ in AREAS}
    itens = [{"tipo": "newsletter", "url": f"newsletter/{n['slug']}.html", "titulo": n["titulo"], "resumo": n["resumo"],
              "extra": n["area"], "data": n["slug"],
              "texto": texto_puro(md_html(n["corpo"]) if n["md"] else corpo_html(n["corpo"]))} for n in nls]
    itens += [{"tipo": "noticia", "url": n["link"], "titulo": n["titulo"], "extra": f"{nome_area[n['area']]} · {n['fonte']}",
               "data": n["data"]} for n in news]
    itens += [{"tipo": "video", "url": f"https://www.youtube.com/watch?v={v['id']}", "titulo": v["titulo"], "extra": v["canal"],
               "data": v["data"]} for v in vids]
    for f in sorted((ROOT / "static").rglob("*.html")):
        rel = f.relative_to(ROOT / "static").as_posix()
        if rel.startswith(("busca/", "site-raa/", "utilitarios/_t-")) or rel == "404.html":
            continue
        t = f.read_text(encoding="utf-8")
        desc = re.search(r'name="description" content="([^"]*)', t)
        itens.append({"tipo": "calculadora" if rel.startswith("utilitarios/") else "pagina",
                      "url": rel[:-len("index.html")] if rel.endswith("index.html") else rel,
                      "titulo": html.unescape(re.search(r"<title>([^<]*)", t).group(1)).split(" — ")[0],
                      "resumo": html.unescape(desc.group(1)) if desc else "", "texto": texto_puro(re.sub(r'(?s)<div class="bar">.*?</div>', " ", t))})
    # Áreas de atuação e contatos: a mesma lista do llms.txt.
    guia = (ROOT / "static/llms.txt").read_text(encoding="utf-8")
    areas = guia.split("## Áreas de atuação")[1].split("\n## ")[0]
    itens += [{"tipo": "pagina", "url": "#areas", "titulo": t, "resumo": d, "extra": "Áreas de atuação"}
              for t, d in re.findall(r"(?m)^- ([^:]+): (.+)$", areas)]
    itens.append({"tipo": "pagina", "url": "#contato", "titulo": "Contato: telefone, WhatsApp, e-mail e endereço",
                  "resumo": re.search(r"(?m)^Contato: (.+)$", guia).group(1),
                  "texto": re.search(r"(?m)^> (.+)$", guia).group(1)})
    return itens


SITE = "https://www.raa.com.br"
AUTOR = {"@type": "Person", "name": "Roberto Romagnani", "jobTitle": "Advogado", "identifier": "OAB/SP 122.034",
         "worksFor": {"@type": "LegalService", "name": "Romagnani Advogados Associados", "url": SITE}}


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    (OUT / "utilitarios/indices.js").write_text(
        "// Índices do Banco Central (% ao mês), gerados por build.py.\nconst INDICES = " + json.dumps(indices(), separators=(",", ":")) + ";\n",
        encoding="utf-8")

    agora = dt.datetime.now(dt.timezone.utc)
    news, vids, nls = noticias(), videos(), newsletters()
    print(f"{len(news)} notícias, {len(vids)} vídeos, {len(nls)} newsletters")
    if len(news) < 10:  # fontes fora do ar: falha de propósito e o site anterior continua no ar
        sys.exit("Poucas notícias obtidas — publicação cancelada.")

    dados = {
        "atualizado": agora.isoformat(),
        "areas": [{"slug": s, "nome": n} for s, n, _ in AREAS],
        "noticias": news,
        "videos": vids,
        # Regras dos vídeos do escritório, usadas também pela página ao incluir na hora os recém-publicados.
        "videosProprios": {"canal": CANAIS[0][1], "desde": PROPRIOS_DESDE, "fora": sorted(PROPRIOS_FORA)},
        "newsletters": [{k: v for k, v in n.items() if k not in ("corpo", "md")} | {"data": data_br(n["slug"])} for n in nls],
    }
    js = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    (OUT / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")

    (OUT / "busca.json").write_text(json.dumps(indice_busca(news, vids, nls), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    tpl = (ROOT / "templates/index.html").read_text(encoding="utf-8")
    (OUT / "index.html").write_text(tpl.replace("/*__DADOS__*/null", js), encoding="utf-8")

    tpl_nl = (ROOT / "templates/newsletter.html").read_text(encoding="utf-8")
    (OUT / "newsletter").mkdir()
    for i, n in enumerate(nls):
        url = f"{SITE}/newsletter/{n['slug']}.html"
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": n["titulo"], "description": n["resumo"],
              "datePublished": n["slug"], "image": f"{SITE}/{n['capa']}", "mainEntityOfPage": url, "inLanguage": "pt-BR",
              "author": AUTOR, "publisher": {"@type": "LegalService", "name": "Romagnani Advogados Associados", "url": SITE,
                                             "logo": f"{SITE}/img/brasao.webp"}}
        outras = "".join(f'<a href="{o["slug"]}.html"><small>{data_br(o["slug"])}</small>{html.escape(o["titulo"])}</a>'
                         for o in (nls[:i] + nls[i + 1:])[:3])
        pagina = (tpl_nl.replace("{{url}}", url)
                  .replace("{{jsonld}}", json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))
                  .replace("{{outras}}", outras)
                  .replace("{{titulo}}", html.escape(n["titulo"]))
                  .replace("{{data}}", data_br(n["slug"]))
                  .replace("{{resumo}}", html.escape(n["resumo"]))
                  .replace("{{capa}}", "../" + n["capa"])
                  .replace("{{area}}", html.escape(n["area"] or "Newsletter"))
                  .replace("{{minutos}}", str(n["minutos"]))
                  .replace("{{corpo}}", md_html(n["corpo"]) if n["md"] else corpo_html(n["corpo"])))
        (OUT / "newsletter" / f"{n['slug']}.html").write_text(pagina, encoding="utf-8")

    # Arquivo da newsletter: todas as edições com links comuns (o Google não depende do JavaScript da inicial).
    por_ano = {}
    for n in nls:
        por_ano.setdefault(n["slug"][:4], []).append(n)
    ed = lambda n: (f'<a class="ed" href="{n["slug"]}.html"><img src="../{n["capa"]}" alt="" loading="lazy" width="160" height="100">'
                    f'<span><small>{data_br(n["slug"])}{" · " + html.escape(n["area"]) if n["area"] else ""}</small>'
                    f'<b>{html.escape(n["titulo"])}</b>{html.escape(n["resumo"])}</span></a>')
    itens = "".join(f'<h2 class="ano">{ano}</h2>' + "".join(map(ed, lista)) for ano, lista in por_ano.items())
    (OUT / "newsletter" / "index.html").write_text(
        (ROOT / "templates/arquivo.html").read_text(encoding="utf-8").replace("{{itens}}", itens).replace("{{total}}", str(len(nls))),
        encoding="utf-8")

    (OUT / "newsletter" / "edicoes.json").write_text(
        json.dumps(edicoes_email(nls), ensure_ascii=False, indent=1), encoding="utf-8")

    urls = ["https://www.raa.com.br/", "https://www.raa.com.br/newsletter/"] + [f"https://www.raa.com.br/newsletter/{n['slug']}.html" for n in nls]
    urls += ["https://www.raa.com.br/agendar/", "https://www.raa.com.br/orcamento/", "https://www.raa.com.br/diagnostico-fiscal/"]
    urls += ["https://www.raa.com.br/utilitarios/"] + [
        f"https://www.raa.com.br/utilitarios/{f.name}" for f in sorted((ROOT / "static/utilitarios").glob("*.html")) if f.name != "index.html"]
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")

    # Endereço oficial (canonical) em todas as páginas que ainda não o declaram.
    for f in OUT.rglob("*.html"):
        rel = f.relative_to(OUT).as_posix()
        if rel in ("404.html",) or rel.startswith("utilitarios/_t-"):
            continue
        t = f.read_text(encoding="utf-8")
        if 'rel="canonical"' in t:
            continue
        url = f"{SITE}/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
        t = t.replace("</head>", f'<link rel="canonical" href="{url}">\n</head>', 1)
        f.write_text(t, encoding="utf-8")


if __name__ == "__main__":
    main()
