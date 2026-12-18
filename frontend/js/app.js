/* KETAB frontend — talks to the local FastAPI backend (same origin). */
(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const input = $("reviewInput"), analyzeBtn = $("analyzeBtn"), clearBtn = $("clearBtn"), againBtn = $("againBtn");
  const formError = $("formError"), result = $("result"), lengthHint = $("lengthHint");
  let maxLen = 190;          // replaced by the value reported by the backend (config.json)
  let testAccuracy = null;

  const ICON_POS = '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16.2 9.5"/>';
  const ICON_NEG = '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>';
  const pct = (x) => Math.round(x * 100);

  /* ---------- helpers ---------- */
  function showError(msg) { formError.textContent = msg; formError.hidden = false; }
  function hideError() { formError.hidden = true; }
  function setLoading(on) {
    analyzeBtn.classList.toggle("loading", on);
    analyzeBtn.querySelector(".btn-label").textContent = on ? "جارٍ التحليل..." : "تحليل المراجعة";
    analyzeBtn.disabled = on || !input.value.trim();
    input.readOnly = on;
  }
  function countUp(el, to) {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = to; return; }
    const t0 = performance.now(), dur = 700;
    (function step(t) {
      const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(to * e);
      if (k < 1) requestAnimationFrame(step);
    })(t0);
  }

  /* ---------- input state ---------- */
  function updateInputState() {
    $("charCount").textContent = input.value.length;
    analyzeBtn.disabled = !input.value.trim() || analyzeBtn.classList.contains("loading");
    const words = input.value.trim() ? input.value.trim().split(/\s+/).length : 0;
    if (words > maxLen) {
      lengthHint.textContent = "سيقرأ النموذج أول " + maxLen + " كلمة فقط";
      lengthHint.hidden = false;
    } else lengthHint.hidden = true;
    if (!formError.hidden) hideError();
  }
  input.addEventListener("input", updateInputState);
  input.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !analyzeBtn.disabled) analyze();
  });
  document.querySelectorAll(".chip").forEach((c) =>
    c.addEventListener("click", () => { input.value = c.dataset.sample; updateInputState(); result.hidden = true; input.focus(); }));

  clearBtn.addEventListener("click", reset);
  againBtn.addEventListener("click", () => { reset(); $("analyze").scrollIntoView({ behavior: "smooth" }); });
  function reset() { input.value = ""; result.hidden = true; hideError(); updateInputState(); input.focus({ preventScroll: true }); }

  /* ---------- prediction ---------- */
  analyzeBtn.addEventListener("click", analyze);
  async function analyze() {
    const text = input.value;
    if (!text.trim()) { showError("الرجاء كتابة مراجعة أولًا."); return; }
    hideError(); result.hidden = true; setLoading(true);
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 60000);
    try {
      const res = await fetch("/predict", {
        method: "POST", signal: ctl.signal,
        headers: { "Content-Type": "application/json; charset=utf-8" },
        body: JSON.stringify({ text }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) { showError((data.error && data.error.message_ar) || "تعذّر إكمال التحليل."); return; }
      renderResult(data);
    } catch (err) {
      showError(err.name === "AbortError"
        ? "استغرق التحليل وقتًا أطول من المتوقع. حاول مرة أخرى."
        : "تعذّر الاتصال بالخادم. تأكد من أن التطبيق يعمل (start.bat).");
    } finally { clearTimeout(timer); setLoading(false); }
  }

  function explanation(isPos, conf) {
    if (conf < 0.65) return "ثقة النموذج منخفضة هنا؛ قد تحمل المراجعة مشاعر مختلطة أو أسلوبًا يصعب تصنيفه، فاعتبر النتيجة تقديرًا أوليًا فقط.";
    if (isPos) return conf >= 0.85
      ? "يميل النموذج بوضوح إلى أن هذه المراجعة تعبّر عن انطباع إيجابي تجاه الكتاب."
      : "تشير المراجعة في الغالب إلى انطباع إيجابي تجاه الكتاب، مع قدر من عدم اليقين لدى النموذج.";
    return conf >= 0.85
      ? "يميل النموذج بوضوح إلى أن هذه المراجعة تعبّر عن انطباع سلبي تجاه الكتاب."
      : "تشير المراجعة في الغالب إلى انطباع سلبي تجاه الكتاب، مع قدر من عدم اليقين لدى النموذج.";
  }

  function renderResult(d) {
    const isPos = d.sentiment === "positive";
    result.className = "result " + (isPos ? "is-positive" : "is-negative");
    $("badgeIcon").innerHTML = isPos ? ICON_POS : ICON_NEG;
    $("sentimentText").textContent = d.sentiment_ar;
    $("explain").textContent = explanation(isPos, d.confidence);

    const pPos = pct(d.probabilities.positive), pNeg = 100 - pPos;
    $("pctPos").textContent = pPos + "%"; $("pctNeg").textContent = pNeg + "%";
    $("segPos").style.width = "0"; $("segNeg").style.width = "0";

    const notes = [];
    if (d.truncated) notes.push("النص طويل (" + d.word_count + " كلمة)؛ قرأ النموذج أول " + d.max_len + " كلمة فقط.");
    if (d.word_count < 2) notes.push("المراجعة قصيرة جدًا؛ تدرّب النموذج على مراجعات من كلمتين فأكثر.");
    if (d.unknown_ratio > 0.4) notes.push("نسبة كبيرة من الكلمات غير معروفة لدى النموذج، لذا قد تكون النتيجة أقل موثوقية.");
    const ul = $("notes"); ul.replaceChildren(...notes.map((n) => Object.assign(document.createElement("li"), { textContent: n })));
    ul.hidden = !notes.length;

    result.hidden = false;
    countUp($("confValue"), pct(d.confidence));
    requestAnimationFrame(() => requestAnimationFrame(() => {
      $("segPos").style.width = pPos + "%"; $("segNeg").style.width = pNeg + "%";
    }));
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  /* ---------- About section: real data from /model-info ---------- */
  const fmt = (n) => Number(n).toLocaleString("en-US");
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

  async function loadModelInfo() {
    const status = $("aboutStatus");
    try {
      const r = await fetch("/model-info"); if (!r.ok) throw new Error();
      const info = await r.json(), cfg = info.config, ev = info.evaluation;
      maxLen = cfg.max_len; updateInputState();
      $("maxLen").textContent = cfg.max_len; $("numWords").textContent = fmt(cfg.num_words);
      $("thresholdVal").textContent = cfg.threshold; $("paramCount").textContent = fmt(info.parameters);

      const pipe = $("pipeline"); pipe.replaceChildren();
      info.layers.forEach((l, i) => {
        let title = l.type, sub = "";
        if (l.type === "Embedding") sub = "vocab " + fmt(l.input_dim) + " × " + l.output_dim + (l.mask_zero ? " · masked" : "");
        else if (l.type === "LSTM") sub = l.units + (l.units === 1 ? " unit" : " units");
        else if (l.type === "Dropout") sub = "rate " + l.rate;
        else if (l.type === "Dense") sub = l.units + (l.units === 1 ? " unit" : " units") + " · " + l.activation;
        if (i) pipe.append(el("li", "arrow", "←"));
        pipe.append(el("li", "", "<b>" + title + "</b>" + sub));
      });
      pipe.prepend(el("li", "", "<b>Input</b>" + cfg.max_len + " tokens"));
      pipe.insertBefore(el("li", "arrow", "←"), pipe.children[1]);

      if (!ev) { status.textContent = "ملف evaluation_results.json غير موجود، لذلك لا تتوفر نتائج الاختبار."; status.hidden = false; return; }
      const m = ev.test_metrics, cm = ev.confusion_matrix;
      testAccuracy = m.accuracy;
      $("dsName").textContent = ev.dataset.split(" ")[0]; $("dsSize").textContent = fmt(ev.subset_size);
      $("splitTrain").textContent = fmt(ev.split_sizes.train); $("splitVal").textContent = fmt(ev.split_sizes.validation);
      $("splitTest").textContent = fmt(ev.split_sizes.test);
      $("epochsRun").textContent = ev.epochs_run; $("bestEpoch").textContent = ev.best_epoch;
      $("testSize").textContent = "(" + fmt(ev.split_sizes.test) + " مراجعة لم يرها النموذج في التدريب)";
      $("accSentence").textContent = "؛ دقة النموذج على بيانات الاختبار نحو " + pct(m.accuracy) + "%";

      const stats = $("stats"); stats.replaceChildren();
      [["الدقة (Accuracy)", m.accuracy], ["F1 (متوسط الفئتين)", m.f1_macro],
       ["Precision لفئة «إيجابي»", m.precision_positive], ["Recall لفئة «إيجابي»", m.recall_positive]]
        .forEach(([label, v]) => stats.append(el("div", "stat", "<b dir='ltr'>" + (v * 100).toFixed(1) + "%</b><span>" + label + "</span>")));

      const mx = $("matrix"); mx.replaceChildren();
      const [[tn, fp], [fn, tp]] = cm.matrix;
      mx.append(el("div", "h", ""), el("div", "h", "توقّع: سلبي"), el("div", "h", "توقّع: إيجابي"),
        el("div", "h", "فعلي: سلبي"), el("div", "c good", tn + "<small>صحيح</small>"), el("div", "c bad", fp + "<small>خطأ</small>"),
        el("div", "h", "فعلي: إيجابي"), el("div", "c bad", fn + "<small>خطأ</small>"), el("div", "c good", tp + "<small>صحيح</small>"));

      const wrong = Math.round((1 - m.accuracy) * 100);
      $("honestNote").textContent = "ما معنى ذلك عمليًا؟ يخطئ النموذج في نحو " + wrong + "% من المراجعات (" + (fp + fn) + " من " + (tn + fp + fn + tp) +
        " في الاختبار). دُرِّب على عيّنة صغيرة نسبيًا، لذا اعتبر النتائج مؤشرًا لا حكمًا نهائيًا.";
    } catch (e) {
      status.textContent = "تعذّر تحميل معلومات النموذج من الخادم."; status.hidden = false;
    }
  }

  /* ---------- nav ---------- */
  const toggle = $("navToggle"), links = $("navLinks");
  toggle.addEventListener("click", () => {
    const open = links.classList.toggle("open"); toggle.setAttribute("aria-expanded", open);
  });
  links.addEventListener("click", () => { links.classList.remove("open"); toggle.setAttribute("aria-expanded", false); });
  const io = new IntersectionObserver((entries) => entries.forEach((en) => {
    if (en.isIntersecting) links.querySelectorAll("a").forEach((a) => a.classList.toggle("active", a.dataset.section === en.target.id));
  }), { rootMargin: "-45% 0px -50% 0px" });
  ["home", "analyze", "about"].forEach((id) => io.observe($(id)));

  updateInputState();
  loadModelInfo();
})();
