(() => {
  var d = document;
  var host = d.location.hostname;
  if (!/amazon\.(com|de|co\.jp|co\.uk|fr|es|it|ca|in|com\.mx|com\.au|nl|se|pl|sg|ae|sa|br|com\.be|com\.tr)$/.test(host)) {
    alert('请在Amazon商品详情页使用');
    return;
  }

  var m = d.location.pathname.match(/\/(?:dp|gp\/product)\/([A-Z0-9]{10})/);
  if (!m) m = d.location.href.match(/\/dp\/([A-Z0-9]{10})/);
  if (!m) { alert('无法识别ASIN'); return; }
  var asin = m[1];

  function t(el) { return el ? el.textContent.trim() : ''; }

  var title = t(d.querySelector('#productTitle'));

  var bullets = [];
  var els = d.querySelectorAll('#feature-bullets .a-unordered-list > li span.a-list-item');
  if (!els.length) els = d.querySelectorAll('#featurebullets_feature_div .a-list-item');
  if (!els.length) els = d.querySelectorAll('[data-feature-name="featureBullets"] .a-list-item');
  els.forEach(function(el) {
    var txt = t(el);
    if (txt && txt.length > 3 && bullets.indexOf(txt) === -1) bullets.push(txt);
  });
  bullets = bullets.slice(0, 5);

  var out = [];
  out.push('ASIN: ' + asin);
  out.push('');
  out.push('标题: ' + (title || '(未提取到，请手动复制)'));
  out.push('');
  out.push('五点:');
  if (bullets.length) {
    bullets.forEach(function(b, i) { out.push((i + 1) + '. ' + b); });
  } else {
    out.push('(未提取到，请手动复制)');
  }

  var text = out.join('\n');

  function showToast(msg) {
    var toast = d.createElement('div');
    toast.textContent = msg;
    toast.style.cssText = 'position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:#232F3E;color:#fff;padding:10px 20px;border-radius:6px;font-size:14px;z-index:99999;';
    d.body.appendChild(toast);
    setTimeout(function() { toast.remove(); }, 2000);
  }

  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(function() {
      showToast('已复制 ' + asin + ' 的listing');
    }).catch(function() {
      prompt('复制失败，请手动复制:', text);
    });
  } else {
    var ta = d.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;top:0;opacity:0;';
    d.body.appendChild(ta);
    ta.select();
    d.execCommand('copy');
    d.body.removeChild(ta);
    showToast('已复制');
  }
})();
