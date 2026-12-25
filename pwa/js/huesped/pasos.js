function buildTipoGrid() {
  const tipos = ['bombilla','puerta','fontaneria','calefaccion','mueble','otro'];
  document.getElementById('tipo-grid').innerHTML = tipos.map(tp =>
    `<button type="button" class="type-btn ${tipoMantSel===tp?'sel':''}" data-click="selTipoMant" data-args="${esc(tp)}">${t('tipos')[tp]}</button>`
  ).join('');
}

function buildTipoGridLimp() {
  const tipos = ['toallas','sabanas','amenities','limpieza_general','otro'];
  document.getElementById('tipo-grid-limp').innerHTML = tipos.map(tp =>
    `<button type="button" class="type-btn ${tipoLimpSel===tp?'sel':''}" data-click="selTipoLimp" data-args="${esc(tp)}">${t('tipos_limp')[tp]}</button>`
  ).join('');
}

function showStep(id) {
  document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
  document.getElementById(id).classList.add('active');
}

function selSolicitud(tipo) {
  tipoSolSel = tipo;
  document.getElementById('card-mant').classList.toggle('sel', tipo === 'mantenimiento');
  document.getElementById('card-limp').classList.toggle('sel', tipo === 'limpieza');
  if (tipo === 'mantenimiento') {
    buildTipoGrid();
    showStep('step2-mant');
  } else {
    buildTipoGridLimp();
    showStep('step2-limp');
  }
}

function selTipoMant(tp) {
  tipoMantSel = tp;
  document.getElementById('otro-box').style.display = tp === 'otro' ? 'block' : 'none';
  buildTipoGrid();
}

function selTipoLimp(tp) {
  tipoLimpSel = tp;
  document.getElementById('otro-box-limp').style.display = tp === 'otro' ? 'block' : 'none';
  buildTipoGridLimp();
}

function goBack() {
  tipoMantSel = null;
  tipoLimpSel = null;
  document.getElementById('card-mant').classList.remove('sel');
  document.getElementById('card-limp').classList.remove('sel');
  showStep('step1');
}

