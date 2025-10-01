console.log("✅ tracking.js loaded");
const sessionStart = Date.now();
let currentProductId = null;
let currentLang = localStorage.getItem("language") || "en";
let translations = {};

async function loadTranslations(lang) {
  const response = await fetch('/app/translations/translations.json');
  const allTranslations = await response.json();
  translations = allTranslations[lang] || allTranslations["en"];
  currentLang = lang;
}

function t(key) {
  return translations[key] || key;
}

async function initTranslations(lang) {
  await loadTranslations(lang);
  updateUI(lang);
}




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

  console.log("📡 Send event:", payload);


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
  }).catch(err => console.warn(t('event_send_error')), err)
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
            user_agent: navigator.userAgent,
            time_spent: 0,
            data: {}
          })
    });
}



function setAppHeight() {
  const app = document.querySelector('.head');
  app.style.minHeight = `${window.innerHeight}px`;
}

window.addEventListener('resize', setAppHeight);
window.addEventListener('load', setAppHeight);


document.addEventListener("DOMContentLoaded", () => {

const sliders = document.querySelectorAll('.image-slider');
console.log("Sliders found:", sliders.length);
sliders.forEach((slider, idx) => {
  console.log(`Slider initialization #${idx}`);
  const imagesLinks = slider.querySelectorAll('.slider-images a');
  console.log("  Images:", imagesLinks.length);
  const prevBtn = slider.querySelector('.prev-btn');
  const nextBtn = slider.querySelector('.next-btn');
  let currentIndex = 0;

  if (imagesLinks.length === 0) {
    console.warn(t("no_images_in_slider"));
    return;
  }

  function updateSlider() {
    imagesLinks.forEach((link, i) => {
      link.classList.toggle('active', i === currentIndex);
    });
  }

  updateSlider();

  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      currentIndex = (currentIndex - 1 + imagesLinks.length) % imagesLinks.length;
      console.log("  prev clicked, new index:", currentIndex);
      updateSlider();
    });
  }
  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      currentIndex = (currentIndex + 1) % imagesLinks.length;
      console.log("  next clicked, new index:", currentIndex);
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
    console.log("Sending data:", [...formData.entries()]);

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

        updateCartUI(data.cart);
      }
    } catch (error) {
      console.error(t("cart_update_error")), error;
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
        <td>${item.size === "default" ? (t("default")) : item.size}</td>
        <td>${item.color === "default" ? (t("default")) : item.color}</td>
        <td class="price">${item.price}</td>
        <td>
          <input type="number" class="quantity_input" name="quantities[${key}]" value="${item.quantity}" min="1">
        </td>
        <td class="item_total">${itemTotal.toFixed(2)}</td>
      `;

      cartItemsTbody.appendChild(tr);
    }

    grandTotalElem.textContent = grandTotal.toFixed(2);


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



document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('filter-form');
    if (!form) {
    console.warn(t("form_not_found_error"));
    return;
    }
    form.addEventListener('submit', function(e) {
      const stockInput = document.getElementById('stock-input');
      if (!stockInput.value) {
        stockInput.disabled = true;
      }
      if (stockInput.value === "") {
        input.removeAttribute("name");
      }
    });
  });



async function updateCartCount() {
try {
  const response = await fetch("/cart/count");
  const data = await response.json();
  const el = document.getElementById("global-cart-count");
  if (data.count > 0) {
    el.textContent = data.count;
    el.style.display = 'inline-block';
  } else {
    el.style.display = 'none';
  }
} catch (err) {
  console.error(t("cart_quantity_error")), err;
}
}


async function updateFavoriteCount() {
    try {
      const response = await fetch("/favorites/count");
      const data = await response.json();
      const el = document.getElementById("global-favorite-count");
      if (!el) return;

      if (data.count > 0) {
        el.textContent = data.count;
        el.style.display = 'inline-block';
      } else {
        el.style.display = 'none';
      }
    } catch (err) {
      console.error("Ошибка получения избранных:", err);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    updateCartCount();
    updateFavoriteCount();
  });



document.addEventListener("DOMContentLoaded", () => {
  console.log("Script loaded ✅");

  const globalCounter = document.getElementById('global-favorite-count');

//  function updateFavoriteCount() {
//
//    const activeFavoritesCount = document.querySelectorAll('.favorite-btn i.favorite-active').length;
//
//    if (!globalCounter) return;
//
//    if (activeFavoritesCount > 0) {
//      globalCounter.textContent = activeFavoritesCount;
//      globalCounter.style.display = 'inline-block';
//    } else {
//      globalCounter.style.display = 'none';
//    }
//  }
//
//  updateFavoriteCount();
//  updateCartCount()

  const productsBlock = document.getElementById("products");
  if (!productsBlock) {
    console.warn("❌ Block #products not found");
    return;
  }

  console.log("🔁 Attache a handler to #products");

  productsBlock.addEventListener("click", async (event) => {
    console.log('event.target:', event.target, 'classList:', event.target.classList.toString());
    const favoriteBtn = event.target.closest('.favorite-btn');
    if (!favoriteBtn) {
      console.log("⛔ The click wasn't on .favorite-btn");
      return;
    }
    console.log('✅ Click on a button or icon inside it');

    console.log('✅ Сlick on the favorites button:', favoriteBtn);
    const form = favoriteBtn.closest(".favorite-form");
    if (!form) {
      console.warn("❌ Not found .favorite-form");
      return;
    }

    const productId = form.dataset.productId;
    if (!productId) {
      console.warn("❌ data-product-id is missing from the form");
      return;
    }

    let isFavorite = form.getAttribute("data-favorite") === "1";

    console.log(`🔘 Сlick on product ID=${productId}, favorite=${isFavorite}`);

    const url = `/favorites/${productId}`;
    const method = isFavorite ? "DELETE" : "POST";

    try {
      const response = await fetch(url, {
        method,
        headers: {
          "Content-Type": "application/json"
        }
      });

      console.log("📡 Request sent", method, url);

      if (response.status === 401 || response.status === 403 || response.status === 500) {
        console.warn("⚠️ User is not authorized, redirecting to login...");
        window.location.href = "/login";
        return;
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.error("❌ The server returned an error:", errorData);
        alert("Error when changing favorites");
        return;
      }

      isFavorite = !isFavorite;
      form.setAttribute("data-favorite", isFavorite ? "1" : "0");

      const icon = favoriteBtn.querySelector("i");
      if (icon) {
        icon.classList.toggle("fas", isFavorite);
        icon.classList.toggle("far", !isFavorite);
        icon.classList.toggle("favorite-active", isFavorite);
        icon.classList.toggle("favorite-inactive", !isFavorite);
      }

      console.log(`✅ Status updated: ${isFavorite ? "Added to favorites" : "Removed from favorites"}`);

      updateFavoriteCount();
    } catch (error) {
      console.error("❌ Request Error:", error);
      alert(error.message || "An error has occurred");
    }
});
});


document.addEventListener("DOMContentLoaded", () => {
console.log("Script loaded")

  const modal = document.getElementById('reviews-modal');
  console.log('modal:', modal);
  const reviewsList = document.getElementById('reviews-list');
  const closeModalBtn = document.querySelector('.close-modal');
  const productInfoDiv = document.getElementById('product-info');

  document.querySelectorAll('.product-card').forEach(card => {
    const showBtn = card.querySelector('.show-reviews-btn');
    const openBtn = card.querySelector('.open-review-form-btn');
    const cancelBtn = card.querySelector('.cancel-review-btn');
    const form = card.querySelector('.review-form');
    const reviewContainer = card.querySelector('.review-form-container');

    if (openBtn) {
      openBtn.addEventListener('click', () => {
        reviewContainer.style.display = 'block';
      });
    }

    if (cancelBtn) {
      cancelBtn.addEventListener('click', () => {
        reviewContainer.style.display = 'none';
      });
    }


    if (showBtn) {
      showBtn.addEventListener('click', () => {
        const productId = card.getAttribute('data-product-id');
        const productData = (window.reviewsData && window.reviewsData[productId]) || { info: {}, reviews: [] };

        const info = productData.info || {};
        console.log("ProductData", productData)
        productInfoDiv.innerHTML = `
          <h2 style="color: var(--primary-color);">${info.name || 'The product name is missing'}</h2>
          <p><strong>Price:</strong> ${info.price || '—'}</p>
          <p><strong>Size:</strong> ${info.size || '—'}</p>
          <p><strong>Stock:</strong> ${info.stock || '—'}</p>
          <p><strong>Description:</strong> ${info.description || '—'}</p>
        `;

        const reviews = productData.reviews || [];
        reviewsList.innerHTML = '';

        if (reviews.length === 0) {
          reviewsList.innerHTML = '<p>There are no reviews yet.</p>';
        } else {
          reviews.forEach(review => {
            const li = document.createElement('li');
            li.classList.add('review-block');
            li.innerHTML = `
                <p class="review-item"><span class="icon">👤</span><strong> Author:</strong> <span class="review-value">${review.author_name}</span></p>
                <p class="review-item"><span class="icon">⭐</span><strong> Rating:</strong> <span class="review-value">${review.rating}</span></p>
                <p class="review-item"><span class="icon">💬</span><strong> Comment:</strong> <span class="review-value">${review.comment}</span></p>

                ${review.media_path ? (review.media_path.endsWith('.mp4') || review.media_path.endsWith('.webm') ? `
                  <video width="320" height="240" controls class="review-media">
                    <source src="/static/${review.media_path}">
                    Your browser does not support video.
                  </video>` : `
                  <img class="review-media" src="/static/${review.media_path}" alt="Media review" style="max-width:300px; height:auto; border-radius:6px;"/>
                `) : ''}
              </div>
            `;
            reviewsList.appendChild(li);
          });
        }

        modal.classList.add('show');
        console.log('modal.classList after:', modal.className);

        reviewContainer.style.display = 'none';
      });
    }

    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const formData = new FormData(form);

        try {
          const response = await fetch('/', {
            method: 'POST',
            body: formData,
          });

          if (!response.ok) {
            throw new Error('Error sending feedback');
          }

          const result = await response.json();
          alert('Review successfully sent!');

          form.reset();
          reviewContainer.style.display = 'none';

        } catch (error) {
          alert(error.message);
        }
      });
    }
  });

  closeModalBtn.addEventListener('click', () => {
    modal.classList.remove('show');

  });

  window.addEventListener('click', (e) => {
    if (e.target === modal) {
      modal.classList.remove('show');

    }
  });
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
    console.log("Click caught:", event.target);

    const card = btn.closest(".product-card") || btn.closest(".product-item");
    console.log("card found:", card);

    if (!card) {
        alert(t("product_card_not_found_error"));
        return;
      }

    const productId = btn.getAttribute("data-id") || card.getAttribute("data-id");
    const name = card.querySelector(".product-name")?.innerText || "";
    const size = card.querySelector(".product-size")?.value || "";
    const color = card.querySelector(".product-color")?.value || "";
    const quantity = card.querySelector(".product-quantity")?.value || "1";


    if (!productId) {
        alert(t("product_id_not_found_error"));
        return;
    }
    if (!name) {
      alert(t("product_name_not_found_error"));
      return;
    }
    if (!quantity || isNaN(quantity) || Number(quantity) <= 0) {
      alert(t("invalid_product_quantity_error"));
      return;
    }

    const payload = { name, size, color, quantity };
    console.log("Data to add to the cart:", payload);

    const action = btn.getAttribute("data-action") || "add-to-cart";

    if (action === "add-to-cart") {
      console.log("Adding to the cart:", { name, size, color, quantity });

      try {
        const res = await fetch(`/add-to-cart/${productId}`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });

        if (res.status === 401) {
            window.location.href = "/login";
            return;
        }

        const data = await res.json();
        if (data?.cart) {
          Swal.fire({
              html: '<span style="font-size:24px;">🛒</span> ',
              icon: 'success',
              showConfirmButton: false,
              timer: 1000,
              timerProgressBar: true
            });
          if (typeof updateCartUI === "function") {
              updateCartUI(data.cart);
          }

          setTimeout(() => {
            window.location.href = "/cart";
          }, 1000);

          } else {
          alert(t("product_add_to_cart_failed"));
        }
      } catch (err) {
        console.error(t("request_error")), err;
        alert(t("server_connection_error"));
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





