console.log("✅ tracking.js загружен");
const sessionStart = Date.now();
let currentProductId = null;

function getPageName() {
  return window.location.pathname;
}

function sendEvent(eventType, pageName, data = {}, count = 0) {

  const payload = {
    event_type: eventType,
    timestamp: new Date().toISOString(),
    data: { ...data, page: getPageName() },
    user_agent: navigator.userAgent,
    page: pageName,
    time_spent: typeof count === "number" ? count : 0,
    product_id: data.product_id ? Number(data.product_id) : (currentProductId ? Number(currentProductId) : null)
  };

  console.log("📡 Отправка события:", payload); // <-- для отладки


  fetch("/track", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      event_type: eventType,
      timestamp: new Date().toISOString(),
      data: { ...data, page: getPageName() },
      user_agent: navigator.userAgent,
      page: pageName,
      time_spent: typeof count === "number" ? count : 0,
      product_id: data.product_id ? Number(data.product_id) : (currentProductId ? Number(currentProductId) : null)
    })
  }).catch(err => console.warn('Ошибка отправки события:', err));
}

//window.addEventListener("unload", () => {
//  fetch("/track", {
//    method: "POST",
//    headers: {"Content-Type": "application/json"},
//    body: JSON.stringify({
//      event_type: "page_unload",
//      timestamp: new Date().toISOString(),
//      data: {},
//      page: getPageName(),
//      time_spent: timeSpentCounter,
//      user_agent: navigator.userAgent,
//      product_id: currentProductId ? Number(currentProductId) : null
//    }),
//    keepalive: true
//  });
//});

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

//window.addEventListener('beforeunload', () => {
//  let time_spent = (Date.now() - sessionStart) / 1000;
//  sendEvent("page_unload", getPageName(), time_spent);
//});
window.addEventListener('beforeunload', () => {
  const data = JSON.stringify({
    event_type: "page_unload",
    timestamp: new Date().toISOString(),
    data: {},
    page: getPageName(),
    time_spent: (Date.now() - sessionStart) / 1000,
    user_agent: navigator.userAgent,
    product_id: currentProductId ? Number(currentProductId) : null
  });
  navigator.sendBeacon('/track', data);
});


if (window.location.pathname.startsWith("/api/products")) {
const pathParts = window.location.pathname.split('/');
const productId = pathParts[pathParts.length - 1];
trackProductView(productId);
}

function trackProductView(productId) {
    currentProductId = productId;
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


document.addEventListener("DOMContentLoaded", () => {
const sliders = document.querySelectorAll('.image-slider');
console.log("Найдено слайдеров:", sliders.length);
sliders.forEach((slider, idx) => {
  console.log(`Инициализация слайдера #${idx}`);
  const imagesLinks = slider.querySelectorAll('.slider-images a');
  console.log("  картинок:", imagesLinks.length);
  const prevBtn = slider.querySelector('.prev-btn');
  const nextBtn = slider.querySelector('.next-btn');
  let currentIndex = 0;

  if (imagesLinks.length === 0) {
    console.warn("  Нет изображений в слайдере, пропуск");
    return;
  }

  function updateSlider() {
    imagesLinks.forEach((link, i) => {
      link.classList.toggle('active', i === currentIndex);
    });
  }
  // Показать первый при старте
  updateSlider();

  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      currentIndex = (currentIndex - 1 + imagesLinks.length) % imagesLinks.length;
      console.log("  prev clicked, новый индекс:", currentIndex);
      updateSlider();
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      currentIndex = (currentIndex + 1) % imagesLinks.length;
      console.log("  next clicked, новый индекс:", currentIndex);
      updateSlider();
    });
  }
});
});


document.addEventListener("DOMContentLoaded", () => {
  const cartForm = document.querySelector("form[action='/update_cart']");
  const quantityInputs = cartForm.querySelectorAll("input.quantity_input");
  const grandTotalElem = document.getElementById("grand_total");
  const cartItemsTbody = document.getElementById("cart_items");

  async function updateCart() {
    const formData = new FormData(cartForm);

    try {
      const response = await fetch("/update_cart", {
        method: "POST",
        body: formData,
        headers: {
          "X-Requested-With": "XMLHttpRequest"
        }
      });

      const data = await response.json();
      if (data.success) {
        // Обновим UI по новым данным из data.cart
        updateCartUI(data.cart);
      }
    } catch (error) {
      console.error("Ошибка обновления корзины:", error);
    }
  }

  function updateCartUI(cart) {
    cartItemsTbody.innerHTML = "";
    let grandTotal = 0;

    for (const key in cart) {
      const item = cart[key];
      const itemTotal = item.price * item.quantity;
      grandTotal += itemTotal;

      const tr = document.createElement("tr");
      tr.dataset.key = key;

      tr.innerHTML = `
        <td>${item.name}</td>
        <td>${item.size === "default" ? "по умолчанию" : item.size}</td>
        <td>${item.color === "default" ? "по умолчанию" : item.color}</td>
        <td class="price">${item.price}</td>
        <td>
          <input type="number" class="quantity_input" name="quantities[${key}]" value="${item.quantity}" min="1">
        </td>
        <td class="item_total">${itemTotal.toFixed(2)}</td>
      `;

      cartItemsTbody.appendChild(tr);
    }

    grandTotalElem.textContent = grandTotal.toFixed(2);

    // Повесим обработчики снова, т.к. элементы перерисованы
    attachQuantityListeners();
  }

  function attachQuantityListeners() {
    const inputs = cartForm.querySelectorAll("input.quantity_input");
    inputs.forEach(input => {
      input.addEventListener("change", () => {
        updateCart();
      });
    });
  }

  attachQuantityListeners();
});




document.addEventListener("DOMContentLoaded", () => {
  const toggleBtn = document.getElementById("toggle-products-btn");
  const toggleIcon = document.getElementById("toggle-icon");
  const productList = document.getElementById("product-list");

  if (toggleBtn && productList) {
    toggleBtn.addEventListener("click", () => {
      const isHidden = productList.classList.contains("hidden");
      productList.classList.toggle("hidden", !isHidden);
      productList.classList.toggle("visible", isHidden);
      toggleIcon.textContent = isHidden ? "▼" : "▶";
    });
  }

  document.querySelectorAll('.add-to-cart-btn').forEach(btn => {
    btn.addEventListener('click', async event => {
    console.log("Клик пойман:", event.target);

    // Универсальный контейнер карточки товара
    const card = btn.closest(".product-card") || btn.closest(".product-item");
    console.log("card найден:", card);

    if (!card) {
        alert("Ошибка: не найдена карточка товара");
        return;
      }

    const productId = btn.getAttribute("data-id") || card.getAttribute("data-id");
    const name = card.querySelector(".product-name")?.innerText || "";
    const size = card.querySelector(".product-size")?.value || "";
    const color = card.querySelector(".product-color")?.value || "";
    const quantity = card.querySelector(".product-quantity")?.value || "1";


    if (!productId) {
        alert("Ошибка: не найден идентификатор товара");
        return;
    }
    if (!name) {
      alert("Ошибка: не найдено название товара");
      return;
    }
    if (!quantity || isNaN(quantity) || Number(quantity) <= 0) {
      alert("Ошибка: неверное количество товара");
      return;
    }

    const payload = { name, size, color, quantity };
    console.log("Данные для добавления в корзину:", payload);

    const action = btn.getAttribute("data-action") || "add-to-cart";

    if (action === "add-to-cart") {
      console.log("Добавление в корзину:", { name, size, color, quantity });

      try {
        const res = await fetch(`/add-to-cart/${productId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          credentials: "include"
        });

        const data = await res.json();
        if (data?.cart) {
          alert("Товар добавлен в корзину!");
          if (typeof updateCartUI === "function") {
              updateCartUI(data.cart);
          }
          window.location.href = "/cart";
        } else {
          alert("Не удалось добавить товар в корзину");
        }
      } catch (err) {
        console.error("Ошибка запроса:", err);
        alert("Ошибка соединения с сервером");
      }
    }

    if (action === "purchase_complete") {
      if (typeof trackAction === "function") {
          trackAction("purchase_complete");
      }
      window.location.href = "/";
    }
   });
  });
});


document.querySelector("form[action='/update_cart']").addEventListener('submit', function() {
    document.querySelectorAll("input[type='number']").forEach(input => input.blur());
  });


//document.addEventListener("DOMContentLoaded", () => {
//  const toggleBtn = document.getElementById("toggle-products-btn");
//  const toggleIcon = document.getElementById("toggle-icon");
//  const productList = document.getElementById("product-list");
//
//  // Переключение видимости списка
//  if (toggleBtn && productList) {
//    toggleBtn.addEventListener("click", () => {
//      const isHidden = productList.classList.contains("hidden");
//      productList.classList.toggle("hidden", !isHidden);
//      productList.classList.toggle("visible", isHidden);
//      toggleIcon.textContent = isHidden ? "▼" : "▶";
//    });
//  }
//
//  // Добавление в корзину
//  document.body.addEventListener("click", async (event) => {
//    const btn = event.target.closest(".add-to-cart-btn");
//    if (!btn) return;
//
//    const productId = btn.dataset.id;
//    const card = btn.closest(".product-item");
//    const name = card.querySelector(".product-name")?.textContent?.trim() || "unknown";
//    const size = card.querySelector(".product-size")?.value || "default";
//    const color = card.querySelector(".product-color")?.value || "default";
//    const priceElement = card?.querySelector('.product-price');
//    const price = priceElement?.value ?? priceElement?.textContent?.trim() ?? 'default';
//    const quantity = parseInt(card.querySelector(".product-quantity")?.value || "1");
//
//    try {
//      const res = await fetch(`/add-to-cart/${productId}`, {
//        method: 'POST',
//        headers: { 'Content-Type': 'application/json' },
//        body: JSON.stringify({ name, size, color, price, quantity }),
//        credentials: 'include'
//      });
//
//      const data = await res.json();
//      if (data?.cart) {
//        window.location.href = "/cart";
//      } else {
//        alert("Не удалось добавить товар в корзину");
//      }
//    } catch (e) {
//      console.error("Ошибка запроса:", e);
//      alert("Ошибка соединения с сервером");
//    }
//  });
//});


//document.body.addEventListener('click', async (event) => {
//  const btn = event.target.closest('[data-action]');
//  if (!btn) return;
//
//  const action = btn.getAttribute('data-action');
//  const productId = btn.getAttribute('data-id');
//
//  console.log('Найден data-action:', action, 'id:', productId);
//
//  // Функция обновления UI корзины
//  function updateCartUI(cart) {
//    const cartContainer = document.querySelector("#cart_items");
//    if (!cartContainer) return;
//    cartContainer.innerHTML = "";
//
//    for (const key in cart) {
//      const item = cart[key];
//      const li = document.createElement("li");
//      li.textContent = `${item.name} (${item.size}, ${item.color}, ${item.price}) x${item.quantity}`;
//      cartContainer.appendChild(li);
//    }
//  }
//
//  if (action === 'add-to-cart' && productId) {
//    const card = btn.closest('.product-card');
//    const size = card?.querySelector('.product-size')?.value || 'default';
//    const color = card?.querySelector('.product-color')?.value || 'default';
//    const name = card?.querySelector('.product-name')?.textContent?.trim() || 'unknown';
//    const priceElement = card?.querySelector('.product-price');
//    const price = priceElement?.value ?? priceElement?.textContent?.trim() ?? 'default';
//    const quantity = parseInt(card?.querySelector('.product-quantity')?.value) || 1;
//
//    currentProductId = productId;
//    trackAction('add-to-cart', { product_id: Number(productId) });
//    console.log("Отправляем на сервер:", { name, size, color, price, quantity });
//    try {
//      const res = await fetch(`/add-to-cart/${productId}`, {
//        method: 'POST',
//        headers: { 'Content-Type': 'application/json' },
//        body: JSON.stringify({ name, size, color, price, quantity }),
//        credentials: "include"
//      });
//
//      if (!res.ok) {
//        console.warn("Error adding to cart");
//        throw new Error("Network response was not ok");
//      }
//
//      const data = await res.json();
//      console.log("Data:", data);
//
//
//      if (data.cart) {
//        console.log("Cart data from server:", data.cart);
////        updateCartUI(data.cart);
//          window.location.href = "/cart";
//
//      } else {
//        console.warn("Cart is not received");
//        alert("Не удалось получить данные корзины.");
//      }
//    } catch (error) {
//      console.error("Error request:", error);
//      alert("Ошибка соединения с сервером");
//    }
//  }
//
//  if (action === 'purchase_complete') {
//    trackAction('purchase_complete');
//    window.location.href = "/";
//  }
//});


document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('filter-form');
    if (!form) {
    console.warn('Форма с id="filter-form" не найдена');
    return;
    }
    form.addEventListener('submit', function(e) {
      const stockInput = document.getElementById('stock-input');
      if (!stockInput.value) {
        stockInput.disabled = true;
      }
    });
  });