/*
 * "Send feedback": the form in templates/qda/_feedback.html, opened from the
 * sidebar or the sign-in page. Posts to TB_CONFIG.feedbackApi (qda/feedback.py).
 *
 * Deliberately independent of the rest of the app (TB.*), so people can still
 * report a problem when something else on the page has broken. The message
 * stays in the form until it's sent, so closing the window by mistake loses
 * nothing.
 */
(function () {
  "use strict";

  var PLACEHOLDERS = {
    problem: "What were you doing, what did you expect, and what happened instead?",
    confusing: "Which step was hard to follow, and what did you expect to find?",
    idea: "What would you like the tool to do, and how would it help your work?",
    other: "Anything you'd like to tell us, including what works well for you."
  };

  function $(id) { return document.getElementById(id); }

  function details() {
    var timezone = "";
    try { timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) { /* old browser */ }
    return {
      page: location.pathname + location.search,
      title: document.title,
      browser: navigator.userAgent,
      language: navigator.language || "",
      screen: screen.width + "×" + screen.height,
      window: window.innerWidth + "×" + window.innerHeight,
      online: navigator.onLine,
      time: new Date().toISOString(),
      timezone: timezone,
      errors: (window.TB_ERRORS || []).slice(-5)
    };
  }

  function init() {
    var modal = $("tb-feedback");
    var form = $("tb-feedback-form");
    if (!modal || !form) return;
    var config = window.TB_CONFIG || {};
    var message = $("tb-feedback-message");
    var email = $("tb-feedback-email");
    var include = $("tb-feedback-include");
    var preview = $("tb-feedback-preview");
    var error = $("tb-feedback-error");
    var send = $("tb-feedback-send");
    var sent = false;

    function kind() {
      var checked = form.querySelector('input[name="tb-feedback-kind"]:checked');
      return checked ? checked.value : "problem";
    }

    function showStep(thanks) {
      $("tb-feedback-step-write").classList.toggle("d-none", thanks);
      $("tb-feedback-step-thanks").classList.toggle("d-none", !thanks);
      $("tb-feedback-cancel").classList.toggle("d-none", thanks);
      send.classList.toggle("d-none", thanks);
      $("tb-feedback-close").classList.toggle("d-none", !thanks);
    }

    function showError(text) {
      error.textContent = text;
      error.classList.toggle("d-none", !text);
    }

    function busy(on) {
      send.disabled = on;
      send.innerHTML = on
        ? '<span class="spinner-border spinner-border-sm me-1" aria-hidden="true"></span>Sending…'
        : '<i class="bi bi-send me-1"></i>Send feedback';
    }

    function refreshPreview() {
      preview.textContent = include.checked ? JSON.stringify(details(), null, 2) : "Nothing: technical details are switched off.";
    }

    form.addEventListener("change", function (e) {
      if (e.target.name === "tb-feedback-kind") message.placeholder = PLACEHOLDERS[kind()] || "";
      if (e.target === include) refreshPreview();
    });
    message.addEventListener("input", function () { message.classList.remove("is-invalid"); });
    email.addEventListener("input", function () { email.classList.remove("is-invalid"); });

    modal.addEventListener("show.bs.modal", function () {
      if (sent) {  // start a fresh message after a sent one
        sent = false;
        message.value = "";
        form.querySelector('input[value="problem"]').checked = true;
        message.placeholder = PLACEHOLDERS.problem;
        showStep(false);
      }
      showError("");
      busy(false);
      refreshPreview();
    });
    modal.addEventListener("shown.bs.modal", function () {
      if (!sent) message.focus();
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      showError("");
      var text = message.value.trim();
      var address = email.value.trim();
      var ok = true;
      message.classList.toggle("is-invalid", !text);
      if (!text) ok = false;
      if (address && !email.checkValidity()) { email.classList.add("is-invalid"); ok = false; }
      if (!ok) { (text ? email : message).focus(); return; }
      if (!config.feedbackApi) { showError("Feedback can't be sent from this page. Please try another page of the tool."); return; }

      busy(true);
      var controller = window.AbortController ? new AbortController() : null;
      var timer = controller ? setTimeout(function () { controller.abort(); }, 20000) : null;
      fetch(config.feedbackApi, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": config.csrfToken || "" },
        body: JSON.stringify({
          kind: kind(),
          message: text,
          email: address,
          page: location.pathname + location.search,
          details: include.checked ? details() : {}
        }),
        signal: controller ? controller.signal : undefined
      }).then(function (response) {
        return response.json().catch(function () { return {}; }).then(function (data) {
          return { status: response.status, data: data };
        });
      }).then(function (result) {
        clearTimeout(timer);
        busy(false);
        if (result.status === 201) {
          sent = true;
          $("tb-feedback-thanks-text").textContent = address
            ? "Your feedback has reached the TakwimuBridge team. If we need to know more, we'll write to " + address + "."
            : "Your feedback has reached the TakwimuBridge team.";
          showStep(true);
          $("tb-feedback-step-thanks").focus();
          return;
        }
        var fields = (result.data && result.data.fields) || {};
        if (fields.message) { message.classList.add("is-invalid"); $("tb-feedback-message-error").textContent = fields.message; }
        if (fields.email) { email.classList.add("is-invalid"); $("tb-feedback-email-error").textContent = fields.email; }
        if (result.status === 429) {
          showError("You've sent several messages in a short time. Please wait a few minutes and try again; your message is still here.");
        } else if (result.status === 403) {
          showError("Your session has changed (for example, you signed in or out in another tab). Copy your message, reload the page, and send it again.");
        } else if (!fields.message && !fields.email) {
          showError(fields.kind || "Something went wrong on our side. Please try again in a moment; your message is still here.");
        }
      }).catch(function () {
        clearTimeout(timer);
        busy(false);
        showError("Couldn't reach the server. Check your internet connection and try again; your message is still here.");
      });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
