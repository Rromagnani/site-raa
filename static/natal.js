/* Vídeo de Natal 2026 — "O processo do Papai Noel".
   Liga sozinho em 15/12/2026 às 9h (Brasília) e desliga depois de 05/01/2027.
   Para testar antes da data: abrir o site com ?natal=1 no endereço.
   Depois da campanha, pode ser apagado junto com as linhas <script src="...natal.js"> dos templates. */
(function () {
  var INICIO = Date.parse("2026-12-15T09:00:00-03:00");
  var FIM = Date.parse("2027-01-06T00:00:00-03:00");
  var agora = Date.now();
  if (!/[?&]natal=1/.test(location.search) && (agora < INICIO || agora >= FIM)) return;

  var VIDEO = "pfiLBrSL44A";
  var raiz = document.currentScript && document.currentScript.src.replace(/natal\.js.*$/, "") || "/";
  var capa = raiz + "img/natal-2026.webp";
  var inicial = !!document.getElementById("top") && !!document.querySelector("section.hero");

  var css = document.createElement("style");
  css.textContent = [
    ".natal-faixa{display:flex;align-items:center;justify-content:center;gap:10px;background:#7d1d1d;color:#fff;font:500 .86rem/1.3 Inter,system-ui,sans-serif;padding:8px 44px 8px 16px;cursor:pointer;position:relative;text-align:center}",
    ".natal-faixa:hover{background:#8f2323}",
    ".natal-faixa b{font-weight:600}",
    ".natal-faixa .nf-play{background:#C9A46A;color:#0E1B2C;border-radius:99px;padding:3px 11px;font-weight:600;white-space:nowrap}",
    ".natal-faixa .nf-x{position:absolute;right:10px;top:50%;transform:translateY(-50%);background:none;border:0;color:#fff;opacity:.75;font-size:1.25rem;cursor:pointer;padding:4px 8px;line-height:1}",
    ".natal-faixa .nf-x:hover{opacity:1}",
    ".natal-faixa .nf-curto{display:none}",
    "@media(max-width:1000px){.natal-faixa .nf-longo{display:none}.natal-faixa .nf-curto{display:inline}}",
    ".natal-baixo{position:fixed;left:0;right:0;bottom:0;z-index:60;box-shadow:0 -6px 20px rgba(0,0,0,.25)}",
    "body.natal-on .menu{top:calc(108px + var(--natal-h,0px))}",
    "body.natal-on .hero-body{padding-top:calc(150px + var(--natal-h,0px))}",
    "@media(max-width:760px){body.natal-on .hero-body{padding-top:calc(130px + var(--natal-h,0px))}}",
    "html.natal-on{scroll-padding-top:calc(110px + var(--natal-h,0px))}",
    ".natal-bloco{background:linear-gradient(180deg,#0E1B2C,#16263B);color:#EDE7DC;padding:64px 20px}",
    ".natal-bloco .nb-in{max-width:1100px;margin:0 auto;display:grid;grid-template-columns:1.1fr 1fr;gap:40px;align-items:center}",
    ".natal-bloco .nb-eyebrow{color:#C9A46A;text-transform:uppercase;letter-spacing:.14em;font-size:.78rem;font-weight:600}",
    ".natal-bloco h2{font-family:Fraunces,Georgia,serif;font-weight:600;font-size:clamp(1.7rem,3.4vw,2.5rem);margin:.35em 0 .5em;color:#fff}",
    ".natal-bloco p{color:#A9B2C0;line-height:1.65;margin:0 0 1.4em}",
    ".natal-bloco .btn-natal{display:inline-flex;align-items:center;gap:10px;background:#C9A46A;color:#0E1B2C;border:0;border-radius:99px;padding:13px 24px;font:600 .95rem Inter,system-ui,sans-serif;cursor:pointer}",
    ".natal-bloco .btn-natal:hover{background:#d8b57c}",
    ".natal-thumb{position:relative;display:block;border:0;padding:0;background:#000;border-radius:14px;overflow:hidden;cursor:pointer;aspect-ratio:16/9;width:100%;box-shadow:0 20px 50px rgba(0,0,0,.4)}",
    ".natal-thumb img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .4s}",
    ".natal-thumb:hover img{transform:scale(1.03)}",
    ".natal-thumb .nt-pl{position:absolute;inset:0;margin:auto;width:76px;height:76px;border-radius:50%;background:rgba(125,29,29,.92);display:flex;align-items:center;justify-content:center;box-shadow:0 8px 24px rgba(0,0,0,.4)}",
    "@media(max-width:820px){.natal-bloco{padding:44px 16px}.natal-bloco .nb-in{grid-template-columns:1fr;gap:24px}.natal-bloco .nb-txt{order:2}}",
    ".natal-modal{position:fixed;inset:0;z-index:1000;background:rgba(5,10,18,.86);display:flex;align-items:center;justify-content:center;padding:20px}",
    ".natal-modal .box{position:relative;width:min(960px,100%);aspect-ratio:16/9;background:#000;border-radius:12px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.6)}",
    ".natal-modal iframe{width:100%;height:100%;border:0;display:block}",
    ".natal-modal .fechar{position:absolute;top:14px;right:18px;background:none;border:0;color:#fff;font-size:2rem;cursor:pointer;line-height:1}"
  ].join("\n");
  document.head.appendChild(css);

  function abrir() {
    var m = document.createElement("div");
    m.className = "natal-modal";
    m.setAttribute("role", "dialog");
    m.setAttribute("aria-label", "Vídeo de Natal da Romagnani Advogados");
    m.innerHTML = '<button class="fechar" aria-label="Fechar">×</button><div class="box"><iframe src="https://www.youtube-nocookie.com/embed/' + VIDEO +
      '?autoplay=1&rel=0" title="O processo do Papai Noel — Romagnani Advogados Associados" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>';
    function fechar() { m.remove(); document.removeEventListener("keydown", esc); }
    function esc(e) { if (e.key === "Escape") fechar(); }
    m.addEventListener("click", function (e) { if (e.target === m || e.target.className === "fechar") fechar(); });
    document.addEventListener("keydown", esc);
    document.body.appendChild(m);
  }
  window.natalAbrirVideo = abrir;

  // Faixa: no topo da página inicial (dentro do cabeçalho fixo); no rodapé das demais páginas.
  if (sessionStorage.getItem("natalFaixaFechada") !== "1") {
    var f = document.createElement("div");
    f.className = "natal-faixa";
    f.setAttribute("role", "button");
    f.setAttribute("tabindex", "0");
    f.innerHTML = '<span>🎄</span><span class="nf-longo"><b>O processo do Papai Noel:</b> nosso desenho de Natal, dublado pela própria equipe, com uma mensagem de fim de ano e o aviso do recesso</span>' +
      '<span class="nf-curto"><b>Nosso desenho de Natal</b>, dublado pela equipe</span><span class="nf-play">Assista ▶</span>' +
      '<button class="nf-x" aria-label="Fechar aviso">×</button>';
    f.addEventListener("click", function (e) {
      if (e.target.className === "nf-x") {
        f.remove(); sessionStorage.setItem("natalFaixaFechada", "1");
        document.documentElement.style.setProperty("--natal-h", "0px");
        return;
      }
      abrir();
    });
    f.addEventListener("keydown", function (e) { if (e.key === "Enter") abrir(); });
    if (inicial) {
      var h = document.getElementById("top");
      h.insertBefore(f, h.firstChild);
      document.body.classList.add("natal-on");
      document.documentElement.classList.add("natal-on");
      var mede = function () { document.documentElement.style.setProperty("--natal-h", f.isConnected ? f.offsetHeight + "px" : "0px"); };
      mede(); window.addEventListener("resize", mede);
    } else {
      f.classList.add("natal-baixo");
      document.body.appendChild(f);
      document.body.style.paddingBottom = "52px";
    }
  }

  // Bloco na página inicial, logo depois da apresentação.
  if (inicial) {
    var s = document.createElement("section");
    s.className = "natal-bloco";
    s.id = "natal";
    s.innerHTML = '<div class="nb-in"><div class="nb-txt"><div class="nb-eyebrow">Mensagem de fim de ano</div>' +
      '<h2>O processo do Papai Noel</h2>' +
      '<p>Neste Natal, a equipe da Romagnani trocou as petições pelo microfone: fizemos um desenho animado, dublado por nós mesmos, com uma mensagem de fim de ano para clientes e amigos e, no final, o aviso do nosso recesso. Aperte o play e boas festas!</p>' +
      '<button class="btn-natal" type="button">▶ Assistir ao vídeo</button></div>' +
      '<button class="natal-thumb" type="button" aria-label="Assistir ao vídeo de Natal"><img src="' + capa + '" alt="Desenho animado: Papai Noel no escritório da Romagnani Advogados Associados" loading="lazy">' +
      '<span class="nt-pl"><svg width="30" height="30" viewBox="0 0 24 24" fill="#fff"><path d="M8 5v14l11-7z"/></svg></span></button></div>';
    s.querySelector(".btn-natal").addEventListener("click", abrir);
    s.querySelector(".natal-thumb").addEventListener("click", abrir);
    var hero = document.querySelector("section.hero");
    hero.parentNode.insertBefore(s, hero.nextSibling);
  }
})();
