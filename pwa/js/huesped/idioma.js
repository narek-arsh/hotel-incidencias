function setLang(l) {
  lang = l;
  localStorage.setItem('hotel_idioma_huesped', l);
  applyTranslations();
  if (document.getElementById('stepMis').classList.contains('active')) verMisSolicitudes();
}

function applyTranslations() {
  document.documentElement.lang = lang;
  document.querySelectorAll('.lang-btn').forEach(b => b.classList.toggle('active', b.dataset.lang === lang));
  if (habitacion) document.getElementById('h-title').textContent = `Hotel Demo · ${t('habitacion')} ${habitacion}`;
  document.querySelectorAll('.lbl-fotos').forEach(l => {
    l.childNodes[0].textContent = t('fotos') + ' ';
    l.querySelector('.opt-label').textContent = t('fotos_opcional');
  });
  for (const id of ['btn-add-foto-mant', 'btn-add-foto-limp']) document.getElementById(id).textContent = t('anadir_foto');
  document.getElementById('lbl-opcional-limp').textContent = t('opcional');
  document.getElementById('h-subtitle').textContent = t('subtitle');
  document.getElementById('lbl-tipo-solicitud').textContent = t('tipo_solicitud');
  document.getElementById('lbl-mant-title').textContent = t('mant_title');
  document.getElementById('lbl-mant-desc').textContent = t('mant_desc');
  document.getElementById('lbl-limp-title').textContent = t('limp_title');
  document.getElementById('lbl-limp-desc').textContent = t('limp_desc');
  document.getElementById('lbl-tipo-averia').textContent = t('tipo_averia');
  document.getElementById('lbl-desc-obligatoria').textContent = t('desc_obligatoria');
  document.getElementById('f-desc-mant').placeholder = t('desc_placeholder');
  document.getElementById('lbl-notas-mant').childNodes[0].textContent = t('notas_mant') + ' ';
  document.getElementById('f-notas-mant').placeholder = t('notas_placeholder');
  document.getElementById('lbl-nombre').childNodes[0].textContent = t('nombre') + ' ';
  document.getElementById('lbl-opcional').textContent = t('opcional');
  document.getElementById('f-nombre-mant').placeholder = t('nombre_placeholder');
  document.getElementById('btn-send-mant').textContent = t('enviar');
  document.getElementById('btn-send-limp').textContent = t('enviar');
  document.getElementById('lbl-que-necesitas').textContent = t('que_necesitas');
  document.getElementById('lbl-nombre-limp').childNodes[0].textContent = t('nombre') + ' ';
  document.getElementById('f-nombre-limp').placeholder = t('nombre_placeholder');
  document.getElementById('lbl-enviado').textContent = t('enviado');
  document.getElementById('lbl-enviado-desc').textContent = t('enviado_desc');
  document.getElementById('lbl-tu-codigo').textContent = t('tu_codigo');
  document.getElementById('btn-nueva').textContent = t('nueva');
  pintarAvisoFotos();

  // Rebuild tipo grid with new language
  if (tipoSolSel === 'mantenimiento') buildTipoGrid();
  if (tipoSolSel === 'limpieza') buildTipoGridLimp();
  document.getElementById('lbl-desc-obligatoria-limp').textContent = t('desc_obligatoria');
  document.getElementById('f-desc-limp').placeholder = t('desc_placeholder');
  document.getElementById('lbl-notas-limp').childNodes[0].textContent = t('notas_mant') + ' ';
  document.getElementById('f-notas-limp').placeholder = t('notas_placeholder');
  // Back buttons
  document.querySelectorAll('.btn-secondary[data-click="goBack"]').forEach(b => b.textContent = t('volver'));

  document.getElementById('lbl-bienvenida').textContent = t('bienvenida');
  document.getElementById('lbl-bienvenida-desc').textContent = t('bienvenida_desc');
  document.getElementById('lbl-tu-nombre-onboarding').textContent = t('tu_nombre_onboarding');
  document.getElementById('btn-continuar-onboarding').textContent = t('continuar');
  document.getElementById('link-mis-solicitudes').textContent = '📋 ' + t('mis_solicitudes');
  document.getElementById('lbl-mis-solicitudes').textContent = t('mis_solicitudes');
  document.getElementById('btn-volver-mis').textContent = t('volver');
}

