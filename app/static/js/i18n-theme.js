(() => {
  const html = document.documentElement;
  const themeBtn = document.getElementById("theme-toggle");
  const langBtn = document.getElementById("lang-toggle");

  // قاموس الترجمة الفورية لعناصر الواجهة والأقسام
  const DICT = {
    "الرئيسية": "Home",
    "ملابس رجالية رياضية": "Men's Sportswear",
    "ملابس نسائية رياضية": "Women's Sportswear",
    "أجهزة ومعدات الجيم": "Gym Equipment",
    "إكسسوارات رياضية": "Sports Accessories",
    "دخول": "Sign In",
    "تشكيلة الموسم الجديد من ZA_Fit": "NEW SEASON COLLECTION BY ZA_FIT",
    "نُعيد تعريف": "REDEFINING",
    "الأداء الرياضي": "ATHLETIC PERFORMANCE",
    "ملابس ومعدات رياضية احترافية مصممة لأقصى درجات التحمل والراحة في كل تمرين.":
      "Engineered sportswear and pro gym equipment built for peak endurance and comfort in every session.",
    "تسوّق الآن": "Shop Now",
    "استكشف الأقسام": "Explore Categories",
    "التشكيلات المميزة": "Featured Collections",
    "تدرّب بذكاء أكبر — ملابس ومعدات مختارة لرفع مستوى أدائك الرياضي.":
      "Train smarter — curated apparel and gear designed to elevate your athletic performance.",
    "أحدث المنتجات": "Latest Products",
    "عرض الكل": "View All",
    "لا توجد منتجات متاحة حالياً في هذا القسم.": "No products available in this category right now.",
    "مساعد اللياقة": "Fitness AI",
    "مساعد اللياقة الذكي": "Smart Fitness Assistant",
    "ملابس رياضية ومعدات جيم بجودة عالية، شحن لجميع محافظات مصر.":
      "High-performance sportswear and gym equipment with fast shipping across Egypt.",
    "تسجيل الدخول": "Sign In",
    "إنشاء حساب جديد": "Create Account",
    "دخول للحساب": "Sign In",
    "إنشاء الحساب وحفظ البيانات": "Create Account & Save",
    "حسابي": "My Account",
    "تسجيل الخروج": "Sign Out",
    "بياناتي المحفوظة": "Saved Profile",
    "حفظ التعديلات": "Save Changes",
    "سلة التسوق": "Shopping Cart",
    "إتمام الطلب": "Checkout"
  };

  // بناء قاموس عكسي للعودة من الإنجليزية إلى العربية
  const REVERSE_DICT = Object.fromEntries(
    Object.entries(DICT).map(([ar, en]) => [en, ar])
  );

  function translateDOM(targetLang) {
    const map = targetLang === "en" ? DICT : REVERSE_DICT;
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    let node;
    while ((node = walker.nextNode())) {
      const raw = node.nodeValue;
      const trimmed = raw.trim();
      if (trimmed && map[trimmed]) {
        node.nodeValue = raw.replace(trimmed, map[trimmed]);
      }
    }
  }

  function applyTheme(theme) {
    html.setAttribute("data-theme", theme);
    localStorage.setItem("zafit_theme", theme);
    if (themeBtn) {
      themeBtn.textContent = theme === "dark" ? "☀️" : "🌙";
      themeBtn.title = theme === "dark" ? "الوضع النهاري" : "الوضع الليلي";
    }
  }

  function applyLang(lang) {
    html.setAttribute("lang", lang);
    html.setAttribute("dir", lang === "en" ? "ltr" : "rtl");
    localStorage.setItem("zafit_lang", lang);
    if (langBtn) {
      langBtn.textContent = lang === "en" ? "عربي" : "EN";
    }
    translateDOM(lang);
  }

  // استعادة الإعدادات المحفوظة عند فتح أي صفحة
  const savedTheme = localStorage.getItem("zafit_theme") || "dark";
  const savedLang = localStorage.getItem("zafit_lang") || "ar";

  applyTheme(savedTheme);
  if (savedLang === "en") {
    applyLang("en");
  } else if (langBtn) {
    langBtn.textContent = "EN";
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  if (langBtn) {
    langBtn.addEventListener("click", () => {
      const next = html.getAttribute("lang") === "en" ? "ar" : "en";
      applyLang(next);
    });
  }
})();