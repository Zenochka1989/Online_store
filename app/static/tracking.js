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
    const cartForm = document.querySelector("form[action='/update_cart']");
    const formData = new FormData(cartForm);
    console.log("Отправляем данные:", [...formData.entries()]);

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
    const cartForm = document.querySelector("form[action='/update_cart']");
    const inputs = cartForm.querySelectorAll("input.quantity_input");
    inputs.forEach(input => {
      input.addEventListener("change", () => {
        updateCart();
      });
    });
  }

  attachQuantityListeners();
});



//function toggleSidebar() {
//document.getElementById("sidebar").classList.add("active");
//document.getElementById("overlay").classList.add("active");
//}
//
//function closeSidebar() {
//document.getElementById("sidebar").classList.remove("active");
//document.getElementById("overlay").classList.remove("active");
//}



//document.getElementById('sort-select').addEventListener('change', function () {
//const selectedSort = this.value;
//const url = new URL(window.location.href);
//
//if (selectedSort) {
//  url.searchParams.set('sort', selectedSort);
//} else {
//  url.searchParams.delete('sort');
//}
//url.searchParams.set('page', 1); // сброс страницы на 1 при смене сортировки
//window.location.href = url.toString();
//});




//document.addEventListener('DOMContentLoaded', function() {
//  const buttons = document.querySelectorAll(".favorite-btn");
//  buttons.forEach((btn) => {
//    btn.addEventListener("click", function () {
//      const form = btn.closest(".favorite-form");
//      const icon = btn.querySelector("i");
//      const productId = form.dataset.productId;
//      const isFavorite = form.dataset.favorite === "1";
//
//      console.log("Click on product", productId);
//
//
//      console.log('🔥 Клик по избранному для продукта:', form.dataset.productId);
//      console.log('Favorite button clicked');
//
//      console.log("dataset.favorite:", form.dataset.favorite);
//      const url = `/favorites/${productId}`;
//      const method = isFavorite ? 'DELETE' : 'POST';
//
//      try {
//        const response = await fetch(url, {
//          method: method,
//          headers: {
//            'Accept': 'application/json'
//          },
//          credentials: 'same-origin'  // важно для авторизации через cookie
//        });
//
//        if (!response.ok) {
//          const data = await response.json();
//          alert(data.detail || 'Ошибка при изменении избранного');
//          return;
//        }
//
//        // Переключаем визуал и data-favorite
//        form.dataset.favorite = isFavorite ? '0' : '1';
//
//        icon.classList.toggle('fas', !isFavorite);
//        icon.classList.toggle('far', isFavorite);
//        icon.classList.toggle('favorite-active', !isFavorite);
//        icon.classList.toggle('favorite-inactive', isFavorite);
//
//      } catch (error) {
//        console.error(error);
//        alert('Ошибка при соединении с сервером');
//      }
//    });
//  });
//});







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


