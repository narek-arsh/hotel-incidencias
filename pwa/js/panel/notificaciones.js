// ── Notificaciones push (Firebase Cloud Messaging) ──────────────
const FIREBASE_CONFIG = {
  apiKey: "TU_API_KEY",
  authDomain: "TU_PROYECTO.firebaseapp.com",
  projectId: "TU_PROYECTO",
  storageBucket: "TU_PROYECTO.firebasestorage.app",
  messagingSenderId: "TU_SENDER_ID",
  appId: "TU_APP_ID"
};
const VAPID_KEY = "TU_CLAVE_VAPID";

let fcmApp = null, fcmMessaging = null;
let notifToken = localStorage.getItem("hotel_fcm_token") || null;

function initFirebaseMessaging() {
  if (!("Notification" in window) || !("serviceWorker" in navigator)) return;
  try {
    if (!fcmMessaging) {
      fcmApp = firebase.apps.length ? firebase.apps[0] : firebase.initializeApp(FIREBASE_CONFIG);
      fcmMessaging = firebase.messaging(fcmApp);
      // Mensajes en primer plano (app abierta)
      fcmMessaging.onMessage((payload) => {
        const title = payload.notification?.title || "Hotel Demo";
        const body = payload.notification?.body || "";
        if (Notification.permission === "granted") {
          new Notification(title, { body, icon: "/icon-192.png" });
        }
      });
    }
  } catch (e) { console.warn("Firebase messaging no disponible:", e); }
}

async function actualizarEstadoNotif() {
  const statusEl = document.getElementById("notif-status");
  const btnEl = document.getElementById("notif-btn");
  if (!("Notification" in window)) {
    statusEl.textContent = tr("No soportado en este navegador");
    btnEl.style.display = "none";
    return;
  }
  if (Notification.permission === "denied") {
    statusEl.textContent = tr("Bloqueadas — actívalas en ajustes del navegador");
    btnEl.style.display = "none";
  } else if (Notification.permission === "granted" && notifToken) {
    statusEl.textContent = tr("Activadas en este dispositivo");
    btnEl.textContent = tr("Desactivar");
  } else {
    statusEl.textContent = tr("Desactivadas");
    btnEl.textContent = tr("Activar");
    btnEl.style.display = "inline-block";
  }
}

async function toggleNotificaciones() {
  const btnEl = document.getElementById("notif-btn");
  const statusEl = document.getElementById("notif-status");

  if (Notification.permission === "granted" && notifToken) {
    // Desactivar: borrar token del backend y local
    try {
      await fetch(`${API}/api/notificaciones/registrar-token`, {
        method: "DELETE",
        headers: {"Content-Type":"application/json","Authorization":`Bearer ${token}`},
        body: JSON.stringify({token: notifToken})
      });
    } catch {}
    localStorage.removeItem("hotel_fcm_token");
    notifToken = null;
    actualizarEstadoNotif();
    return;
  }

  btnEl.disabled = true; btnEl.textContent = tr("Activando...");
  try {
    if (FIREBASE_CONFIG.apiKey.startsWith("TU_")) throw new Error(tr("Falta configurar Firebase (ver README)"));
    initFirebaseMessaging();
    const permiso = await Notification.requestPermission();
    if (permiso !== "granted") {
      statusEl.textContent = tr("Permiso denegado");
      btnEl.disabled = false; btnEl.textContent = tr("Activar");
      return;
    }
    const registration = await navigator.serviceWorker.register("/firebase-messaging-sw.js");
    const fcmToken = await fcmMessaging.getToken({ vapidKey: VAPID_KEY, serviceWorkerRegistration: registration });
    if (!fcmToken) throw new Error(tr("No se obtuvo token"));

    await fetch(`${API}/api/notificaciones/registrar-token`, {
      method: "POST",
      headers: {"Content-Type":"application/json","Authorization":`Bearer ${token}`},
      body: JSON.stringify({token: fcmToken})
    });

    localStorage.setItem("hotel_fcm_token", fcmToken);
    notifToken = fcmToken;
    statusEl.textContent = tr("Activadas en este dispositivo");
    btnEl.textContent = tr("Desactivar");
  } catch (e) {
    statusEl.textContent = "Error: " + (e.message || tr("inténtalo de nuevo"));
    console.error(e);
  } finally {
    btnEl.disabled = false;
  }
}
