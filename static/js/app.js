// FoodCorner progressive enhancement. The site works without this file.
(function () {
  'use strict';
  var toast = document.getElementById('toast');
  var badge = document.getElementById('cart-badge');
  var timer;

  function showToast(text, isError) {
    if (!toast) return;
    toast.textContent = text;
    toast.classList.toggle('err', !!isError);
    toast.hidden = false;
    clearTimeout(timer);
    timer = setTimeout(function () { toast.hidden = true; }, 2600);
  }

  function setBadge(count) {
    if (!badge) return;
    badge.textContent = count;
    badge.hidden = !count;
  }

  // Add to cart without a page reload.
  document.querySelectorAll('form.add-form').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!window.fetch) return;
      e.preventDefault();
      var btn = form.querySelector('button');
      btn.disabled = true;
      fetch(form.action, {
        method: 'POST',
        body: new FormData(form),
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        credentials: 'same-origin'
      }).then(function (r) {
        return r.json().then(function (data) { return { ok: r.ok, data: data }; });
      }).then(function (res) {
        showToast(res.data.message, !res.ok);
        if (typeof res.data.count === 'number') setBadge(res.data.count);
      }).catch(function () {
        form.submit(); // fall back to a normal page load
      }).finally(function () { btn.disabled = false; });
    });
  });

  // Quantity steppers on the cart page: change the number, then save.
  document.querySelectorAll('.qty-form').forEach(function (form) {
    var input = form.querySelector('input[name="quantity"]');
    form.querySelectorAll('.qty-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var step = parseInt(btn.dataset.step, 10);
        var min = parseInt(input.min || '0', 10);
        var max = parseInt(input.max || '20', 10);
        var next = Math.max(min, Math.min(max, (parseInt(input.value, 10) || 0) + step));
        if (next === parseInt(input.value, 10)) return;
        input.value = next;
        form.submit();
      });
    });
    input.addEventListener('change', function () { form.submit(); });
  });
})();
