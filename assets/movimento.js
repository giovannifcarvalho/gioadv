/* Movimento e conforto de navegação: atalho para o conteúdo, barra de leitura, sumário, busca do blog
   e botão do WhatsApp que recolhe. Carregado com defer (o build garante). O visual fica em movimento.css. */
(function () {
  'use strict';
  var pagina = document.body.getAttribute('data-page');
  var main = document.querySelector('main');
  function el(tag, classe, texto) { var e = document.createElement(tag); if (classe) e.className = classe; if (texto) e.textContent = texto; return e; }
  function norm(s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }

  // Atalho de teclado para o conteúdo
  main.id = main.id || 'conteudo'; main.tabIndex = -1; main.style.outline = 'none';
  var pular = el('a', 'pular', 'Pular para o conteúdo'); pular.href = '#' + main.id;
  document.body.prepend(pular);

  // WhatsApp recolhe quando há outra chamada de contato na tela
  var fab = document.querySelector('.whatsapp-float'), vistos = new Set();
  var olhoFab = new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.isIntersecting ? vistos.add(e.target) : vistos.delete(e.target); });
    fab.classList.toggle('recolhido', vistos.size > 0);
  });
  document.querySelectorAll('main a[href*="wa.me"], form[data-wa-form], .artigo-cta').forEach(function (a) { olhoFab.observe(a); });

  if (pagina === 'article') {
    var corpo = document.querySelector('.article-content');
    document.body.append(el('div', 'leitura-barra'));
    var s = document.querySelector('.sumario');
    if (s) {
      // O sumário vem pronto no HTML (build). Aqui: aberto na lateral em telas largas e com a seção atual marcada.
      var links = Array.from(s.querySelectorAll('a'));
      var alvos = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
      var largo = matchMedia('(min-width: 1360px)');
      var ajusta = function () { s.open = largo.matches; };
      ajusta(); largo.addEventListener('change', ajusta);
      s.addEventListener('click', function (e) { if (e.target.closest('a') && !largo.matches) s.open = false; });
      var espera = false;
      var marca = function () {
        espera = false; var atual = -1;
        alvos.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < 160) atual = i; });
        links.forEach(function (a, i) { i === atual ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'); });
        s.classList.toggle('fim', corpo.getBoundingClientRect().bottom < 200);
      };
      addEventListener('scroll', function () { if (!espera) { espera = true; requestAnimationFrame(marca); } }, { passive: true });
      marca();
    }
  }

  // Blog: busca por palavra nos títulos e categorias
  var lista = document.getElementById('posts-container'), filtros = document.getElementById('blog-filtros');
  if (lista && filtros) {
    var pag = document.getElementById('pagination-container');
    var inp = document.getElementById('busca-blog'), st = document.querySelector('.blog-busca p');
    var cards = Array.from(lista.querySelectorAll('.artigo-card')), antes = null;
    inp.addEventListener('input', function () {
      var t = norm(inp.value.trim()).split(/\s+/).filter(Boolean);
      if (!t.length) { if (antes) { cards.forEach(function (c, i) { c.hidden = antes[i]; }); antes = null; } pag.style.display = filtros.style.display = ''; st.textContent = ''; return; }
      if (!antes) antes = cards.map(function (c) { return c.hidden; });
      var n = 0; cards.forEach(function (c) { var x = norm(c.textContent + ' ' + c.dataset.tema); c.hidden = !t.every(function (p) { return x.includes(p); }); n += !c.hidden; });
      pag.style.display = filtros.style.display = 'none'; st.textContent = n ? n + (n > 1 ? ' artigos encontrados' : ' artigo encontrado') : 'Nenhum artigo com esse termo. Tente outra palavra.';
    });
    // Troca de tema e de página com transição, em vez de um corte seco
    if (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      var refaz = false;
      [filtros, pag].forEach(function (z) { z.addEventListener('click', function (e) {
        var b = e.target.closest('button'); if (!b || refaz) return;
        e.stopPropagation(); e.preventDefault();
        var vt = document.startViewTransition(function () { refaz = true; b.click(); refaz = false; }); vt.ready.catch(function () {});
      }, true); });
    }
  }
})();
