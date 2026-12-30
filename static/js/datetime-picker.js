/**
 * CareNest — Elderly-Friendly 3-Step Date & Time Picker
 * Replaces the buggy native <input type="datetime-local"> with big, clear tabs:
 *   Step 1: Pick Day   ->   Step 2: Pick Hour & AM/PM   ->   Step 3: Pick Minutes
 * Writes an unambiguous 24-hour "YYYY-MM-DDTHH:MM" string to the hidden input.
 */
(function () {
  "use strict";

  const MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];
  const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const SHORT_DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const MINUTE_STEPS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55];

  function pad(n) {
    return String(n).padStart(2, "0");
  }

  function parseInitial(value) {
    // Accepts "YYYY-MM-DDTHH:MM" strictly in local time (no UTC shift bugs).
    const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec((value || "").trim());
    if (match) {
      return {
        year: Number(match[1]),
        month: Number(match[2]) - 1,
        day: Number(match[3]),
        hour24: Number(match[4]),
        minute: Number(match[5]),
      };
    }
    const now = new Date();
    now.setDate(now.getDate() + 1);
    return { year: now.getFullYear(), month: now.getMonth(), day: now.getDate(), hour24: 10, minute: 0 };
  }

  function to24Hour(hour12, period) {
    if (period === "AM") return hour12 === 12 ? 0 : hour12;
    return hour12 === 12 ? 12 : hour12 + 12;
  }

  function from24Hour(hour24) {
    if (hour24 === 0) return { hour12: 12, period: "AM" };
    if (hour24 < 12) return { hour12: hour24, period: "AM" };
    if (hour24 === 12) return { hour12: 12, period: "PM" };
    return { hour12: hour24 - 12, period: "PM" };
  }

  function initPicker(root) {
    const hiddenInput = root.querySelector("[data-dt-hidden]");
    const triggerBtn = root.querySelector("[data-dt-trigger]");
    const displayEl = root.querySelector("[data-dt-display]");
    const panel = root.querySelector("[data-dt-panel]");
    if (!hiddenInput || !triggerBtn || !displayEl || !panel) return;

    const init = parseInitial(hiddenInput.value);
    const state = {
      year: init.year,
      month: init.month,
      day: init.day,
      viewYear: init.year,
      viewMonth: init.month,
      ...from24Hour(init.hour24),
      minute: init.minute,
      step: 1,
    };

    const tabBtns = panel.querySelectorAll("[data-dt-tab]");
    const panes = panel.querySelectorAll("[data-dt-pane]");
    const calTitle = panel.querySelector("[data-dt-cal-title]");
    const calGrid = panel.querySelector("[data-dt-cal-grid]");
    const hourGrid = panel.querySelector("[data-dt-hour-grid]");
    const minGrid = panel.querySelector("[data-dt-min-grid]");
    const periodBtns = panel.querySelectorAll("[data-dt-period]");
    const previewEl = panel.querySelector("[data-dt-preview]");

    function getFormatted() {
      const h24 = to24Hour(state.hour12, state.period);
      const d = new Date(state.year, state.month, state.day);
      const dayName = SHORT_DAYS[d.getDay()];
      return {
        iso: `${state.year}-${pad(state.month + 1)}-${pad(state.day)}T${pad(h24)}:${pad(state.minute)}`,
        label: `${dayName}, ${pad(state.day)} ${SHORT_MONTHS[state.month]} ${state.year} • ${state.hour12}:${pad(state.minute)} ${state.period}`,
      };
    }

    function syncOutput() {
      const out = getFormatted();
      hiddenInput.value = out.iso;
      displayEl.textContent = out.label;
      if (previewEl) previewEl.textContent = out.label;
    }

    function showStep(stepNum) {
      state.step = stepNum;
      tabBtns.forEach(function (btn) {
        const active = Number(btn.getAttribute("data-dt-tab")) === stepNum;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-selected", String(active));
      });
      panes.forEach(function (pane) {
        pane.classList.toggle("hidden", Number(pane.getAttribute("data-dt-pane")) !== stepNum);
      });
    }

    function renderCalendar() {
      if (!calTitle || !calGrid) return;
      calTitle.textContent = `${MONTHS[state.viewMonth]} ${state.viewYear}`;
      calGrid.innerHTML = "";

      const firstDay = new Date(state.viewYear, state.viewMonth, 1).getDay();
      const daysInMonth = new Date(state.viewYear, state.viewMonth + 1, 0).getDate();

      for (let i = 0; i < firstDay; i += 1) {
        const spacer = document.createElement("div");
        calGrid.appendChild(spacer);
      }
      for (let d = 1; d <= daysInMonth; d += 1) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = String(d);
        const isSelected =
          state.year === state.viewYear && state.month === state.viewMonth && state.day === d;
        btn.className = "dt-day-btn" + (isSelected ? " active" : "");
        btn.addEventListener("click", function () {
          state.year = state.viewYear;
          state.month = state.viewMonth;
          state.day = d;
          syncOutput();
          renderCalendar();
          showStep(2);
        });
        calGrid.appendChild(btn);
      }
    }

    function renderHours() {
      if (!hourGrid) return;
      hourGrid.innerHTML = "";
      for (let h = 1; h <= 12; h += 1) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = String(h);
        btn.className = "dt-wheel-btn" + (state.hour12 === h ? " active" : "");
        btn.addEventListener("click", function () {
          state.hour12 = h;
          syncOutput();
          renderHours();
          showStep(3);
        });
        hourGrid.appendChild(btn);
      }
      periodBtns.forEach(function (btn) {
        const active = btn.getAttribute("data-dt-period") === state.period;
        btn.classList.toggle("active", active);
      });
    }

    function renderMinutes() {
      if (!minGrid) return;
      minGrid.innerHTML = "";
      MINUTE_STEPS.forEach(function (m) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = `:${pad(m)}`;
        btn.className = "dt-wheel-btn" + (state.minute === m ? " active" : "");
        btn.addEventListener("click", function () {
          state.minute = m;
          syncOutput();
          renderMinutes();
        });
        minGrid.appendChild(btn);
      });
    }

    function openModal() {
      renderCalendar();
      renderHours();
      renderMinutes();
      showStep(1);
      panel.classList.remove("hidden");
      triggerBtn.setAttribute("aria-expanded", "true");
    }

    function closeModal() {
      panel.classList.add("hidden");
      triggerBtn.setAttribute("aria-expanded", "false");
    }

    // Wire events
    triggerBtn.addEventListener("click", function () {
      if (panel.classList.contains("hidden")) openModal();
      else closeModal();
    });

    const closeBtn = panel.querySelector("[data-dt-close]");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);

    // Click outside modal card closes popup
    panel.addEventListener("click", function (event) {
      if (event.target === panel) closeModal();
    });

    // Escape key closes popup
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !panel.classList.contains("hidden")) closeModal();
    });

    tabBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        showStep(Number(btn.getAttribute("data-dt-tab")));
      });
    });

    const prevBtn = panel.querySelector("[data-dt-prev]");
    const nextBtn = panel.querySelector("[data-dt-next]");
    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        state.viewMonth -= 1;
        if (state.viewMonth < 0) {
          state.viewMonth = 11;
          state.viewYear -= 1;
        }
        renderCalendar();
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        state.viewMonth += 1;
        if (state.viewMonth > 11) {
          state.viewMonth = 0;
          state.viewYear += 1;
        }
        renderCalendar();
      });
    }

    panel.querySelectorAll("[data-dt-quick]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const offset = Number(btn.getAttribute("data-dt-quick"));
        const d = new Date();
        d.setDate(d.getDate() + offset);
        state.year = d.getFullYear();
        state.month = d.getMonth();
        state.day = d.getDate();
        state.viewYear = state.year;
        state.viewMonth = state.month;
        syncOutput();
        renderCalendar();
        showStep(2);
      });
    });

    periodBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.period = btn.getAttribute("data-dt-period");
        syncOutput();
        renderHours();
      });
    });

    const doneBtn = panel.querySelector("[data-dt-done]");
    if (doneBtn) {
      doneBtn.addEventListener("click", function () {
        syncOutput();
        closeModal();
      });
    }

    syncOutput();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-carenest-dt-picker]").forEach(initPicker);
  });
})();
