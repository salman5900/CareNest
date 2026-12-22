/**
 * CareNest — Minimal vanilla JavaScript helpers.
 * No frameworks, no build step: easy for students to read and explain.
 */

(function () {
  "use strict";

  const STORAGE_KEY = "carenest_sidebar_collapsed";

  // 1. Collapsible Left Sidebar (264px open <-> 80px closed)
  function applySidebarState(collapsed) {
    const shell = document.getElementById("app-shell");
    if (!shell) return;
    shell.classList.toggle("sidebar-collapsed", collapsed);
    const btn = document.getElementById("sidebar-toggle-btn");
    if (btn) btn.setAttribute("aria-expanded", String(!collapsed));
  }

  document.addEventListener("DOMContentLoaded", function () {
    const saved = localStorage.getItem(STORAGE_KEY) === "1";
    applySidebarState(saved);

    const toggleBtn = document.getElementById("sidebar-toggle-btn");
    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        const shell = document.getElementById("app-shell");
        const nextCollapsed = !shell.classList.contains("sidebar-collapsed");
        localStorage.setItem(STORAGE_KEY, nextCollapsed ? "1" : "0");
        applySidebarState(nextCollapsed);
      });
    }

    // 2. Role tab switcher on Register screen (also updates the left-side hero panel copy)
    const roleTabs = document.querySelectorAll("[data-role-tab]");
    const roleInput = document.getElementById("role-input");
    const helperFields = document.getElementById("helper-extra-fields");
    const regSubmitBtn = document.getElementById("reg-submit-btn");

    const roleCopy = {
      ELDER: {
        badge: "Register as an Elder",
        headline: "Independent living,<br />made calm<br />and safe.",
        desc: "Create your CareNest account to request trusted local helpers, send voice notes, manage medicine schedules, and alert family in one tap.",
        b1t: "Request Help Easily",
        b1d: "Type, dictate, or record a voice note for groceries and pharmacy runs.",
        b2t: "Daily Reminders & Records",
        b2d: "Keep medicines, appointments, and private medical files in one place.",
        b3t: "Instant SOS Protection",
        b3d: "Alert linked family, nearby verified helpers, and Admins in seconds.",
        btn: "Create Elder Account",
      },
      HELPER: {
        badge: "Become a CareNest Helper",
        headline: "Help neighbours<br />live safely and<br />independently.",
        desc: "Offer trusted grocery, pharmacy, or household support in your area. Accounts are reviewed by an Admin before appearing to Elders.",
        b1t: "Flexible Local Visits",
        b1d: "Toggle your availability anytime and accept requests in your locality.",
        b2t: "Voice Notes & Visit Maps",
        b2d: "Listen to Elder voice notes and see both pins clearly on OpenStreetMap.",
        b3t: "Verified & Trusted",
        b3d: "Upload your ID proof once so families know you are Admin-verified.",
        btn: "Register as Helper",
      },
      FAMILY: {
        badge: "Register as Family Member",
        headline: "Stay close to<br />the ones who<br />matter most.",
        desc: "Link securely to an Elder using their short Family Link Code to monitor medicines, visits, health records, and emergency SOS alerts.",
        b1t: "Private Link Code Access",
        b1d: "Only authorized relatives with the Elder's code can view their updates.",
        b2t: "Medicine & Visit Alerts",
        b2d: "Get notified right away on missed doses, bookings, and appointments.",
        b3t: "Emergency SOS Updates",
        b3d: "Receive instant alerts with location details if an SOS is triggered.",
        btn: "Create Family Account",
      },
    };

    function applyRoleCopy(role) {
      const c = roleCopy[role];
      if (!c) return;
      const setText = function (id, val, html) {
        const el = document.getElementById(id);
        if (!el) return;
        if (html) el.innerHTML = val;
        else el.textContent = val;
      };
      setText("reg-badge", c.badge);
      setText("reg-headline", c.headline, true);
      setText("reg-desc", c.desc);
      setText("reg-b1-title", c.b1t);
      setText("reg-b1-desc", c.b1d);
      setText("reg-b2-title", c.b2t);
      setText("reg-b2-desc", c.b2d);
      setText("reg-b3-title", c.b3t);
      setText("reg-b3-desc", c.b3d);
      if (regSubmitBtn) regSubmitBtn.textContent = c.btn;
    }

    if (roleTabs.length && roleInput) {
      applyRoleCopy(roleInput.value || "ELDER");
    }

    roleTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        const role = tab.getAttribute("data-role-tab");
        if (roleInput) roleInput.value = role;

        roleTabs.forEach(function (t) {
          t.classList.remove("active");
          t.setAttribute("aria-selected", "false");
        });
        tab.classList.add("active");
        tab.setAttribute("aria-selected", "true");

        if (helperFields) {
          helperFields.classList.toggle("hidden", role !== "HELPER");
        }
        applyRoleCopy(role);
      });
    });

    // 3. One-tap SOS Geolocation capture (falls back to saved home coordinates)
    document.querySelectorAll("form[data-sos-form]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (form.dataset.geoReady === "1") return;
        event.preventDefault();
        const latInput = form.querySelector('input[name="lat"]');
        const lngInput = form.querySelector('input[name="lng"]');

        const submitNow = function () {
          form.dataset.geoReady = "1";
          form.submit();
        };

        if (!navigator.geolocation) {
          submitNow();
          return;
        }
        navigator.geolocation.getCurrentPosition(
          function (pos) {
            if (latInput) latInput.value = pos.coords.latitude.toFixed(6);
            if (lngInput) lngInput.value = pos.coords.longitude.toFixed(6);
            submitNow();
          },
          submitNow,
          { timeout: 3000 }
        );
      });
    });

    // 4. Web Speech API Speech-to-Text helper
    const micBtn = document.getElementById("voice-mic-btn");
    const detailsBox = document.getElementById("request-details");
    const voiceStatus = document.getElementById("voice-status");

    if (micBtn && detailsBox) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        if (voiceStatus) voiceStatus.textContent = "Speech-to-text works in Chrome/Edge — you can also type or record a voice note.";
        micBtn.disabled = true;
      } else {
        const recognition = new SpeechRecognition();
        recognition.lang = "en-IN";
        recognition.interimResults = false;

        micBtn.addEventListener("click", function () {
          if (voiceStatus) voiceStatus.textContent = "Listening... speak your request clearly.";
          micBtn.classList.add("is-listening");
          recognition.start();
        });

        recognition.onresult = function (event) {
          const transcript = event.results[0][0].transcript;
          detailsBox.value = detailsBox.value ? detailsBox.value + " " + transcript : transcript;
          document.querySelectorAll(".sync-details").forEach(function (el) { el.value = detailsBox.value; });
          document.querySelectorAll(".sync-via").forEach(function (el) { el.value = "VOICE"; });
          if (voiceStatus) voiceStatus.textContent = "Captured: “" + transcript + "”";
        };
        recognition.onerror = function () {
          if (voiceStatus) voiceStatus.textContent = "Could not hear audio — try again or use Voice Note below.";
        };
        recognition.onend = function () {
          micBtn.classList.remove("is-listening");
        };
      }
    }

    // 5. MediaRecorder Voice Note Recorder (attaches recorded audio to every Book Helper form)
    const startRecBtn = document.getElementById("record-start-btn");
    const stopRecBtn = document.getElementById("record-stop-btn");
    const noteStatus = document.getElementById("voice-note-status");
    const previewAudio = document.getElementById("voice-note-preview");

    if (startRecBtn && stopRecBtn) {
      if (!navigator.mediaDevices || !window.MediaRecorder) {
        if (noteStatus) noteStatus.textContent = "Voice note recording is not supported in this browser.";
        startRecBtn.disabled = true;
      } else {
        let mediaRecorder = null;
        let audioChunks = [];

        startRecBtn.addEventListener("click", async function () {
          try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            audioChunks = [];
            mediaRecorder = new MediaRecorder(stream);

            mediaRecorder.ondataavailable = function (event) {
              if (event.data.size > 0) audioChunks.push(event.data);
            };

            mediaRecorder.onstop = function () {
              const blob = new Blob(audioChunks, { type: "audio/webm" });
              const file = new File([blob], "elder-voice-note.webm", { type: "audio/webm" });
              const url = URL.createObjectURL(blob);

              if (previewAudio) {
                previewAudio.src = url;
                previewAudio.classList.remove("hidden");
              }

              // Attach the recorded file to every Book Helper form on the page
              document.querySelectorAll(".voice-note-file-input").forEach(function (input) {
                const dt = new DataTransfer();
                dt.items.add(file);
                input.files = dt.files;
              });
              document.querySelectorAll(".sync-via").forEach(function (el) { el.value = "VOICE"; });
              if (noteStatus) noteStatus.textContent = "Voice note ready! Play to review, then click Book Helper.";

              stream.getTracks().forEach(function (t) { t.stop(); });
            };

            mediaRecorder.start();
            startRecBtn.disabled = true;
            stopRecBtn.disabled = false;
            if (noteStatus) noteStatus.textContent = "Recording... tap Stop when finished.";
          } catch (err) {
            if (noteStatus) noteStatus.textContent = "Microphone permission denied — allow mic access to record.";
          }
        });

        stopRecBtn.addEventListener("click", function () {
          if (mediaRecorder && mediaRecorder.state === "recording") {
            mediaRecorder.stop();
          }
          startRecBtn.disabled = false;
          stopRecBtn.disabled = true;
        });
      }
    }
  });
})();
