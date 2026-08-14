(function domofonSipUi() {
  "use strict";

  function connectSip() {
    const sc = window.sipCore;
    if (!sc?.ua) {
      window.location.reload();
      return;
    }
    const ua = sc.ua;
    if (ua.isRegistered()) {
      sc.triggerUpdate();
      return;
    }
    if (ua.isConnected()) {
      ua.register();
    } else {
      ua.stop();
      setTimeout(() => ua.start(), 250);
    }
    sc.triggerUpdate();
  }

  function patchIdleDialog() {
    const sc = window.sipCore;
    if (!sc || sc.registered) return;
    const st = String(sc.callState || "").toLowerCase();
    if (st && st !== "idle") return;

    const dlg = document.querySelector("sip-call-dialog");
    const root = dlg && dlg.shadowRoot;
    if (!root) return;

    const content = root.querySelector(".content");
    if (!content) return;
    if (root.querySelector("#domofon-sip-connect")) return;

    const spans = [...content.querySelectorAll("span")];
    const idle = spans.find(
      (s) =>
        s.textContent === "No active call" ||
        s.textContent === "SIP не подключён" ||
        (s.textContent && s.textContent.includes("не подключ"))
    );
    if (!idle) return;

    const wrap = document.createElement("div");
    wrap.id = "domofon-sip-connect";
    wrap.style.cssText =
      "display:flex;flex-direction:column;align-items:center;gap:16px;text-align:center;padding:16px;width:100%;";

    const text = document.createElement("span");
    text.textContent = "SIP не подключён";
    wrap.appendChild(text);

    let btn = document.createElement("ha-button");
    if (!customElements.get("ha-button")) {
      btn = document.createElement("button");
      btn.style.cssText =
        "padding:12px 24px;border:none;border-radius:24px;background:#03a9f4;color:#fff;font-size:16px;cursor:pointer;";
    } else {
      btn.setAttribute("variant", "brand");
    }
    btn.textContent = "Подключить SIP";
    btn.addEventListener("click", connectSip);
    wrap.appendChild(btn);

    content.innerHTML = "";
    content.appendChild(wrap);
  }

  function autoConnectIfNeeded() {
    const sc = window.sipCore;
    if (!sc || !sc.ua || sc.registered) return;
    const ua = sc.ua;
    if (ua.isRegistered()) return;
    if (ua.isConnected()) {
      ua.register();
    } else if (!window._domofonSipConnecting) {
      window._domofonSipConnecting = true;
      ua.stop();
      setTimeout(() => {
        ua.start();
        window._domofonSipConnecting = false;
      }, 250);
    }
    sc.triggerUpdate();
    patchIdleDialog();
  }

  function stopRingUnlessIncoming() {
    const sc = window.sipCore;
    if (!sc) return;
    const st = String(sc.callState || "").toLowerCase();
    if (st === "incoming") return;
    try {
      if (sc.stopIncomingRingtone) sc.stopIncomingRingtone();
    } catch (e) {}
    try {
      if (sc.incomingAudio) {
        sc.incomingAudio.pause();
        sc.incomingAudio.currentTime = 0;
      }
    } catch (e) {}
  }

  window.addEventListener("sipcore-update", () => {
    patchIdleDialog();
    autoConnectIfNeeded();
    stopRingUnlessIncoming();
  });
  window.addEventListener("location-changed", patchIdleDialog);

  setInterval(() => {
    patchIdleDialog();
    autoConnectIfNeeded();
  }, 15000);

  let tries = 0;
  const boot = setInterval(() => {
    tries += 1;
    autoConnectIfNeeded();
    patchIdleDialog();
    if (tries > 40 || (window.sipCore && window.sipCore.registered)) clearInterval(boot);
  }, 1000);
})();
