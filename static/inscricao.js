/* Inscrição na newsletter por e-mail (www.raa.com.br).
   Coloca o quadro de inscrição em cada elemento com o atributo data-inscricao e mostra o aviso de
   confirmação quando a pessoa volta do link do e-mail (?inscricao=confirmada).
   As inscrições vão para o sistema (sistema.raa.com.br/api/site/newsletter), que manda o e-mail de
   confirmação; só quem confirmar passa a receber. */
(function () {
  var API = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) ? "http://localhost:3000" : "https://sistema.raa.com.br";
  var aberto = Date.now();

  var css = ""
    + ".insc{margin-top:40px;border-radius:20px;background:#0E1B2C;color:#EDE7DC;padding:36px 40px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:28px;align-items:center;font-family:Inter,system-ui,sans-serif}"
    + ".insc .ie{font-size:.72rem;letter-spacing:.18em;text-transform:uppercase;color:#C9A46A;font-weight:600}"
    + ".insc h3{font-family:Fraunces,Georgia,serif;font-weight:400;font-size:clamp(1.4rem,2.6vw,1.9rem);line-height:1.2;margin:8px 0 8px;color:#fff}"
    + ".insc p{margin:0;color:rgba(237,231,220,.78);font-size:.95rem;line-height:1.55}"
    + ".insc form{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
    + ".insc input{width:100%;padding:13px 16px;border-radius:999px;border:1px solid rgba(237,231,220,.25);background:rgba(255,255,255,.06);color:#fff;font:inherit;font-size:.95rem}"
    + ".insc input::placeholder{color:rgba(237,231,220,.55)}"
    + ".insc input:focus{outline:2px solid #C9A46A;outline-offset:1px}"
    + ".insc button{grid-column:1/-1;padding:14px;border:0;border-radius:999px;background:#C9A46A;color:#0E1B2C;font:inherit;font-weight:600;font-size:1rem;cursor:pointer}"
    + ".insc button:disabled{opacity:.6;cursor:default}"
    + ".insc .il{grid-column:1/-1;font-size:.78rem;color:rgba(237,231,220,.6)}"
    + ".insc .im{grid-column:1/-1;display:none;padding:12px 16px;border-radius:12px;font-size:.92rem}"
    + ".insc .im.ok{display:block;background:rgba(31,157,85,.18);color:#bfe8cf}"
    + ".insc .im.er{display:block;background:rgba(220,80,60,.18);color:#f6c9c0}"
    + ".insc .isca{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}"
    + ".insc-aviso{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);z-index:9999;width:calc(100% - 32px);max-width:560px;box-sizing:border-box;padding:16px 48px 16px 20px;border-radius:14px;background:#0E1B2C;color:#EDE7DC;box-shadow:0 20px 50px -20px rgba(0,0,0,.5);font:15px/1.5 Inter,system-ui,sans-serif}"
    + ".insc-aviso b{color:#C9A46A}"
    + ".insc-aviso button{position:absolute;right:10px;top:8px;border:0;background:none;color:#EDE7DC;font-size:22px;cursor:pointer}"
    + "@media (max-width:760px){.insc{grid-template-columns:1fr;padding:28px 22px}.insc form{grid-template-columns:1fr}}";
  var st = document.createElement("style");
  st.textContent = css;
  document.head.appendChild(st);

  function quadro(el) {
    el.innerHTML = ""
      + '<div class="insc">'
      + '<div><div class="ie">Newsletter por e-mail</div>'
      + '<h3>Receba o tema da semana no seu e-mail</h3>'
      + '<p>Uma vez por semana, um assunto importante dos tribunais explicado sem juridiquês. Gratuito, e você sai quando quiser.</p></div>'
      + '<form novalidate>'
      + '<input name="nome" autocomplete="name" maxlength="120" placeholder="Seu nome" aria-label="Seu nome">'
      + '<input name="email" type="email" autocomplete="email" maxlength="200" required placeholder="Seu e-mail" aria-label="Seu e-mail">'
      + '<div class="isca" aria-hidden="true"><input name="site" tabindex="-1" autocomplete="off"></div>'
      + '<button type="submit">Quero receber</button>'
      + '<div class="im" role="status"></div>'
      + '<div class="il">Enviaremos um e-mail para você confirmar a inscrição. Seus dados são usados só para a newsletter (LGPD).</div>'
      + "</form></div>";
    var f = el.querySelector("form"), msg = el.querySelector(".im"), bt = f.querySelector("button");
    function aviso(tipo, t) { msg.className = "im " + tipo; msg.textContent = t; }
    f.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var email = f.email.value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(email)) { aviso("er", "Confira o e-mail digitado."); f.email.focus(); return; }
      bt.disabled = true; bt.textContent = "Enviando…"; msg.className = "im";
      fetch(API + "/api/site/newsletter", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ nome: f.nome.value, email: email, site: f.site.value, t: aberto })
      })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          if (!r.ok) throw new Error(r.erro || "");
          if (r.situacao === "ja_inscrito") aviso("ok", "Este e-mail já está inscrito. Você já recebe a newsletter toda semana.");
          else aviso("ok", "Pronto! Enviamos um e-mail para " + email + ". Clique no link de confirmação para começar a receber (veja também a caixa de spam).");
          f.reset();
        })
        .catch(function (e) { aviso("er", e.message || "Não foi possível concluir agora. Tente de novo em instantes."); })
        .then(function () { bt.disabled = false; bt.textContent = "Quero receber"; });
    });
  }

  function retorno() {
    var m = /[?&]inscricao=(confirmada|invalida)/.exec(location.search);
    if (!m) return;
    var d = document.createElement("div");
    d.className = "insc-aviso";
    d.setAttribute("role", "status");
    d.innerHTML = m[1] === "confirmada"
      ? "<b>Inscrição confirmada!</b> A partir da próxima edição, a newsletter chega no seu e-mail toda semana."
      : "<b>Link inválido ou expirado.</b> Faça a inscrição de novo no quadro abaixo.";
    var x = document.createElement("button");
    x.setAttribute("aria-label", "Fechar");
    x.textContent = "×";
    x.onclick = function () { d.remove(); };
    d.appendChild(x);
    document.body.appendChild(d);
    history.replaceState(null, "", location.pathname + location.hash);
  }

  function iniciar() {
    document.querySelectorAll("[data-inscricao]").forEach(quadro);
    retorno();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
