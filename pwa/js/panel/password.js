// ── Cambio contraseña propia ───────────────────────────────────
async function cambiarPw() {
  const actual = document.getElementById("pw-actual").value;
  const nueva = document.getElementById("pw-nueva").value;
  const conf = document.getElementById("pw-conf").value;
  const err = document.getElementById("pw-err");
  const ok = document.getElementById("pw-ok");
  err.style.display = "none"; ok.style.display = "none";
  if (!actual||!nueva||!conf) { err.textContent = tr("Rellena todos los campos."); err.style.display="block"; return; }
  if (nueva !== conf) { err.textContent = tr("Las contraseñas no coinciden."); err.style.display="block"; return; }
  if (nueva.length < 6) { err.textContent = tr("Mínimo 6 caracteres."); err.style.display="block"; return; }
  try {
    const r = await fetch(`${API}/api/perfil/cambiar-password`, {
      method:"POST", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
      body: JSON.stringify({password_actual:actual, password_nuevo:nueva})
    });
    const d = await r.json();
    if (!r.ok) { err.textContent = trError(d); err.style.display="block"; return; }
    ok.style.display = "block";
    document.getElementById("pw-actual").value = "";
    document.getElementById("pw-nueva").value = "";
    document.getElementById("pw-conf").value = "";
  } catch { err.textContent = tr("Error de conexión."); err.style.display="block"; }
}

