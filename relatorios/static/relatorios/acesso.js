/* Tela de entrar: abertura com a logo sendo desenhada (~15 s), botão de ver senha e estado de envio.
   Carregado no <head> para esconder o conteúdo antes da primeira pintura. Sem este arquivo a tela
   aparece inteira e funciona normalmente. */
(function () {
  "use strict";

  var raiz = document.documentElement;
  var eu = document.currentScript;
  var pedida = !!eu && eu.dataset.abertura === "sim";      // "nao" quando a página volta com erro de login
  var calmo = !!window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var ativa = pedida;

  var TRACADO = 12.8;   // s: último traço e preenchimento (ver tempos em _logo_tavolaro.svg)
  var SAIDA = 13.3;     // s: a logo começa a ir para o lugar; o formulário termina de entrar aos ~15 s
  var LARGURA_LOGO = 926;

  var terminou = false, inicio = 0, quadro = 0, relogio = 0;

  if (ativa) {
    raiz.classList.add("abertura");
    if (calmo) raiz.classList.add("calmo");
    setTimeout(terminar, 17000);                            // rede de segurança: nunca deixa a tela escondida
  }

  function posicionar() {
    var caixa = document.querySelector(".logo-caixa");
    if (!caixa) return;
    raiz.style.setProperty("--dx", "0px");
    raiz.style.setProperty("--dy", "0px");
    raiz.style.setProperty("--s", "1");
    var r = caixa.getBoundingClientRect();
    var lv = window.innerWidth, av = window.innerHeight;
    var alvo = Math.min(lv * 0.86, 1040, av * 0.6 * (926 / 476));
    raiz.style.setProperty("--s", (alvo / r.width).toFixed(4));
    raiz.style.setProperty("--dx", (lv / 2 - (r.left + r.width / 2)).toFixed(1) + "px");
    raiz.style.setProperty("--dy", (av * 0.45 - (r.top + r.height / 2)).toFixed(1) + "px");
    raiz.style.setProperty("--traco", Math.max(1.3, 1.5 * LARGURA_LOGO / alvo).toFixed(2));
  }

  function medir(agora) {
    var p = Math.min(1, (agora - inicio) / (TRACADO * 1000));
    var cota = document.querySelector(".abertura-cota");
    if (cota) {
      cota.style.setProperty("--p", p.toFixed(3));
      cota.querySelector(".cota-valor").textContent = Math.round(p * 100) + "%";
    }
    if (p < 1 && !terminou) quadro = requestAnimationFrame(medir);
  }

  function terminar() {
    if (terminou) return;
    terminou = true;
    clearTimeout(relogio);
    cancelAnimationFrame(quadro);
    window.removeEventListener("resize", posicionar);
    document.removeEventListener("keydown", teclaPular);
    var pular = document.querySelector(".abertura-pular");
    if (pular) pular.hidden = true;
    raiz.classList.add("pronto");
    raiz.classList.remove("abertura", "abertura-roda");
    setTimeout(function () {
      raiz.classList.remove("pronto");
      var email = document.querySelector(".acesso-form input[type=email]");
      var ponteiroFino = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
      if (email && ponteiroFino && (!document.activeElement || document.activeElement === document.body)) email.focus();
    }, 2300);
  }

  function teclaPular(e) {
    if (e.key === "Escape") terminar();
  }

  document.addEventListener("DOMContentLoaded", function () {
    var form = document.querySelector(".acesso-form");
    var senha = document.querySelector(".campo-senha input");
    var ver = document.querySelector(".ver-senha");
    var botao = document.querySelector(".acesso-botao");

    if (senha && ver) {
      ver.hidden = false;
      ver.addEventListener("click", function () {
        var mostrar = senha.type === "password";
        senha.type = mostrar ? "text" : "password";
        ver.textContent = mostrar ? "Ocultar" : "Mostrar";
        ver.setAttribute("aria-pressed", String(mostrar));
        senha.focus();
      });
    }

    if (form && botao && form.tagName === "FORM") {
      form.addEventListener("submit", function () {
        botao.setAttribute("aria-busy", "true");
        botao.textContent = "Entrando…";
      });
      window.addEventListener("pageshow", function () {     // voltou pelo histórico: botão normal de novo
        botao.removeAttribute("aria-busy");
        botao.textContent = "Entrar";
      });
    }

    if (!ativa || terminou) return;

    var focado = document.querySelector("[autofocus]");     // o foco volta ao e-mail quando o formulário aparecer
    if (focado) { focado.removeAttribute("autofocus"); focado.blur(); }

    var pular = document.querySelector(".abertura-pular");
    if (pular) {
      pular.hidden = false;
      pular.addEventListener("click", terminar);
    }
    document.addEventListener("keydown", teclaPular);
    window.addEventListener("resize", posicionar);

    posicionar();
    requestAnimationFrame(function () {
      raiz.classList.add("abertura-roda");
      inicio = performance.now();
      quadro = requestAnimationFrame(medir);
      relogio = setTimeout(terminar, SAIDA * 1000);
    });
  });
})();
