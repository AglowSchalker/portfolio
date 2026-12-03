/* Interactive Artist Portfolio & Commission Calculator Logic (Sketch / Flat Color / Full Render Matrix) */

let currentLang = "en";
let selectedStyleId = "render";
let selectedTierIndex = 0;
let selectedChars = 1;
let selectedAddonIds = new Set();
let activeLightboxList = [];
let activeLightboxIdx = 0;

const I18N = {
  en: {
    nav_portfolio: "Portfolio",
    nav_pricing: "Pricing",
    nav_calculator: "Calculator",
    nav_tos: "ToS & Process",
    cta_calculate: "Calculate Commission Price",
    cta_gallery: "View Portfolio",
    sec_portfolio_title: "Selected Works",
    sec_portfolio_sub: "Click any artwork to inspect details. Every piece includes step-by-step WIP approvals.",
    sec_pricing_title: "Commission Sheet & Base Rates",
    sec_pricing_sub: "Choose Sketch, Flat Color, or Full Render. Up to 3 free revisions at the sketch stage.",
    sheet_caption: "Official Commission Price Sheet (Click to enlarge)",
    will_draw_title: "✅ Will Draw",
    wont_draw_title: "❌ Won't Draw",
    sec_calc_title: "Interactive Commission Calculator",
    sec_calc_sub: "Configure render style, framing, and characters below to get an instant quote and ready-to-send brief.",
    calc_step_style: "1. Render Style (Finish)",
    calc_step1: "2. Framing / Coverage (Tier)",
    calc_step2: "3. Number of Characters",
    calc_step3: "4. Background & Add-ons",
    calc_step4: "5. Your Contact Handle (Discord, Reddit u/, Telegram, or Email)",
    calc_step5: "6. Character & Pose Description / Reference Links",
    est_total_label: "Estimated Total",
    est_note: "Includes high-res 300 DPI PNG + Sketch/Lineart/Color WIP updates.",
    order_text_label: "Generated Request (Ready to copy & send):",
    btn_copy: "Copy Order Brief",
    btn_send_email: "Send via Email",
    btn_send_tg: "Send via Telegram",
    sec_tos_title: "Workflow & Terms of Service",
    sec_tos_sub: "Clear, safe, and predictable process from rough sketch to final artwork.",
    step1_title: "Brief & References",
    step1_desc: "Send your idea and character references using the calculator above. We confirm details & price.",
    step2_title: "Rough Sketch & Approval",
    step2_desc: "50% deposit (or full payment). I draw the rough composition & pose — up to 3 free revisions here!",
    step3_title: "Lineart & Base Colors",
    step3_desc: "You receive WIP screenshots of clean lineart and color palette to verify every detail.",
    step4_title: "Final Render & Delivery",
    step4_desc: "Full shading, lighting & effects. Final high-res 300 DPI PNG delivered via Google Drive / Email.",
    tos_pay_title: "💳 Payment & Revisions",
    tos_pay_1: "• Accepted: PayPal (Invoice), Boosty / Hipolink (Cards worldwide), Kaspi / СБП.",
    tos_pay_2: "• 50% upfront before sketch + 50% after sketch approval (100% upfront for sketches under $30).",
    tos_pay_3: "• Up to 3 free major revisions at the sketch stage; minor color tweaks included.",
    tos_rights_title: "🛡️ Rights & Boundaries",
    tos_rights_1: "• Base rates are for Personal Use (avatars, DnD sheets, gifts, prints).",
    tos_rights_2: "• Commercial Use (books, games, merch, monetized streams) requires Commercial License.",
    tos_rights_3: "• 100% Human-Made, strictly SFW (no 18+/NSFW), and never for NFT or AI training."
  },
  ru: {
    nav_portfolio: "Портфолио",
    nav_pricing: "Прайс-лист",
    nav_calculator: "Калькулятор",
    nav_tos: "Условия и этапы",
    cta_calculate: "Рассчитать стоимость заказа",
    cta_gallery: "Смотреть работы",
    sec_portfolio_title: "Примеры работ",
    sec_portfolio_sub: "Нажми на любой арт для увеличения. Каждый заказ включает показ скетча, лайна и цвета.",
    sec_pricing_title: "Прайс-лист (Commission Sheet)",
    sec_pricing_sub: "Три уровня детализации: Sketch, Flat Color и Full Render. До 3 бесплатных правок на скетче.",
    sheet_caption: "Официальный прайс-лист художника (нажми для увеличения)",
    will_draw_title: "✅ Что я рисую",
    wont_draw_title: "❌ Что я НЕ рисую",
    sec_calc_title: "Интерактивный калькулятор заказа",
    sec_calc_sub: "Выбери стиль покраса, формат и допы — калькулятор посчитает цену и соберёт готовую заявку.",
    calc_step_style: "1. Степень проработки (Стиль)",
    calc_step1: "2. Формат кадрирования (Tier)",
    calc_step2: "3. Количество персонажей",
    calc_step3: "4. Фон и дополнительные опции",
    calc_step4: "5. Твой контакт для связи (Telegram, Discord, Reddit или почта)",
    calc_step5: "6. Описание персонажа / ссылки на референсы",
    est_total_label: "Итоговая оценка",
    est_note: "Включает PNG 300 DPI + согласование скетча, лайна и базового цвета.",
    order_text_label: "Сформированная заявка (готова к отправке):",
    btn_copy: "Скопировать текст заявки",
    btn_send_email: "Отправить на почту",
    btn_send_tg: "Отправить в Telegram",
    sec_tos_title: "Этапы работы и гарантии",
    sec_tos_sub: "Прозрачный и удобный процесс от первого скетча до финала.",
    step1_title: "Идея и референсы",
    step1_desc: "Отправь заявку через калькулятор выше. Мы обсудим идею и зафиксируем цену.",
    step2_title: "Скетч и правки",
    step2_desc: "Предоплата 50%. Я рисую черновой скетч позы и эмоции — здесь включено до 3 бесплатных правок!",
    step3_title: "Лайн и базовые цвета",
    step3_desc: "Присылаю скриншот чистового лайна и палитры, чтобы убедиться, что всё выглядит идеально.",
    step4_title: "Финальный рендер",
    step4_desc: "Полная проработка света, теней и деталей. Отправляю готовый файл в максимальном качестве.",
    tos_pay_title: "💳 Оплата и правки",
    tos_pay_1: "• Оплата: PayPal, Boosty / Hipolink (зарубежные карты), Kaspi / СБП.",
    tos_pay_2: "• 50% предоплата до скетча + 50% после утверждения скетча (для скетчей до $30 — 100%).",
    tos_pay_3: "• До 3 бесплатных крупных правок на этапе скетча; мелкие правки цвета включены.",
    tos_rights_title: "🛡️ Права и ограничения",
    tos_rights_1: "• Базовая цена — для личного использования (аватарки, DnD-листы, подарки, печать для себя).",
    tos_rights_2: "• Коммерческое использование (книги, игры, мерч, стримы) требует коммерческой лицензии.",
    tos_rights_3: "• 100% ручная работа, строго SFW (без 18+), запрещено для NFT и обучения ИИ."
  }
};

function getProfile() {
  return window.ARTIST_PROFILE || {};
}

function getTierUsd(tier, styleId) {
  if (tier.prices_usd && tier.prices_usd[styleId] !== undefined) {
    return tier.prices_usd[styleId];
  }
  return tier.price_usd || 0;
}

function formatUsdValue(usd) {
  if (currentLang === "ru") {
    const rub = Math.round(usd * 92);
    return `${rub.toLocaleString("ru-RU")} ₽ ($${usd})`;
  }
  return `$${usd}`;
}

function updateFilterLabels(gallery) {
  document.querySelectorAll(".filter-btn").forEach((btn) => {
    const f = btn.getAttribute("data-filter");
    const baseLabel = currentLang === "ru"
      ? (btn.getAttribute("data-label-ru") || btn.textContent)
      : (btn.getAttribute("data-label-en") || btn.textContent);
    const count = f === "all" ? gallery.length : gallery.filter((x) => x.category === f).length;
    btn.textContent = `${baseLabel} (${count})`;
  });
}

function renderSite() {
  const profile = getProfile();
  const artist = profile.artist || {};
  const prefs = profile.styles_and_Preferences || {};
  const pricing = profile.pricing || {};
  const links = profile.links || {};
  const gallery = profile.gallery || [];

  document.getElementById("page-title").textContent = `${artist.display_name || "AglowSchalker"} — Portfolio & Commissions`;
  document.getElementById("nav-name").textContent = artist.nickname || "AglowSchalker";
  document.getElementById("hero-title").textContent = artist.display_name || "AglowSchalker | 2D Digital Artist";
  document.getElementById("hero-tagline").textContent =
    currentLang === "ru" ? (artist.tagline_ru || artist.tagline_en) : (artist.tagline_en || "");

  if (artist.avatar_url) {
    document.getElementById("nav-avatar").src = artist.avatar_url;
    document.getElementById("hero-avatar").src = artist.avatar_url;
  }
  if (artist.commission_sheet_url) {
    document.getElementById("commission-sheet-img").src = artist.commission_sheet_url;
  }

  const statusText = currentLang === "ru"
    ? `ЗАКАЗЫ ОТКРЫТЫ • СВОБОДНО СЛОТОВ: ${artist.slots_available || 4}`
    : `COMMISSIONS ${artist.status || "OPEN"} • ${artist.slots_available || 4} SLOTS AVAILABLE`;
  document.getElementById("hero-status").textContent = statusText;

  const turnaroundRu = (artist.turnaround_days || "14–21 days").replace("days", "день").replace("14–21 день", "14–21 день");
  document.getElementById("badge-turnaround").textContent =
    currentLang === "ru" ? `⏱ Срок: ${turnaroundRu}` : `⏱ Turnaround: ${artist.turnaround_days || "14–21 days"}`;

  // Social chips
  const socialContainer = document.getElementById("social-links");
  socialContainer.innerHTML = "";
  const socialMap = [
    ["DeviantArt", links.deviantart],
    ["Cara", links.cara],
    ["Ko-fi", links.kofi],
    ["VGen", links.vgen],
    ["Bluesky", links.bluesky],
    ["ArtStation", links.artstation],
    ["Reddit", links.reddit],
    ["Boosty", links.boosty]
  ];
  socialMap.forEach(([label, url]) => {
    if (url) {
      const a = document.createElement("a");
      a.className = "social-chip";
      a.href = url;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = label;
      socialContainer.appendChild(a);
    }
  });

  // Translate static labels
  const dict = I18N[currentLang] || I18N.en;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });

  // Gallery + Counts
  updateFilterLabels(gallery);
  const activeFilterBtn = document.querySelector(".filter-btn.active");
  const activeFilter = activeFilterBtn ? activeFilterBtn.getAttribute("data-filter") : "all";
  renderGallery(gallery, activeFilter);

  // Pricing Cards
  const pricingGrid = document.getElementById("pricing-grid");
  pricingGrid.innerHTML = "";
  const tiers = pricing.tiers || [];
  const styles = pricing.styles || [
    { id: "sketch", name_en: "Sketch", name_ru: "Скетч" },
    { id: "flat", name_en: "Flat Color", name_ru: "Плоский цвет" },
    { id: "render", name_en: "Full Render", name_ru: "Полный рендер" }
  ];

  tiers.forEach((tier, idx) => {
    const card = document.createElement("div");
    card.className = "price-card";
    const name = currentLang === "ru" ? (tier.name_ru || tier.name_en) : tier.name_en;
    const desc = currentLang === "ru" ? (tier.description_ru || tier.description_en) : tier.description_en;
    const btnLabel = currentLang === "ru" ? "Выбрать в калькуляторе" : "Select in Calculator";

    const matrixHtml = styles
      .map((s) => {
        const sName = currentLang === "ru" ? (s.name_ru || s.name_en) : s.name_en;
        const usd = getTierUsd(tier, s.id);
        return `<div class="tier-matrix-row"><span>${sName}</span><span class="tier-matrix-price">${formatUsdValue(usd)}</span></div>`;
      })
      .join("");

    card.innerHTML = `
      <div>
        <h3>${name}</h3>
        <div class="tier-matrix-rows">${matrixHtml}</div>
        <p class="price-desc">${desc}</p>
      </div>
      <a href="#calculator" class="btn btn-secondary btn-full" onclick="selectTier(${idx})">${btnLabel}</a>
    `;
    pricingGrid.appendChild(card);
  });

  // Will / Won't draw
  document.getElementById("will-draw-list").innerHTML = (prefs.will_draw || []).map((item) => `<li>• ${item}</li>`).join("");
  document.getElementById("wont-draw-list").innerHTML = (prefs.wont_draw || []).map((item) => `<li>• ${item}</li>`).join("");

  // Calculator Style Selector
  const calcStyles = document.getElementById("calc-styles");
  calcStyles.innerHTML = "";
  styles.forEach((s) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-option ${s.id === selectedStyleId ? "active" : ""}`;
    btn.onclick = () => selectStyle(s.id);
    const sName = currentLang === "ru" ? (s.name_ru || s.name_en) : s.name_en;
    const currentTier = tiers[selectedTierIndex] || {};
    const usd = getTierUsd(currentTier, s.id);
    btn.innerHTML = `
      <span class="tier-option-name">${sName}</span>
      <span class="tier-option-price">${formatUsdValue(usd)}</span>
    `;
    calcStyles.appendChild(btn);
  });

  // Calculator Tiers
  const calcTiers = document.getElementById("calc-tiers");
  calcTiers.innerHTML = "";
  tiers.forEach((tier, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `tier-option ${idx === selectedTierIndex ? "active" : ""}`;
    btn.onclick = () => selectTier(idx);
    const name = currentLang === "ru" ? (tier.name_ru || tier.name_en) : tier.name_en;
    const usd = getTierUsd(tier, selectedStyleId);
    btn.innerHTML = `
      <span class="tier-option-name">${name}</span>
      <span class="tier-option-price">${formatUsdValue(usd)}</span>
    `;
    calcTiers.appendChild(btn);
  });

  // Calculator Addons
  const calcAddons = document.getElementById("calc-addons");
  calcAddons.innerHTML = "";
  (pricing.addons || []).forEach((addon) => {
    if (addon.id === "extra_char") return;
    const label = document.createElement("label");
    label.className = "addon-item";
    const checked = selectedAddonIds.has(addon.id) ? "checked" : "";
    const name = currentLang === "ru" ? (addon.name_ru || addon.name_en) : addon.name_en;
    const priceLabel = addon.price_usd === 0 ? (currentLang === "ru" ? "Бесплатно" : "Free") : `+${formatUsdValue(addon.price_usd)}`;
    label.innerHTML = `
      <div class="addon-left">
        <input type="checkbox" ${checked} onchange="toggleAddon('${addon.id}', this.checked)" />
        <span>${name}</span>
      </div>
      <span class="addon-price">${priceLabel}</span>
    `;
    calcAddons.appendChild(label);
  });

  // Quick copy handle pills
  const handlesBox = document.getElementById("direct-handles");
  if (handlesBox) {
    const discord = artist.discord_username || "aglowschalker";
    const email = artist.contact_email || "schalker.work@gmail.com";
    handlesBox.innerHTML = `
      <button type="button" class="handle-pill" onclick="copyValue('${discord}', 'Discord: ${discord}')">💬 Discord: ${discord}</button>
      <button type="button" class="handle-pill" onclick="copyValue('${email}', 'Email: ${email}')">✉️ ${email}</button>
    `;
  }

  updateCalculatorQuote();
}

function renderGallery(items, filter) {
  const grid = document.getElementById("gallery-grid");
  grid.innerHTML = "";
  const filtered = filter === "all" ? items : items.filter((x) => x.category === filter);
  activeLightboxList = filtered;
  filtered.forEach((item, idx) => {
    const card = document.createElement("div");
    card.className = "gallery-card";
    card.onclick = () => openLightboxAt(idx);
    card.innerHTML = `
      <img src="${item.file}" alt="${item.title}" loading="lazy" />
      <div class="gallery-meta">
        <span class="gallery-title">${item.title}</span>
        <span class="gallery-tag">${item.category}</span>
      </div>
    `;
    grid.appendChild(card);
  });
}

function selectStyle(styleId) {
  selectedStyleId = styleId;
  renderSite();
}

function selectTier(idx) {
  selectedTierIndex = idx;
  renderSite();
}

function toggleAddon(id, isChecked) {
  if (isChecked) selectedAddonIds.add(id);
  else selectedAddonIds.delete(id);
  updateCalculatorQuote();
}

function updateCalculatorQuote() {
  const profile = getProfile();
  const artist = profile.artist || {};
  const pricing = profile.pricing || {};
  const tiers = pricing.tiers || [];
  const styles = pricing.styles || [];
  const addons = pricing.addons || [];
  const tier = tiers[selectedTierIndex] || { name_en: "Up to Shoulder", price_usd: 25 };
  const styleObj = styles.find((s) => s.id === selectedStyleId) || { name_en: "Full Render", name_ru: "Полный рендер" };

  const baseUsd = getTierUsd(tier, selectedStyleId);
  const charMultiplier = 1 + (selectedChars - 1) * 0.8;
  let totalUsd = Math.round(baseUsd * charMultiplier);

  const chosenAddonNames = [];
  addons.forEach((a) => {
    if (selectedAddonIds.has(a.id)) {
      totalUsd += a.price_usd || 0;
      chosenAddonNames.push(currentLang === "ru" ? (a.name_ru || a.name_en) : a.name_en);
    }
  });

  const totalRub = Math.round(totalUsd * 92);
  const displayTotal = currentLang === "ru" ? `${totalRub.toLocaleString("ru-RU")} ₽ ($${totalUsd})` : `$${totalUsd} USD`;
  document.getElementById("calc-total-price").textContent = displayTotal;

  const contact = document.getElementById("client-contact").value.trim() || "(not specified yet)";
  const brief = document.getElementById("client-brief").value.trim() || "(will send references in chat)";
  const styleName = currentLang === "ru" ? (styleObj.name_ru || styleObj.name_en) : styleObj.name_en;
  const tierName = currentLang === "ru" ? (tier.name_ru || tier.name_en) : tier.name_en;
  const addonsLine = chosenAddonNames.length ? chosenAddonNames.join(", ") : "Standard / Simple BG";

  const orderSummary =
`🎨 COMMISSION REQUEST — ${artist.nickname || "AglowSchalker"}
• Style: ${styleName}
• Format: ${tierName}
• Characters: ${selectedChars}
• Add-ons: ${addonsLine}
• Estimated Total: ${displayTotal}
• Client Contact: ${contact}
• Brief / References: ${brief}`;

  document.getElementById("order-preview-box").textContent = orderSummary;

  const email = artist.contact_email || "schalker.work@gmail.com";
  document.getElementById("btn-email-direct").href =
    `mailto:${email}?subject=${encodeURIComponent(`Commission Request — ${styleName} ${tierName}`)}&body=${encodeURIComponent(orderSummary)}`;

  const tgUser = (artist.telegram_username || "").replace("@", "").trim();
  const tgBtn = document.getElementById("btn-tg-direct");
  if (tgUser && tgUser !== "your_telegram_username") {
    tgBtn.href = `https://t.me/${tgUser}?text=${encodeURIComponent(orderSummary)}`;
  } else {
    tgBtn.href = `https://t.me/share/url?url=${encodeURIComponent(window.location.href)}&text=${encodeURIComponent(orderSummary)}`;
  }
}

function showToast(msg) {
  const toast = document.getElementById("copy-toast");
  toast.textContent = msg;
  toast.hidden = false;
  setTimeout(() => {
    toast.hidden = true;
  }, 3500);
}

function copyValue(val, label) {
  navigator.clipboard.writeText(val).then(() => {
    showToast(currentLang === "ru" ? `Скопировано: ${label}` : `Copied: ${label}`);
  });
}

function copyOrderText() {
  const text = document.getElementById("order-preview-box").textContent;
  navigator.clipboard.writeText(text).then(() => {
    showToast(currentLang === "ru" ? "Заявка скопирована! Отправь в Discord / Telegram / Email." : "Copied to clipboard! Paste it in DM / Discord / Email.");
  });
}

function setLanguage(lang) {
  currentLang = lang;
  document.getElementById("btn-en").classList.toggle("active", lang === "en");
  document.getElementById("btn-ru").classList.toggle("active", lang === "ru");
  renderSite();
}

function openLightboxAt(idx) {
  if (!activeLightboxList.length) return;
  activeLightboxIdx = (idx + activeLightboxList.length) % activeLightboxList.length;
  const item = activeLightboxList[activeLightboxIdx];
  openLightbox(item.file, `${item.title} (${activeLightboxIdx + 1}/${activeLightboxList.length})`);
}

function openLightbox(src, caption) {
  const lb = document.getElementById("lightbox");
  document.getElementById("lightbox-img").src = src;
  document.getElementById("lightbox-caption").textContent = caption;
  lb.hidden = false;
}

function stepLightbox(delta, ev) {
  if (ev) ev.stopPropagation();
  if (!activeLightboxList.length) return;
  openLightboxAt(activeLightboxIdx + delta);
}

function closeLightbox(ev) {
  if (ev && ev.target !== document.getElementById("lightbox")) return;
  document.getElementById("lightbox").hidden = true;
}

document.addEventListener("keydown", (e) => {
  const lb = document.getElementById("lightbox");
  if (lb.hidden) return;
  if (e.key === "Escape") lb.hidden = true;
  if (e.key === "ArrowLeft") stepLightbox(-1);
  if (e.key === "ArrowRight") stepLightbox(1);
});

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const filter = btn.getAttribute("data-filter");
      renderGallery((getProfile().gallery || []), filter);
    });
  });

  document.querySelectorAll(".char-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".char-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      selectedChars = parseInt(btn.getAttribute("data-chars"), 10) || 1;
      updateCalculatorQuote();
    });
  });

  document.getElementById("client-contact").addEventListener("input", updateCalculatorQuote);
  document.getElementById("client-brief").addEventListener("input", updateCalculatorQuote);

  renderSite();
});
