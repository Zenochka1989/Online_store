const sessionStart = Date.now();
let currentProductId = null;

function getPageName() {
  return window.location.pathname;
}

function sendEvent(eventType, pageName, data = {}, count = 0) {
  fetch("/track", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      event_type: eventType,
      timestamp: new Date().toISOString(),
      data: { ...data, page: getPageName() },
      user_agent: navigator.userAgent,
      page: pageName,
      time_spent: count,
      product_id: data.product_id ? Number(data.product_id) : (currentProductId ? Number(currentProductId) : null)
    })
  }).catch(err => console.warn('Ошибка отправки события:', err));
}

function sendBeaconEvent(eventType, pageName, count = 0, data = {}) {
  const payload = JSON.stringify({
    event_type: eventType,
    timestamp: new Date().toISOString(),
    data: data,
    page: pageName,
    time_spent: count,
    user_agent: navigator.userAgent,
    product_id: currentProductId ? Number(currentProductId) : null
  });
  navigator.sendBeacon("/track", payload);
}

function trackAction(actionName, data = {}) {
  sendEvent(actionName, getPageName(), data);
}


window.onload = () => {
  fetch('https://ipapi.co/json/')
    .then(res => res.json())
    .then(geo => {
      sendEvent("page_load", getPageName(), {geo});
    }).catch(() => {
      sendEvent("page_load", getPageName(), {geo: null});
    });
};

window.addEventListener('beforeunload', () => {
  let time_spent = (Date.now() - sessionStart) / 1000;
  sendBeaconEvent("page_unload", getPageName(), time_spent);
});

//document.addEventListener('DOMContentLoaded', () => {
//  document.body.addEventListener('click', function (event) {
//    const target = event.target.closest('[data-action]');
//    if (!target) return;
//
//      const action = target.getAttribute('data-action');
//      const productId = target.getAttribute('data-id');
//      console.log('User clicked:', action);
//
//      if (action === 'add-to-cart' && productId) {
//        const card = target.closest('.product-card');
//        const size = card?.querySelector('.product-size')?.value || 'default';
//        const color = card?.querySelector('.product-color')?.value || 'default';
//
//        currentProductId = productId;
//
//        trackAction('add-to-cart', { product_id: productId });
//
//        fetch(`/add-to-cart/${productId}`, {
//            method: 'POST',
//            headers: {
//                'Content-Type': 'application/json'
//            },
//            body: JSON.stringify({ size, color })
//        })
//        .then(res => {
//            fetch('/cart')
//            .then(res => res.json())
//            .then(cartData => {
//                updateCartUI(cartData);
//            });
//            } else {
//                alert("Ошибка при добавлении товара. ");
//            }
//        })
//        .catch(err => {
//        console.error("Ошибка при отправке запроса:", err);
//        alert("Ошибка сети при добавлении товара.");
//      });
//    }
//       if (action === 'purchase_complete') {
//        trackAction('purchase_complete');
//        setTimeout(() => window.location.href = "/", 300);
//      }
//   });
// });



if (window.location.pathname.startsWith("api/products")) {
    const pathParts = window.location.pathname.split('/');
    const productId = pathParts[pathParts.length - 1];
    trackProductView(productId);
}

function trackProductView(productId) {
    fetch("/track", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-Requested-With": "XMLHttpRequest"
        },
        body: JSON.stringify({
            event_type: "product_view",
            timestamp: new Date().toISOString(),
            product_id: Number(productId),
            page: window.location.pathname,
            user_agent: navigator.userAgent,  // строка (если нужно)
            time_spent: 0,                    // число (если нужно)
            data: {}
          })
    });
}


