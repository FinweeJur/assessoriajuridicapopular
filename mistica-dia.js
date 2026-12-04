/* História do dia — mesmo mecanismo do Controle Popular.
   Lê dados/calendario.json, pega as entradas de hoje (MM-DD) e preenche o
   cartão. Sem data para hoje, mostra a data mais próxima para trás.
   Mostra até três fatos do dia, com ano, texto completo e fonte. */
(function () {
  'use strict';

  var caixa = document.querySelector('[data-mistica]');
  if (!caixa) { return; }

  var hoje = new Date();
  var mmdd = ('0' + (hoje.getMonth() + 1)).slice(-2) + '-' + ('0' + hoje.getDate()).slice(-2);

  var DIAS = ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira',
              'quinta-feira', 'sexta-feira', 'sábado'];
  var MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
               'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
  var LIMITE = 3;

  function escapa(t) {
    return (t || '').replace(/[&<>"]/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c];
    });
  }

  function dataPorExtenso(d) {
    return DIAS[d.getDay()] + ', ' + d.getDate() + ' de ' + MESES[d.getMonth()];
  }

  function anoDe(e) {
    var m = String(e.ano || '').match(/\d{4}/);
    if (m) { return m[0]; }
    var t = String(e.titulo || '').match(/\b(1[5-9]\d{2}|20\d{2})\b/);
    return t ? t[1] : '';
  }

  function fonteDe(e) {
    var partes = [];
    if (e.autor) { partes.push(e.autor); }
    if (e.fonte) { partes.push(e.fonte); }
    return partes.join(' · ');
  }

  function limita(texto, n) {
    texto = (texto || '').trim();
    if (texto.length <= n) { return texto; }
    var corte = texto.slice(0, n);
    var fim = Math.max(corte.lastIndexOf('. '), corte.lastIndexOf('! '), corte.lastIndexOf('? '));
    return (fim > 120 ? corte.slice(0, fim + 1) : corte.replace(/\s+\S*$/, '') + '…');
  }

  function fonteHtml(e) {
    var texto = escapa(fonteDe(e));
    if (e.url) {
      texto += (texto ? ' · ' : '') +
        '<a href="' + escapa(e.url) + '" target="_blank" rel="noopener">ver na fonte</a>';
    }
    return texto;
  }

  function artigo(e) {
    var ano = e.ano ? '<p class="mistica__ano">' + escapa(e.ano) + '</p>' : '';
    return '<article class="mistica__fato">' + ano +
      '<h3>' + escapa(e.titulo) + '</h3>' +
      '<p class="mistica__texto">' + escapa(limita(e.resumo, 260)) + '</p>' +
      '<p class="mistica__fonte">' + fonteHtml(e) + '</p>' +
      '</article>';
  }

  fetch('dados/calendario.json', { cache: 'no-cache' })
    .then(function (r) { return r.json(); })
    .then(function (lista) {
      var dia = hoje;
      var doDia = lista.filter(function (e) { return e.diaMes === mmdd; });
      for (var passo = 1; passo <= 7 && !doDia.length; passo++) {
        dia = new Date(hoje.getTime() - passo * 86400000);
        var alvo = ('0' + (dia.getMonth() + 1)).slice(-2) + '-' + ('0' + dia.getDate()).slice(-2);
        doDia = lista.filter(function (e) { return e.diaMes === alvo; });
      }
      if (!doDia.length) { caixa.hidden = true; return; }

      // ordem cronológica, sem repetir o mesmo título
      var vistos = {};
      doDia = doDia.filter(function (e) {
        var k = (e.titulo || '').slice(0, 60);
        if (vistos[k]) { return false; }
        vistos[k] = true;
        return true;
      }).sort(function (a, b) { return (a.ano || '') > (b.ano || '') ? 1 : -1; });

      var cartao = caixa.querySelector('.mistica-cartao') || caixa;
      var campo = function (sel) { return cartao.querySelector(sel); };

      var primeiro = doDia[0];
      var anoPrimeiro = anoDe(primeiro);
      var campoData = campo('.mistica__data');
      if (campoData) {
        var desde = '';
        if (anoPrimeiro) {
          var anos = hoje.getFullYear() - parseInt(anoPrimeiro, 10);
          if (anos > 0) { desde = ' · há ' + anos + (anos === 1 ? ' ano' : ' anos'); }
        }
        campoData.textContent = dataPorExtenso(dia) + desde;
      }
      var titulo = campo('.mistica__titulo');
      if (titulo) {
        titulo.innerHTML = (anoPrimeiro
          ? '<span class="mistica__ano-inline">' + escapa(anoPrimeiro) + '</span> '
          : '') + escapa(primeiro.titulo);
      }
      var resumo = campo('.mistica__resumo');
      if (resumo) { resumo.textContent = primeiro.resumo || ''; }
      var fonte = campo('.mistica__fonte');
      if (fonte) { fonte.innerHTML = fonteHtml(primeiro); }

      // demais fatos do mesmo dia
      var extra = campo('.mistica__extra');
      if (doDia.length > 1) {
        if (!extra) {
          extra = document.createElement('div');
          extra.className = 'mistica__extra';
          var ancora = campo('.mistica__fonte');
          ancora.parentNode.insertBefore(extra, ancora.nextSibling);
        }
        extra.innerHTML = '<h3 class="mistica__extra-titulo">Outros fatos deste dia</h3>' +
          doDia.slice(1, LIMITE).map(artigo).join('');
      }

      // link para o calendário completo
      if (!campo('.mistica__mais')) {
        var mais = document.createElement('p');
        mais.className = 'mistica__mais';
        mais.innerHTML = '<a href="mistica.html#calendario">Ver o calendário histórico completo →</a>';
        cartao.appendChild(mais);
      }

      caixa.hidden = false;
    })
    .catch(function () { caixa.hidden = true; });
})();
