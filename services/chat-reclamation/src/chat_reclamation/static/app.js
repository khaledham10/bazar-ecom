"use strict";

// État de la page : la réclamation ouverte, les fichiers en attente, l'enregistrement en cours.
const state = { orderId: null, files: [], recorder: null };

const $ = (selector) => document.querySelector(selector);

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (response.status === 204) return null;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(errorText(body) || `Erreur ${response.status}`);
  return body;
}

function errorText(body) {
  if (typeof body.detail === "string") return body.detail;
  if (Array.isArray(body.detail)) return body.detail.map((item) => item.msg).join(" ; ");
  return "";
}

function postJson(path, payload) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

function showError(element, error) {
  element.textContent = error ? error.message : "";
}

function listItem(text, detail, onClick) {
  const item = document.createElement("li");
  item.textContent = text;
  if (detail) {
    const small = document.createElement("small");
    small.textContent = detail;
    item.append(small);
  }
  item.addEventListener("click", onClick);
  return item;
}

// --- Ouverture d'une réclamation ------------------------------------------------

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((other) => other.classList.toggle("active", other === tab));
    document.querySelectorAll(".tab-panel").forEach((panel) => { panel.hidden = panel.id !== tab.dataset.tab; });
    showError($("#open-error"), null);
  });
});

async function openClaim(orderId) {
  try {
    const claim = await postJson("/api/claims", { order_id: orderId });
    showError($("#open-error"), null);
    await selectClaim(claim);
    return true;
  } catch (failure) {
    showError($("#open-error"), failure);
    return false;
  }
}

$("#with-number").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (await openClaim(event.target.order_id.value)) event.target.reset();
});

$("#without-number").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  $("#customers").replaceChildren();
  $("#orders").replaceChildren();
  try {
    const query = new URLSearchParams({ first_name: form.first_name.value, last_name: form.last_name.value });
    const customers = await api(`/api/backoffice/customers?${query}`);
    if (!customers.length) throw new Error("Aucun client trouvé : vérifiez l'orthographe du nom et du prénom");
    showError($("#open-error"), null);
    if (customers.length === 1) return showOrders(customers[0]);
    $("#customers").replaceChildren(
      ...customers.map((customer) => listItem(customer.full_name, customer.city, () => showOrders(customer))),
    );
  } catch (failure) {
    showError($("#open-error"), failure);
  }
});

async function showOrders(customer) {
  $("#customers").replaceChildren();
  try {
    const orders = await api(`/api/backoffice/customers/${customer.id}/orders`);
    if (!orders.length) throw new Error(`Aucune commande pour ${customer.full_name}`);
    const date = (iso) => new Date(iso).toLocaleDateString("fr-FR");
    const euros = (amount) => amount.toLocaleString("fr-FR", { style: "currency", currency: "EUR" });
    $("#orders").replaceChildren(
      ...orders.map((order) =>
        listItem(order.number, `${date(order.placed_at)} · ${order.status} · ${euros(order.total)}`, async () => {
          if (await openClaim(order.number)) {
            $("#without-number").reset();
            $("#orders").replaceChildren();
          }
        }),
      ),
    );
  } catch (failure) {
    showError($("#open-error"), failure);
  }
}

// --- Réclamations ----------------------------------------------------------------

async function loadClaims() {
  const claims = await api("/api/claims");
  $("#claims").replaceChildren(
    ...claims.map((claim) => {
      const item = listItem(claim.order_id, claim.customer_name, () => selectClaim(claim));
      item.classList.toggle("active", claim.order_id === state.orderId);
      return item;
    }),
  );
}

async function selectClaim(claim) {
  state.orderId = claim.order_id;
  $("#chat-title").textContent = `Commande ${claim.order_id}`;
  $("#chat-customer").textContent = claim.customer_name;
  $("#clear").disabled = false;
  await Promise.all([loadClaims(), loadMessages()]);
}

$("#clear").addEventListener("click", async (event) => {
  const button = event.target;
  if (button.dataset.confirm !== "yes") {
    button.dataset.confirm = "yes";
    button.textContent = "Confirmer ?";
    setTimeout(() => { button.dataset.confirm = ""; button.textContent = "Vider"; }, 3000);
    return;
  }
  button.dataset.confirm = "";
  button.textContent = "Vider";
  await api(`/api/claims/${state.orderId}/messages`, { method: "DELETE" });
  await loadMessages();
});

// --- Messages ----------------------------------------------------------------------

async function loadMessages() {
  if (!state.orderId) return;
  const messages = await api(`/api/claims/${state.orderId}/messages`);
  const list = $("#messages");
  list.replaceChildren(...messages.map(messageItem));
  list.scrollTop = list.scrollHeight;
}

function messageItem(message) {
  const item = document.createElement("li");
  item.className = "bubble";
  item.append(messageBody(message), statusLine(message));
  return item;
}

function messageBody(message) {
  const body = document.createElement("div");
  const renderers = {
    image: () => mediaNode("img", message.media_url),
    video: () => mediaNode("video", message.media_url),
    audio: () => mediaNode("audio", message.media_url, message.content.voice ? "🎤 vocal" : "🎵 audio"),
    document: () => linkNode(message.media_url, `📄 ${message.filename}`),
  };
  if (renderers[message.type] && message.media_url) body.append(renderers[message.type]());
  else if (message.filename) body.append(textNode(`📎 ${message.filename} (non enregistré)`));
  if (message.content.text) {
    const text = textNode(message.content.text);
    if (message.type !== "text") text.className = "caption";
    body.append(text);
  }
  return body;
}

function textNode(text) {
  const node = document.createElement("div");
  node.textContent = text;
  return node;
}

function mediaNode(tag, url, label) {
  const wrapper = document.createElement("div");
  if (label) wrapper.append(textNode(label));
  const media = document.createElement(tag);
  media.src = url;
  if (tag !== "img") media.controls = true;
  wrapper.append(media);
  return wrapper;
}

function linkNode(url, text) {
  const link = document.createElement("a");
  link.href = url;
  link.target = "_blank";
  link.textContent = text;
  return link;
}

function statusLine(message) {
  const line = document.createElement("div");
  line.className = message.is_accepted === false ? "status refused" : "status";
  const time = new Date(message.sent_at).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  const mark = message.is_accepted ? "✓" : message.is_accepted === false ? "✗" : "…";
  line.append(textNode(`${time} ${mark} ${message.status_detail}`));
  if (message.type !== "text") {
    // Le chat ne garde pas les fichiers : un média refusé doit être joint de nouveau.
    if (message.is_accepted === false) line.append(textNode("joignez de nouveau le fichier"));
    return line;
  }
  const resend = document.createElement("button");
  resend.className = "secondary";
  resend.textContent = "renvoyer";
  resend.title = "Renvoyer le même message (même identifiant)";
  resend.addEventListener("click", async () => {
    resend.disabled = true;
    await api(`/api/claims/${state.orderId}/messages/${message.id}/resend`, { method: "POST" });
    await loadMessages();
  });
  line.append(resend);
  return line;
}

// --- Envoi -------------------------------------------------------------------------

function requireClaim() {
  if (!state.orderId) throw new Error("Ouvrez d'abord une réclamation");
}

async function sendAndRefresh(send) {
  const error = $("#composer-error");
  try {
    requireClaim();
    await send();
    showError(error, null);
  } catch (failure) {
    showError(error, failure);
  }
  await loadMessages();
}

function mediaKind(mimeType) {
  if (mimeType.startsWith("image/")) return "image";
  if (mimeType.startsWith("video/")) return "video";
  if (mimeType.startsWith("audio/")) return "audio";
  return "document";
}

function sendFile(blob, filename, caption, isVoice) {
  const form = new FormData();
  form.append("kind", mediaKind(blob.type || ""));
  form.append("file", blob, filename);
  if (caption) form.append("caption", caption);
  form.append("is_voice", isVoice ? "true" : "false");
  return api(`/api/claims/${state.orderId}/messages/media`, { method: "POST", body: form });
}

function setFiles(files) {
  state.files = files;
  $("#attachments").textContent = files.length
    ? `Pièces jointes : ${files.map((file) => `${file.name} (${(file.size / 1024 / 1024).toFixed(1)} Mo)`).join(", ")}`
    : "";
}

$("#files").addEventListener("change", (event) => setFiles([...event.target.files]));

$("#composer").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("#text").value.trim();
  const files = state.files;
  if (!text && !files.length) return;
  sendAndRefresh(async () => {
    if (files.length) {
      // Un message par fichier, dans l'ordre ; la légende accompagne le premier.
      for (const [index, file] of files.entries()) {
        await sendFile(file, file.name, index === 0 ? text : null, false);
      }
      setFiles([]);
      $("#files").value = "";
    } else {
      await postJson(`/api/claims/${state.orderId}/messages/text`, { text });
    }
    $("#text").value = "";
  });
});

// --- Vocal : enregistrement dans le navigateur ------------------------------------

$("#record").addEventListener("click", async () => {
  const button = $("#record");
  if (state.recorder) {
    state.recorder.stop();
    return;
  }
  try {
    requireClaim();
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new MediaRecorder(stream);
    const chunks = [];
    recorder.addEventListener("dataavailable", (event) => chunks.push(event.data));
    recorder.addEventListener("stop", () => {
      stream.getTracks().forEach((track) => track.stop());
      state.recorder = null;
      button.classList.remove("recording");
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      const extension = blob.type.includes("ogg") ? "ogg" : blob.type.includes("mp4") ? "m4a" : "webm";
      sendAndRefresh(() => sendFile(blob, `vocal.${extension}`, null, true));
    });
    recorder.start();
    state.recorder = recorder;
    button.classList.add("recording");
  } catch (failure) {
    showError($("#composer-error"), failure);
  }
});

loadClaims().catch((failure) => showError($("#composer-error"), failure));
