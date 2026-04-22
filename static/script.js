// ====== Scroll reveal ======
(function () {
  const els = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window) || !els.length) {
    els.forEach((el) => el.classList.add("in"));
    return;
  }
  const io = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          io.unobserve(e.target);
        }
      });
    },
    { threshold: 0.12 }
  );
  els.forEach((el) => io.observe(el));
})();

// ====== Assessment quiz ======
(function () {
  const form = document.getElementById("quizForm");
  if (!form) return;

  // Highlight selected option visually
  form.querySelectorAll(".options").forEach((group) => {
    group.addEventListener("change", () => {
      group.querySelectorAll("label").forEach((l) =>
        l.classList.toggle("selected", l.querySelector("input")?.checked)
      );
    });
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const qs = form.querySelectorAll(".question");
    const errorEl = document.getElementById("quizError");
    let total = 0;
    let answered = 0;
    qs.forEach((q) => {
      const picked = q.querySelector("input:checked");
      if (picked) {
        total += Number(picked.value);
        answered++;
      }
    });
    if (answered < qs.length) {
      if (errorEl) {
        errorEl.textContent =
          "Please answer every question (" + answered + "/" + qs.length + " done).";
        errorEl.style.display = "block";
        errorEl.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      return;
    }
    if (errorEl) errorEl.style.display = "none";

    const max = qs.length * 4;
    const pct = Math.round((total / max) * 100);
    const result = document.getElementById("quizResult");
    const ring = result.querySelector(".score-ring");
    const scoreEl = result.querySelector(".score-ring span");
    const label = document.getElementById("scoreLabel");
    const tip = document.getElementById("scoreTip");
    const recList = document.getElementById("recList");
    const ctaList = document.getElementById("ctaList");

    const bands = {
      low: {
        key: "low",
        label: "Low stress",
        color: "#6ee7b7",
        tip: "You're doing well. The goal now is to sustain what's working.",
        recs: [
          "Protect your current sleep and meal routines",
          "Keep one hobby alive that's unrelated to studies",
          "Check in with yourself once a week",
        ],
        ctas: [
          { href: "/coping", text: "Explore calming habits", variant: "ghost" },
          { href: "/about", text: "About Serene", variant: "ghost" },
        ],
      },
      moderate: {
        key: "moderate",
        label: "Moderate stress",
        color: "#fbbf24",
        tip: "Some academic pressure is compounding. Act on it gently this week.",
        recs: [
          "Do the 4-4-6 breathing exercise twice today",
          "Use a 25-minute focus block for your hardest subject",
          "Text one person you trust this evening",
          "Aim for 7+ hours of sleep tonight",
        ],
        ctas: [
          { href: "/coping", text: "Start breathing", variant: "primary" },
          { href: "/time", text: "Open focus timer", variant: "ghost" },
        ],
      },
      high: {
        key: "high",
        label: "High stress",
        color: "#f472b6",
        tip: "This is a lot to carry. Please be gentle with yourself — and reach out.",
        recs: [
          "Do the breathing exercise right now — before anything else",
          "Message someone you trust today, even a short \"thinking of you\"",
          "Consider speaking to a school counsellor or a helpline",
          "If possible, drop one commitment this week",
        ],
        ctas: [
          { href: "/help", text: "See helplines", variant: "primary" },
          { href: "/coping", text: "Breathe now", variant: "ghost" },
        ],
      },
    };

    const info = pct < 30 ? bands.low : pct < 60 ? bands.moderate : bands.high;

    ring.style.setProperty("--progress", pct + "%");
    ring.style.setProperty("--ring-color", info.color);
    result.style.setProperty("--ring-color", info.color);
    scoreEl.textContent = total + "/" + max;
    scoreEl.style.color = info.color;

    label.textContent = info.label;
    label.style.color = info.color;
    tip.textContent = info.tip;

    if (recList) {
      recList.innerHTML = info.recs
        .map((r) => "<li>" + r + "</li>")
        .join("");
    }
    if (ctaList) {
      ctaList.innerHTML = info.ctas
        .map(
          (c) =>
            '<a class="btn btn-' +
            c.variant +
            '" href="' +
            c.href +
            '">' +
            c.text +
            "</a>"
        )
        .join("");
    }

    result.classList.add("show");
    result.scrollIntoView({ behavior: "smooth", block: "center" });

    const band = info.label;

    // Save to server if logged in (server returns 401 otherwise — silently ignore).
    const saveStatus = document.getElementById("saveStatus");
    fetch("/save_score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ score: total, max: max, band: band }),
    })
      .then((r) => {
        if (!saveStatus) return;
        if (r.ok) saveStatus.textContent = "✓ Saved to your history.";
        else if (r.status === 401)
          saveStatus.textContent = "Sign in to save this result to your history.";
        else saveStatus.textContent = "Could not save result.";
      })
      .catch(() => {
        if (saveStatus) saveStatus.textContent = "Could not save result (offline?).";
      });
  });
})();

// ====== Breathing exercise ======
(function () {
  const circle = document.getElementById("breathCircle");
  if (!circle) return;
  const startBtn = document.getElementById("breathStart");
  const stopBtn = document.getElementById("breathStop");
  const phases = [
    { cls: "inhale", text: "Breathe in", ms: 4000 },
    { cls: "hold",   text: "Hold",       ms: 4000 },
    { cls: "exhale", text: "Breathe out", ms: 6000 },
  ];
  let idx = 0;
  let timer = null;

  function tick() {
    const p = phases[idx];
    circle.className = "breath-circle " + p.cls;
    circle.textContent = p.text;
    timer = setTimeout(() => {
      idx = (idx + 1) % phases.length;
      tick();
    }, p.ms);
  }
  function start() {
    if (timer) return;
    idx = 0;
    tick();
    startBtn.disabled = true;
    stopBtn.disabled = false;
  }
  function stop() {
    clearTimeout(timer);
    timer = null;
    circle.className = "breath-circle";
    circle.textContent = "Ready";
    startBtn.disabled = false;
    stopBtn.disabled = true;
  }
  startBtn.addEventListener("click", start);
  stopBtn.addEventListener("click", stop);
})();

// ====== Pomodoro timer ======
(function () {
  const face = document.getElementById("timerFace");
  if (!face) return;
  const timeEl = document.getElementById("timerTime");
  const modeEl = document.getElementById("timerMode");
  const startBtn = document.getElementById("timerStart");
  const resetBtn = document.getElementById("timerReset");
  const presets = document.querySelectorAll(".preset");

  let durationMs = 25 * 60 * 1000;
  let remaining = durationMs;
  let running = false;
  let ticker = null;
  let endsAt = 0;

  function render() {
    const mm = Math.floor(remaining / 60000);
    const ss = Math.floor((remaining % 60000) / 1000);
    timeEl.textContent =
      String(mm).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
    const pct = ((durationMs - remaining) / durationMs) * 100;
    face.style.setProperty("--t-progress", pct + "%");
  }

  function start() {
    if (running) return;
    running = true;
    endsAt = Date.now() + remaining;
    startBtn.textContent = "Pause";
    ticker = setInterval(() => {
      remaining = Math.max(0, endsAt - Date.now());
      render();
      if (remaining === 0) {
        clearInterval(ticker);
        running = false;
        startBtn.textContent = "Start";
        modeEl.textContent = "Done — take a break";
      }
    }, 250);
  }
  function pause() {
    running = false;
    clearInterval(ticker);
    startBtn.textContent = "Resume";
  }
  function reset(newDuration) {
    clearInterval(ticker);
    running = false;
    durationMs = newDuration ?? durationMs;
    remaining = durationMs;
    startBtn.textContent = "Start";
    render();
  }

  startBtn.addEventListener("click", () => (running ? pause() : start()));
  resetBtn.addEventListener("click", () => {
    reset();
    modeEl.textContent = "Focus";
  });
  presets.forEach((p) =>
    p.addEventListener("click", () => {
      presets.forEach((x) => x.classList.remove("active"));
      p.classList.add("active");
      const mins = Number(p.dataset.mins);
      modeEl.textContent = p.dataset.mode || "Focus";
      reset(mins * 60 * 1000);
    })
  );

  // Default preset active
  if (presets.length) presets[0].classList.add("active");
  render();
})();
