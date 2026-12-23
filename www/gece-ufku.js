/* Nutuk Salonu × Gece Ufku: gece okuma modu (☾ düğmesi; ilk açılışta cihazın koyu/açık ayarına uyar) ve bayram modu. */
(function(){
  var K='na_tema', h=document.documentElement;
  function oku(){ try{ return localStorage.getItem(K); }catch(e){ return null; } }
  function yaz(v){ try{ localStorage.setItem(K,v); }catch(e){} try{ var P=window.Capacitor&&Capacitor.Plugins&&Capacitor.Plugins.Preferences; if(P) P.set({key:K,value:v}); }catch(e){} }
  function sistemGece(){ return !!(window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches); }
  function uygula(t){ if(t==='gece') h.setAttribute('data-tema','gece'); else h.removeAttribute('data-tema');
    var b=document.getElementById('geceBtn'); if(b){ b.setAttribute('aria-pressed', t==='gece'); b.textContent = t==='gece' ? '☀' : '☾'; }
    var m=document.querySelector('meta[name="theme-color"]'); if(m) m.setAttribute('content', t==='gece' ? '#0E1428' : '#132545'); }
  var t = oku() || (sistemGece() ? 'gece' : 'gun');
  uygula(t);
  function kur(){
    var sag=document.querySelector('.band-right');
    if(sag && !document.getElementById('geceBtn')){
      var b=document.createElement('button'); b.id='geceBtn'; b.className='gece-btn'; b.type='button';
      b.setAttribute('aria-label', (window.DIL&&DIL.kod==='en') ? 'Night reading' : 'Gece okuma');
      b.addEventListener('click', function(){ t = (t==='gece') ? 'gun' : 'gece'; yaz(t); uygula(t); });
      sag.insertBefore(b, sag.firstChild); uygula(t);
    }
    // Bayram modu: yalnız millî günler ve 10 Kasım (Nutuk Salonu'nun konusu)
    if(window.AnduvOrtak){
      var g=AnduvOrtak.bayramModu();
      var app=document.querySelector('.app');
      if(g && app && !document.querySelector('.bayram-serit')){
        var en=(window.DIL&&DIL.kod==='en'), s=document.createElement('div'); s.className='bayram-serit'; s.setAttribute('role','note');
        s.textContent=(g.tur==='anma' ? '' : '★ ') + (en ? g.ad.en : g.ad.tr) + (g.tur==='anma' ? '' : ' ★');
        app.insertBefore(s, app.firstChild);
      }
    }
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', kur); else kur();
})();
