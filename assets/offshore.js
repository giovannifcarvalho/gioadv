/* Diagnóstico "Preciso de uma offshore?" (preciso-de-offshore.html)
   Lê as perguntas e os textos de offshore.json e indica se a estrutura se justifica.
   Nada é enviado nem salvo: as respostas ficam só na memória da página.
   Eventos do Analytics (só com consentimento): offshore_inicio, offshore_conclusao, offshore_pdf. */
(function () {
    'use strict';

    var WA_NUMBER = '5531991466737';
    var $ = function (id) { return document.getElementById(id); };
    var telas = { intro: $('rx-intro'), perguntas: $('rx-perguntas'), resultado: $('rx-resultado') };
    var dados = null, respostas = {}, atual = 0, ultimo = null, avancando = false;

    function evento(nome, p) { if (window.gcEvento) window.gcEvento(nome, p); }
    function esc(t) {
        return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
        });
    }

    // ---------- Telas (o "voltar" do celular volta uma pergunta) ----------
    function mostrar(nome) {
        Object.keys(telas).forEach(function (k) { telas[k].hidden = k !== nome; });
        window.scrollTo(0, 0);
    }
    function aplicar(estado) {
        if (!estado || !dados) return mostrar('intro');
        if (estado.resultado && ultimo) return mostrar('resultado');
        if (typeof estado.passo === 'number') { atual = estado.passo; return desenhar(); }
        mostrar('intro');
    }
    function irPara(estado) { history.pushState(estado, ''); aplicar(estado); }
    window.addEventListener('popstate', function (e) { aplicar(e.state); });

    function desenhar() {
        var p = dados.perguntas[atual], total = dados.perguntas.length, escolhida = respostas[p.id];
        mostrar('perguntas');
        $('rx-area').textContent = p.area;
        $('rx-contador').textContent = (atual + 1) + ' de ' + total;
        var pct = Math.round(atual / total * 100);
        $('rx-barra').style.width = pct + '%';
        telas.perguntas.querySelector('[role=progressbar]').setAttribute('aria-valuenow', pct);
        $('rx-pergunta').innerHTML =
            '<h2 id="rx-enunciado" tabindex="-1" class="text-2xl md:text-4xl font-bold text-brand-green leading-tight mb-7 outline-none">' + esc(p.pergunta) + '</h2>' +
            '<div class="space-y-3" role="group" aria-labelledby="rx-enunciado">' + p.opcoes.map(function (o, i) {
                var sim = escolhida === o;
                return '<button type="button" class="rx-opcao' + (sim ? ' rx-opcao-escolhida' : '') + '" data-opcao="' + i + '" aria-pressed="' + sim + '">' +
                    '<span class="rx-opcao-marca" aria-hidden="true"></span><span>' + esc(o.texto) + '</span></button>';
            }).join('') + '</div>';
        $('rx-voltar').style.visibility = atual === 0 ? 'hidden' : 'visible';
        $('rx-enunciado').focus({ preventScroll: true });
    }

    $('rx-pergunta').addEventListener('click', function (e) {
        var botao = e.target.closest('.rx-opcao');
        if (!botao || avancando) return;
        avancando = true;
        var p = dados.perguntas[atual];
        respostas[p.id] = p.opcoes[Number(botao.getAttribute('data-opcao'))];
        Array.prototype.forEach.call(this.querySelectorAll('.rx-opcao'), function (b) {
            b.classList.toggle('rx-opcao-escolhida', b === botao);
            b.setAttribute('aria-pressed', b === botao);
        });
        setTimeout(function () {
            avancando = false;
            if (atual + 1 < dados.perguntas.length) irPara({ passo: atual + 1 }); else concluir();
        }, 220);
    });
    $('rx-voltar').addEventListener('click', function () { history.back(); });

    // ---------- Regras do resultado ----------
    function decidir(r) {
        if (r.existente.v === 'duvida') return 'revisar';
        if (r.existente.v === 'emdia') return 'manter';
        // imposto e recebimento em dólar, sozinhos, não justificam a estrutura
        if (r.objetivo.v === 'imposto' || r.objetivo.v === 'dolar') return 'nao';
        var soma = r.concreto.pontos + r.presenca.pontos + r.custo.pontos;
        if (r.concreto.pontos === 2 && r.custo.pontos > 0 && soma >= 4) return 'sim';
        // para investimento, a exigência do investidor basta, mesmo sem operação lá fora
        if (r.objetivo.v === 'investidor' && r.concreto.pontos === 2 && r.custo.pontos > 0) return 'sim';
        return soma >= 2 ? 'depende' : 'nao';
    }

    function cartoes(r, tipo) {
        var lista = [dados.objetivos[r.objetivo.v]];
        if (tipo === 'revisar' || tipo === 'manter') lista.push(dados.antes.documentos);
        if (r.brasil.v !== 'sim') lista.push(dados.antes.brasil);
        if (r.custo.pontos < 2) lista.push(dados.antes.custo);
        if (r.concreto.pontos < 2 && r.existente.v === 'nao') lista.push(dados.antes.concreto);
        lista.push(dados.antes.socios);
        return lista;
    }

    function concluir() {
        var tipo = decidir(respostas), t = dados.resultados[tipo];
        ultimo = tipo;
        $('rx-titulo').textContent = t.titulo;
        $('rx-subtitulo').textContent = t.texto;
        $('rx-resumo').innerHTML = '<span class="rx-chip rx-' + t.faixa + '"><span class="rx-ponto"></span>' + esc(t.selo) + '</span>';
        $('rx-cartoes').innerHTML = cartoes(respostas, tipo).map(function (c) {
            return '<article class="rx-cartao"><h3 class="text-2xl font-bold text-brand-green leading-tight mb-3">' + esc(c.titulo) +
                '</h3><p class="text-gray-700 leading-relaxed">' + esc(c.texto) + '</p></article>';
        }).join('');
        var msg = ['Olá, Giovanni! Fiz o diagnóstico "Preciso de uma offshore?".', 'Resultado: ' + t.selo,
            'Objetivo: ' + respostas.objetivo.texto, 'Já tem empresa fora: ' + respostas.existente.texto,
            'Gostaria de conversar sobre o próximo passo.'].join('\n');
        $('rx-whatsapp').href = 'https://wa.me/' + WA_NUMBER + '?text=' + encodeURIComponent(msg);
        evento('offshore_conclusao', { resultado: tipo, objetivo: respostas.objetivo.v });
        irPara({ resultado: true });
    }

    // ---------- PDF (pela impressão do navegador) ----------
    $('rx-pdf').addEventListener('click', function () {
        var original = document.title;
        $('rx-pdf-data').textContent = new Date().toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' });
        document.title = 'Diagnóstico - Preciso de uma offshore';
        evento('offshore_pdf', {});
        window.addEventListener('afterprint', function volta() {
            document.title = original;
            window.removeEventListener('afterprint', volta);
        });
        window.print();
    });

    function comecar() { respostas = {}; ultimo = null; evento('offshore_inicio', {}); irPara({ passo: 0 }); }
    $('rx-comecar').addEventListener('click', comecar);
    $('rx-refazer').addEventListener('click', comecar);

    fetch('/offshore.json')
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (json) { dados = json; $('rx-comecar').disabled = false; history.replaceState(null, ''); })
        .catch(function () {
            $('rx-comecar').insertAdjacentHTML('afterend', '<p class="text-brand-gold mt-4">Não foi possível carregar o diagnóstico agora. Recarregue a página em instantes.</p>');
        });
})();
